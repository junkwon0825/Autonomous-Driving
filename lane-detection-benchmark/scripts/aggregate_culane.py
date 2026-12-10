"""한 실행의 평가 결과 + 이미지별 Dice -> results/culane/<run>_<mode>.json (전체 F1은 TP/FP/FN 합)."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from lane_segmentation.culane import CATEGORIES, f1_from_counts

p = argparse.ArgumentParser()
p.add_argument("--eval", required=True)
p.add_argument("--pred-dir", required=True)
p.add_argument("--output", required=True)
a = p.parse_args()
ev = json.loads(Path(a.eval).read_text(encoding="utf-8"))
rows = {}
with (Path(a.pred_dir) / "per_image.csv").open(encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows[r["image"].lstrip("/")] = r
out = {"run_dir": Path(a.pred_dir).name, "unofficial_python_f1": True, "categories": {}}
tot = np.zeros(3, dtype=np.int64)
for cat, name in CATEGORIES.items():
    names = [l.split()[0].lstrip("/") for l in Path("data/culane/list/test_split", name).read_text(encoding="utf-8").splitlines() if l.strip()]
    sel = [rows[n] for n in names]
    dice = [float(r["dice"]) for r in sel if r["dice"] != ""]
    entry = dict(ev[cat])
    entry["dice_mean"] = float(np.mean(dice)) if dice else None
    entry["dice_n"] = len(dice)
    entry["errors"] = sum(1 for r in sel if r["error"])
    entry["empty_predictions"] = sum(1 for r in sel if int(r["lanes"]) == 0)
    entry["mean_run_ms"] = float(np.mean([float(r["run_ms"]) for r in sel]))
    out["categories"][cat] = entry
    tot += [entry.get("tp", 0), entry["fp"], entry.get("fn", 0)]
out["overall"] = {**f1_from_counts(*(int(v) for v in tot)), "images": len(rows),
                  "note": "crossroad 는 FP 만 합산 (GT 차선 없음)"}
out["errors_total"] = sum(1 for r in rows.values() if r["error"])
out["mean_run_ms_all"] = float(np.mean([float(r["run_ms"]) for r in rows.values()]))
Path(a.output).parent.mkdir(parents=True, exist_ok=True)
Path(a.output).write_text(json.dumps(out, indent=2), encoding="utf-8")
print(a.output, "overall", out["overall"]["f1"])
