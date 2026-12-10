"""진단 2: 예측 점의 세로 위치, 매칭 실패 IoU 분포, shadow Dice 0 사례."""
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

ROOT = Path(sys.argv[1])
sys.path.insert(0, str(ROOT / "src"))
from lane_segmentation.culane import CATEGORIES, iou_matrix, read_lines_file, lines_path  # noqa

DATA = ROOT / "data" / "culane"
PRED = ROOT / "experiments" / "culane_pred"
rng = random.Random(1)
N = int(sys.argv[2])
sample = {}
for cat, name in CATEGORIES.items():
    ents = [l.split()[0] for l in (DATA / "list" / "test_split" / name).read_text(encoding="utf-8").splitlines() if l.strip()]
    sample[cat] = (ents, rng.sample(ents, min(N, len(ents))))

out = {}
# GT top y over whole category (cheap: text only)
gt_top = {}
for cat, (ents, _) in sample.items():
    tops = []
    for e in ents:
        for l in read_lines_file(lines_path(DATA, e)):
            tops.append(min(p[1] for p in l))
    gt_top[cat] = [float(np.percentile(tops, q)) for q in (1, 50)] if tops else None
out["gt_lane_top_y_p1_p50_all_images"] = gt_top

bins = [0, 0.1, 0.3, 0.5, 1.01]
for run in ("B0_s42_P", "E1_s42_P"):
    res = {}
    for cat, (_, smp) in sample.items():
        above, pts = 0, 0
        un_pred_best, un_gt_best = [], []
        for e in smp:
            gt = read_lines_file(lines_path(DATA, e))
            pred = read_lines_file(lines_path(PRED / run, e))
            for l in pred:
                pts += len(l); above += sum(1 for _, y in l if y < 250)
            if not pred:
                un_gt_best += [0.0] * len(gt); continue
            if not gt:
                un_pred_best += [0.0] * len(pred); continue
            m = iou_matrix(gt, pred)
            r, c = linear_sum_assignment(m, maximize=True)
            matched_g = {i for i, j in zip(r, c) if m[i, j] > 0.5}
            matched_p = {j for i, j in zip(r, c) if m[i, j] > 0.5}
            un_pred_best += [float(m[:, j].max()) for j in range(len(pred)) if j not in matched_p]
            un_gt_best += [float(m[i, :].max()) for i in range(len(gt)) if i not in matched_g]
        res[cat] = {
            "frac_pred_pts_y_lt250": round(above / pts, 3) if pts else None,
            "unmatched_pred_maxIoU_hist[0,.1,.3,.5]": np.histogram(un_pred_best, bins)[0].tolist(),
            "unmatched_gt_maxIoU_hist[0,.1,.3,.5]": np.histogram(un_gt_best, bins)[0].tolist(),
        }
    out[run] = res

# shadow dice 0 case search over all shadow images (GT lines non-empty but mask empty or vice versa)
odd = []
for e in sample["shadow"][0]:
    gt = read_lines_file(lines_path(DATA, e))
    m = np.asarray(Image.open(DATA / "laneseg_label_w16_test" / (e.lstrip("/").rsplit(".", 1)[0] + ".png")))
    nm = len(set(np.unique(m)) - {0})
    if nm != len(gt):
        odd.append((e, len(gt), nm))
out["shadow_lanecount_mismatch"] = {"n": len(odd), "examples": odd[:5]}
print(json.dumps(out, indent=1))
