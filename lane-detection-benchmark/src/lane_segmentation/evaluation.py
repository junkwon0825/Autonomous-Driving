"""평가: 원본 해상도 Dice · tau 선택 · 후처리 격자 · TuSimple 지표 (docs/preregistration.md §3-§4, §6).

TuSimple 지표는 third_party/tusimple/lane_py3.py 의 함수를 그대로 호출한다 (재구현하지 않음).
"""

import importlib.util
import itertools
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from lane_segmentation.tusimple import (
    PostprocessConfig, mask_to_lanes, prediction_record, read_json_lines, write_json_lines,
)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
EVALUATOR = ROOT / "third_party" / "tusimple" / "lane_py3.py"
TAUS = [round(0.05 * i, 2) for i in range(1, 20)]
GRID = {"threshold": (0.3, 0.4, 0.5, 0.6), "gate": (30.0, 40.0, 60.0), "min_points": (3, 5, 8), "band": (1, 2, 3)}
DEFAULT = {"threshold": 0.5, "gate": 40.0, "min_points": 5, "band": 2}


def binarize(u8, tau):
    """유일한 이진화 규칙: u8/255 >= tau."""
    return (np.arange(256) / 255.0 >= tau)[u8]


def to_u8(probability):
    return np.floor(probability * 255).astype(np.uint8)


def load_gt(row, column="gt"):
    with Image.open(DATA / row[column]) as source:
        return np.asarray(source.convert("L")) > 127


def histograms(u8, gt):
    return np.bincount(u8[gt], minlength=256), np.bincount(u8[~gt], minlength=256)


def counts_at(pos_hist, neg_hist, tau):
    on = np.arange(256) / 255.0 >= tau
    tp = pos_hist[..., on].sum(-1)
    fp = neg_hist[..., on].sum(-1)
    return tp, fp, pos_hist.sum(-1) - tp


def dice_from_counts(tp, fp, fn):
    tp, fp, fn = (np.asarray(v, dtype=np.float64) for v in (tp, fp, fn))
    denom = 2 * tp + fp + fn
    return np.where(denom == 0, 1.0, 2 * tp / np.maximum(denom, 1))


def select_tau(pos, neg):
    """pos/neg: [N, 256]. 평균 Dice 최대, 4자리 동점이면 0.5에 가까운 값, 다음 큰 값."""
    table = {tau: float(dice_from_counts(*counts_at(pos, neg, tau)).mean()) for tau in TAUS}
    best = max(table, key=lambda t: (round(table[t], 4), -round(abs(t - 0.5), 4), t))
    return best, table


def lane_f1(fp, fn):
    precision, recall = 1 - fp, 1 - fn
    return 0.0 if precision + recall <= 0 else 2 * precision * recall / (precision + recall)


_evaluator = None


def lane_eval():
    global _evaluator
    if _evaluator is None:
        spec = importlib.util.spec_from_file_location("lane_py3", EVALUATOR)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _evaluator = module.LaneEval
    return _evaluator


def grid_combos():
    keys = list(GRID)
    return [dict(zip(keys, values)) for values in itertools.product(*GRID.values())]


def _grid_one(task):
    png, record = task
    u8 = np.asarray(Image.open(png))
    binaries = {tau: binarize(u8, tau) for tau in GRID["threshold"]}
    scores = []
    for combo in grid_combos():
        lanes = mask_to_lanes(binaries[combo["threshold"]], record["h_samples"], PostprocessConfig(**combo))
        scores.append(lane_eval().bench(lanes, record["lanes"], record["h_samples"], 0.0))
    return scores


def search_postprocess(pngs, records, workers=10):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        scores = np.array(list(pool.map(_grid_one, zip(pngs, records), chunksize=4)))  # [N, combos, 3]
    means = scores.mean(axis=0)
    table = [{**combo, "accuracy": float(a), "fp": float(fp), "fn": float(fn), "f1": float(lane_f1(fp, fn))}
             for combo, (a, fp, fn) in zip(grid_combos(), means)]

    def distance(entry):
        return sum(abs(GRID[k].index(entry[k]) - GRID[k].index(DEFAULT[k])) for k in GRID)

    best = max(table, key=lambda e: (round(e["f1"], 4), round(e["accuracy"], 4), -distance(e)))
    return best, table


def official_eval(predictions, gt_records, pred_path):
    """예측을 JSON-lines 로 쓰고 공식 스크립트를 그대로 실행해 Accuracy/FP/FN 을 얻는다."""
    pred_path = Path(pred_path)
    write_json_lines(predictions, pred_path)
    gt_path = pred_path.with_name(pred_path.stem + "_gt.json")
    write_json_lines(gt_records, gt_path)
    result = subprocess.run([sys.executable, str(EVALUATOR), str(pred_path), str(gt_path)],
                            capture_output=True, text=True, check=True)
    gt_path.unlink()
    values = {item["name"].lower(): item["value"] for item in json.loads(result.stdout.strip().splitlines()[-1])}
    values["f1"] = lane_f1(values["fp"], values["fn"])
    return values


# ---------------------------------------------------------------- GPU 추론
def probability_u8(model, image, size, device, tta=False):
    """PIL RGB(원본) -> uint8 확률맵(원본 해상도). 로짓 업샘플 후 sigmoid, TTA 는 로짓 평균."""
    import torch
    from torch.nn import functional as F

    height, width = size
    small = np.asarray(image.resize((width, height), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    x = torch.from_numpy(small).permute(2, 0, 1).unsqueeze(0).contiguous().to(device)
    logits = model(x)
    if tta:
        logits = 0.5 * (logits + torch.flip(model(torch.flip(x, dims=[3])), dims=[3]))
    logits = F.interpolate(logits, size=(image.size[1], image.size[0]), mode="bilinear", align_corners=False)
    return to_u8(torch.sigmoid(logits)[0, 0].float().cpu().numpy())


def cache_probabilities(model, rows, size, device, out_dir, tta=False):
    import torch

    out_dir.mkdir(parents=True, exist_ok=True)
    pngs = []
    with torch.inference_mode():
        for row in rows:
            with Image.open(DATA / row["image"]) as source:
                image = source.convert("RGB")
            u8 = probability_u8(model, image, size, device, tta)
            png = out_dir / (Path(row["image"]).stem + ".png")
            Image.fromarray(u8).save(png, compress_level=1)
            pngs.append(png)
    return pngs


def timed_test_pass(model, rows, records, size, device, tau_dice, pp, tta=False, warmup=10):
    """test 1회 실행. run_time = 이미지 열기부터 후처리 끝까지 (사전 등록 §4.3)."""
    import torch

    config = PostprocessConfig(**pp)
    by_raw = {r["raw_file"]: r for r in records}

    def predict(row):
        record = by_raw[row["raw_file"]]
        torch.cuda.synchronize()
        start = time.perf_counter()
        with Image.open(DATA / row["image"]) as source:
            image = source.convert("RGB")
        u8 = probability_u8(model, image, size, device, tta)
        lanes = mask_to_lanes(binarize(u8, config.threshold), record["h_samples"], config)
        elapsed = (time.perf_counter() - start) * 1000
        return u8, lanes, elapsed

    predictions, pos, neg = [], [], []
    with torch.inference_mode():
        for row in rows[:warmup]:
            predict(row)
        for i, row in enumerate(rows):
            u8, lanes, elapsed = predict(row)
            predictions.append(prediction_record(row["raw_file"], lanes, elapsed))
            p, n = histograms(u8, load_gt(row))
            pos.append(p)
            neg.append(n)
            if (i + 1) % 500 == 0:
                print(f"test {i + 1}/{len(rows)}", flush=True)
    return predictions, np.stack(pos), np.stack(neg)


def dice_summary(pos, neg, tau):
    tp, fp, fn = counts_at(pos, neg, tau)
    per_image = dice_from_counts(tp, fp, fn)
    total_tp, total_fp, total_fn = int(tp.sum()), int(fp.sum()), int(fn.sum())
    return per_image, {
        "tau": tau, "n": len(per_image), "mean_dice": float(per_image.mean()),
        "global_dice": float(dice_from_counts(total_tp, total_fp, total_fn)),
        "global_precision": total_tp / max(total_tp + total_fp, 1),
        "global_recall": total_tp / max(total_tp + total_fn, 1),
        "empty_predictions": int(((tp + fp) == 0).sum()), "empty_gt": int(((tp + fn) == 0).sum()),
    }


def load_records(split):
    names = {"sel": ["label_data_0531.json"], "sel0601": ["label_data_0601.json"], "test": ["test_label.json"]}
    return [r for n in names[split] for r in read_json_lines(DATA / "tusimple" / n)]
