"""V1: CULane 예측 경로를 TuSimple test 2,782장에 적용해 기존 test 수치가 재현되는지 확인.

python scripts/verify_e2e_tusimple.py
판정 기준은 실행 전에 results/verification/tusimple_e2e.json 의 "criteria" 에 적어 두었고, 이 스크립트는 그 항목을 바꾸지 않는다.

predict_culane 의 CulaneTest(전처리)·infer(mode P)·lut·collate 를 그대로 호출한다. 바꾸는 것은 이미지 크기 상수뿐이다:
CULane 1640x590 + 위쪽 패딩 333 대신 TuSimple 1280x720 + 패딩 0. 후처리는 같은 tusimple.mask_to_lanes 를
TuSimple 라벨의 h_samples 로 부른다. 채점은 third_party/tusimple/lane_py3.py.
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import torch

from lane_segmentation import culane_predict as cp
from lane_segmentation import evaluation as ev
from lane_segmentation.experiment import ROOT, load_model, read_manifest, sha256
from lane_segmentation.tusimple import PostprocessConfig, mask_to_lanes, prediction_record, read_json_lines

RUN = "B0_s42"
BATCH = 16
OUTPUT = ROOT / "results" / "verification" / "tusimple_e2e.json"


def load_predict_module():
    spec = importlib.util.spec_from_file_location("predict_culane", ROOT / "scripts" / "predict_culane.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    report = json.loads(OUTPUT.read_text(encoding="utf-8"))
    pc = load_predict_module()
    # predict_culane.py 의 파일 해시를 CULane 실행 때 기록된 값과 대조 (같은 코드를 검사하는지)
    code_hash = pc.file_hash(ROOT / "scripts" / "predict_culane.py", ROOT / "src/lane_segmentation/culane_predict.py",
                             ROOT / "src/lane_segmentation/tusimple.py")
    meta_path = ROOT / "experiments" / "culane_pred" / f"{RUN}_P" / "meta.json"
    culane_hash = json.loads(meta_path.read_text(encoding="utf-8"))["code_sha256"] if meta_path.is_file() else None

    # TuSimple 크기: 패딩 0. infer 의 mode P 는 이 상수들로 업샘플 크기를 정한다.
    cp.CU_W, cp.CU_H, cp.PAD_TOP, cp.PADDED_H = cp.TS_W, cp.TS_H, 0, cp.TS_H
    pc.DATA = ROOT / "data"

    selection = json.loads((ROOT / "results" / "runs" / RUN / "selection.json").read_text(encoding="utf-8"))
    checkpoint = ROOT / selection["checkpoint"].replace("\\", "/")
    assert selection["checkpoint_sha256"] == sha256(checkpoint), "checkpoint changed after selection"
    pp, tau = selection["postprocess"], selection["tau_dice"]

    rows = read_manifest("test")
    by_raw = {r["raw_file"]: r for r in ev.load_records("test")}
    records = [by_raw[r["raw_file"]] for r in rows]
    dataset = pc.CulaneTest([r["image"] for r in rows], "P")
    device = torch.device("cuda")
    model, _ = load_model(checkpoint, device)
    pp_lut, tau_lut = pc.lut(pp["threshold"], device), pc.lut(tau, device)
    config = PostprocessConfig(**pp)

    def predict(batch_size):
        loader = torch.utils.data.DataLoader(dataset, batch_size=batch_size, num_workers=0, collate_fn=pc.collate)
        predictions, dice = [], []
        for batch in loader:
            errors = [b[3] for b in batch if b[3]]
            assert not errors, errors[:3]
            x = torch.stack([b[1] for b in batch]).to(device)
            lane_mask, dice_mask = pc.infer(model, x, "P", pp_lut, tau_lut)
            lane_mask, dice_mask = lane_mask.cpu().numpy(), dice_mask.cpu().numpy()
            for k, b in enumerate(batch):
                i = b[0]
                lanes = mask_to_lanes(lane_mask[k], records[i]["h_samples"], config)
                # run_time 0: 기존 test 는 200 ms 초과가 0장이라 시간 규칙이 점수에 영향이 없었다.
                predictions.append(prediction_record(rows[i]["raw_file"], lanes, 0.0))
                gt = ev.load_gt(rows[i])
                denom = int(dice_mask[k].sum()) + int(gt.sum())
                dice.append(1.0 if denom == 0 else 2.0 * int((dice_mask[k] & gt).sum()) / denom)
            if len(predictions) % 400 == 0:
                print(f"batch {batch_size}: {len(predictions)}/{len(rows)}", flush=True)
        return predictions, dice

    predictions, dice = predict(BATCH)  # 판정 대상: CULane 실행과 같은 배치 크기

    assert len(predictions) == report["criteria"]["images"]
    work = ROOT / "results" / "prob_cache" / "verification"  # git 제외
    work.mkdir(parents=True, exist_ok=True)
    measured = ev.official_eval(predictions, records, work / "tusimple_e2e_pred.json")

    existing = json.loads((ROOT / "results" / "runs" / RUN / "test.json").read_text(encoding="utf-8"))
    reference = existing["tusimple"]
    delta = {k: measured[k] - reference[k] for k in ("accuracy", "fp", "fn", "f1")}
    ok = abs(delta["accuracy"]) <= 0.001 and abs(delta["fp"]) <= 0.002 and abs(delta["fn"]) <= 0.002
    old = {r["raw_file"]: r["lanes"] for r in read_json_lines(ROOT / "results" / "runs" / RUN / "test_pred.json")}
    identical = sum(1 for p in predictions if old[p["raw_file"]] == p["lanes"])

    # 보조 진단(판정 아님): 기존 test 는 배치 1 이었다. 배치 1 로 다시 예측해 차선 좌표를 전수 비교한다.
    single, _ = predict(1)
    identical_single = sum(1 for p in single if old[p["raw_file"]] == p["lanes"])

    report["status"] = "done"
    report["result"] = {
        "verdict": "일치" if ok else "불일치",
        "grade": "MEASURED, 단일 실행",
        "images": len(predictions),
        "measured": measured,
        "reference": reference,
        "delta": delta,
        "batch_size": BATCH,
        "images_with_identical_lanes_to_existing_test_pred": identical,
        "images_with_identical_lanes_at_batch_1": identical_single,
        "mean_dice": float(np.mean(dice)),
        "mean_dice_reference": existing["dice"]["mean_dice"],
        "checkpoint_sha256": selection["checkpoint_sha256"],
        "postprocess": pp,
        "tau_dice": tau,
        "predict_code_sha256": code_hash,
        "predict_code_matches_culane_run": code_hash == culane_hash,
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
    }
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["result"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
