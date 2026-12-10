"""CULane 파이프라인 진단 (설정을 고르지 않는다). 저장소 파일은 읽기만 한다."""
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(sys.argv[1])
sys.path.insert(0, str(ROOT / "src"))
from lane_segmentation.culane import CATEGORIES, count_image, read_lines_file, lines_path  # noqa

DATA = ROOT / "data" / "culane"
PRED = ROOT / "experiments" / "culane_pred"
rng = random.Random(0)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 60

sample = {}
for cat, name in CATEGORIES.items():
    ents = [l.split()[0] for l in (DATA / "list" / "test_split" / name).read_text(encoding="utf-8").splitlines() if l.strip()]
    sample[cat] = rng.sample(ents, min(N, len(ents)))

out = {}
# A) GT vs GT
tot = np.zeros(3, int)
for cat, ents in sample.items():
    for e in ents:
        gt = read_lines_file(lines_path(DATA, e))
        tot += count_image(gt, gt)
out["A_gt_vs_gt_tp_fp_fn"] = tot.tolist()

# B) GT lines (16 px) vs w16 mask
def draw(lanes, width):
    c = np.zeros((590, 1640), np.uint8)
    for l in lanes:
        pts = np.round(np.asarray(l)).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(c, [pts], False, 1, thickness=width)
    return c.astype(bool)

B = {}
for cat, ents in sample.items():
    d, cnt_eq, n = [], 0, 0
    for e in ents:
        gt = read_lines_file(lines_path(DATA, e))
        m = np.asarray(Image.open(DATA / "laneseg_label_w16_test" / (e.lstrip("/").rsplit(".", 1)[0] + ".png")))
        g = draw(gt, 16)
        mb = m > 0
        s = g.sum() + mb.sum()
        d.append(1.0 if s == 0 else 2 * (g & mb).sum() / s)
        cnt_eq += int(len(gt) == len(set(np.unique(m)) - {0}))
        n += 1
    B[cat] = {"dice_gtline16_vs_w16": round(float(np.mean(d)), 4), "min": round(float(np.min(d)), 4),
              "lane_count_equal_frac": cnt_eq / n}
out["B"] = B

# C) predicted points vs GT lanes: signed dx at same y
def interp_x(lane, y):
    ys = np.array([p[1] for p in lane]); xs = np.array([p[0] for p in lane])
    o = np.argsort(ys); ys, xs = ys[o], xs[o]
    if y < ys[0] or y > ys[-1]:
        return None
    return float(np.interp(y, ys, xs))

C = {}
for run in ("B0_s42_P", "E1_s42_P", "B0_s42_S"):
    C[run] = {}
    for cat, ents in sample.items():
        if cat == "crossroad":
            continue
        dxs, n_pred, n_gt, ys_pred, ys_gt = [], 0, 0, [], []
        for e in ents:
            gt = read_lines_file(lines_path(DATA, e))
            pred = read_lines_file(lines_path(PRED / run, e))
            n_pred += len(pred); n_gt += len(gt)
            ys_gt += [p[1] for l in gt for p in l]
            for l in pred:
                for x, y in l:
                    ys_pred.append(y)
                    cands = [interp_x(g, y) for g in gt]
                    cands = [c - x for c in cands if c is not None]
                    if cands:
                        dxs.append(min(cands, key=abs))
        dxs = np.array(dxs)
        C[run][cat] = {
            "pred_lanes": n_pred, "gt_lanes": n_gt, "pts": len(dxs),
            "median_signed_dx": round(float(np.median(dxs)), 1) if len(dxs) else None,
            "median_abs_dx": round(float(np.median(np.abs(dxs))), 1) if len(dxs) else None,
            "frac_abs_dx_lt15": round(float((np.abs(dxs) < 15).mean()), 3) if len(dxs) else None,
            "pred_y_min_med": [round(float(np.min(ys_pred)), 0), round(float(np.median(ys_pred)), 0)] if ys_pred else None,
            "gt_y_min_med": [round(float(np.min(ys_gt)), 0), round(float(np.median(ys_gt)), 0)] if ys_gt else None,
        }
out["C"] = C

# D) mean brightness per category (diagnostic only)
D = {}
for cat, ents in sample.items():
    v = [np.asarray(Image.open(DATA / e.lstrip("/")).convert("RGB"), dtype=np.float32).mean() for e in ents[:30]]
    D[cat] = round(float(np.mean(v)), 1)
out["D_mean_rgb_0_255"] = D
print(json.dumps(out, indent=1, ensure_ascii=False))
