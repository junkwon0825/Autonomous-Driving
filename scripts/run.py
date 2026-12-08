"""실험 실행: train / select / test.

python scripts/run.py train  --config configs/phase2/B0.yaml [--seed 7]
python scripts/run.py select --config configs/phase2/B0.yaml [--seed 7]
python scripts/run.py test   --config configs/phase2/B0.yaml [--seed 7]

체크포인트: experiments/<run>/ (git 제외), 선택·결과: results/runs/<run>/ (커밋).
test 는 선택 파일이 커밋된 뒤에만, 실행당 한 번만 돈다 (사전 등록 §6).
"""
import argparse
import csv
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml

from lane_segmentation import evaluation as ev
from lane_segmentation.experiment import ROOT, git_state, load_model, read_manifest, sha256, train_run, write_json


def resolve(args):
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if args.seed is not None:
        config["seed"] = args.seed
    name = f"{config['id']}_s{config['seed']}" if config.get("seeded", True) else config["id"]
    if config.get("checkpoint"):
        checkpoint = ROOT / config["checkpoint"].format(seed=config["seed"])
    else:
        checkpoint = ROOT / "experiments" / name / "best.pt"
    return config, name, checkpoint


def committed(path):
    relative = str(path.relative_to(ROOT))
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", relative], cwd=ROOT, capture_output=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "--", relative], cwd=ROOT, capture_output=True, text=True)
    return tracked.returncode == 0 and not dirty.stdout.strip()


def cmd_train(config, name, checkpoint):
    run_dir = ROOT / "experiments" / name
    if (run_dir / "done.json").is_file():
        print(f"{name}: already trained")
        return
    train_run(config, run_dir)
    results = ROOT / "results" / "runs" / name
    results.mkdir(parents=True, exist_ok=True)
    for file in ("config.yaml", "metrics.csv", "done.json"):
        shutil.copyfile(run_dir / file, results / file)
    shutil.copyfile(ROOT / "results" / "pip_freeze.txt", run_dir / "pip_freeze.txt")


def cmd_select(config, name, checkpoint):
    import torch

    results = ROOT / "results" / "runs" / name
    split = config.get("selection_split", "sel")
    rows = read_manifest(split)
    records = ev.load_records(split)
    by_raw = {r["raw_file"]: r for r in records}
    ordered = [by_raw[row["raw_file"]] for row in rows]
    device = torch.device("cuda")
    model, ck = load_model(checkpoint, device)
    cache = ROOT / "results" / "prob_cache" / name / split
    pngs = ev.cache_probabilities(model, rows, tuple(config["image_size"]), device, cache, config.get("tta", False))
    del model
    torch.cuda.empty_cache()
    pos, neg, kpos, kneg = [], [], [], []
    from PIL import Image
    for png, row in zip(pngs, rows):
        u8 = np.asarray(Image.open(png))
        p, n = ev.histograms(u8, ev.load_gt(row))
        pos.append(p)
        neg.append(n)
        p, n = ev.histograms(u8, ev.load_gt(row, "mask"))
        kpos.append(p)
        kneg.append(n)
    pos, neg = np.stack(pos), np.stack(neg)
    tau, table = ev.select_tau(pos, neg)
    per_image, dice = ev.dice_summary(pos, neg, tau)
    kaggle_per_image, kaggle = ev.dice_summary(np.stack(kpos), np.stack(kneg), tau)
    best, grid = ev.search_postprocess(pngs, ordered)
    pp = {k: best[k] for k in ev.GRID}
    # 선택된 조합을 공식 스크립트 CLI 로 다시 계산해 격자 계산과 일치하는지 확인 (run_time 미반영)
    predictions = []
    for png, record in zip(pngs, ordered):
        binary = ev.binarize(np.asarray(Image.open(png)), pp["threshold"])
        predictions.append(ev.prediction_record(
            record["raw_file"], ev.mask_to_lanes(binary, record["h_samples"], ev.PostprocessConfig(**pp)), 0.0))
    official = ev.official_eval(predictions, ordered, cache.parent / f"{split}_pred.json")
    assert abs(official["accuracy"] - best["accuracy"]) < 1e-9 and abs(official["f1"] - best["f1"]) < 1e-9
    write_json(results / "selection.json", {
        "run": name, "selection_split": split, "note": "선택 split 수치(낙관 가능), run_time 미반영",
        "checkpoint": str(checkpoint.relative_to(ROOT)), "checkpoint_sha256": sha256(checkpoint),
        "checkpoint_epoch": int(ck["epoch"]), "tta": config.get("tta", False), "git": git_state(),
        "tau_dice": tau, "dice": dice, "dice_vs_kaggle_mask": kaggle,
        "postprocess": pp, "tusimple": official, "tau_sweep": table,
    })
    write_json(results / "postprocess_grid.json", grid)
    with (results / "sel_per_image.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("image", "dice", "dice_kaggle_mask"))
        writer.writerows((r["image"], f"{a:.6f}", f"{b:.6f}") for r, a, b in zip(rows, per_image, kaggle_per_image))
    print(f"{name}: tau={tau} dice={dice['mean_dice']:.4f} pp={pp} f1={official['f1']:.4f} "
          f"acc={official['accuracy']:.4f}")


def cmd_test(config, name, checkpoint, fixed_tau=None):
    import torch

    results = ROOT / "results" / "runs" / name
    selection_path = results / "selection.json"
    if fixed_tau is not None and config.get("requires_decisions", True):
        sys.exit("--fixed-tau is only for the Phase 1 baseline")
    tag = "test" if fixed_tau is None else f"test_tau{fixed_tau}"
    output = results / f"{tag}.json"
    if output.is_file():
        print(f"{name}: {output.name} exists, test is opened once")
        return
    if config.get("requires_decisions", True):
        decisions = ROOT / "results" / "phase2_decisions.json"
        if not (decisions.is_file() and committed(decisions)):
            sys.exit("sealed: results/phase2_decisions.json must be committed first")
    import json
    if fixed_tau is None:
        if not (selection_path.is_file() and committed(selection_path)):
            sys.exit(f"sealed: {selection_path} must be committed first")
        selection = json.loads(selection_path.read_text(encoding="utf-8"))
        tau, pp = selection["tau_dice"], selection["postprocess"]
        assert selection["checkpoint_sha256"] == sha256(checkpoint), "checkpoint changed after selection"
    else:
        tau, pp = fixed_tau, dict(ev.DEFAULT)
    rows = read_manifest("test")
    records = ev.load_records("test")
    device = torch.device("cuda")
    model, _ = load_model(checkpoint, device)
    predictions, pos, neg = ev.timed_test_pass(
        model, rows, records, tuple(config["image_size"]), device, tau, pp, config.get("tta", False))
    per_image, dice = ev.dice_summary(pos, neg, tau)
    payload = {"run": name, "git": git_state(), "checkpoint_sha256": sha256(checkpoint), "dice": dice,
               "tta": config.get("tta", False), "gpu": torch.cuda.get_device_name(0)}
    # §6.2 민감도: 선택 split 0531 과 바이트 동일한 test 7장 제외
    leak = json.loads((ROOT / "results" / "leakage_check.json").read_text(encoding="utf-8"))
    duplicated = set(leak["checks"]["L4_test_images_identical_to_sel"]["value"])
    keep = np.array([r["raw_file"] not in duplicated for r in rows])
    payload["dice_excluding_7"] = ev.dice_summary(pos[keep], neg[keep], tau)[1]
    if fixed_tau is None:
        by_raw = {r["raw_file"]: r for r in records}
        gt = [by_raw[r["raw_file"]] for r in rows]
        pred_path = results / "test_pred.json"
        payload["postprocess"] = pp
        payload["tusimple"] = ev.official_eval(predictions, gt, pred_path)
        scratch = ROOT / "results" / "prob_cache" / name
        scratch.mkdir(parents=True, exist_ok=True)
        payload["tusimple_excluding_7"] = ev.official_eval(
            [p for p, k in zip(predictions, keep) if k], [g for g, k in zip(gt, keep) if k],
            scratch / "test_pred_ex7.json")
        times = np.array([p["run_time"] for p in predictions])
        payload["run_time_ms"] = {"mean": float(times.mean()), "p95": float(np.percentile(times, 95)),
                                  "max": float(times.max()), "over_200ms": int((times > 200).sum()),
                                  "scope": "image open -> postprocess done, batch 1, FP32"}
        if (times > 200).any():
            payload["tusimple_without_200ms_rule_reference"] = ev.official_eval(
                [{**p, "run_time": 0.0} for p in predictions], gt,
                scratch / "test_pred_rt0.json")
    write_json(output, payload)
    with (results / f"{tag}_per_image.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("raw_file", "dice"))
        writer.writerows((r["raw_file"], f"{d:.6f}") for r, d in zip(rows, per_image))
    print(json.dumps({k: payload[k] for k in ("dice", "tusimple", "run_time_ms") if k in payload}, indent=1))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("train", "select", "test"))
    p.add_argument("--config", required=True)
    p.add_argument("--seed", type=int)
    p.add_argument("--fixed-tau", type=float, help="사전 고정 tau 로 Dice 만 (Phase 1 baseline 0.35)")
    args = p.parse_args()
    config, name, checkpoint = resolve(args)
    if args.command == "train":
        cmd_train(config, name, checkpoint)
    elif args.command == "select":
        cmd_select(config, name, checkpoint)
    else:
        cmd_test(config, name, checkpoint, args.fixed_tau)


if __name__ == "__main__":
    main()
