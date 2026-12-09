"""CULane 범주별 평가 (비공식 Python 재구현, lane_segmentation/culane.py).

python scripts/evaluate_culane.py --gt-root data/culane --pred-root <예측 .lines.txt 루트> --output results/culane_eval.json
GT/예측 배치: <root>/driver_xxx/<clip>.MP4/<frame>.lines.txt
"""
import argparse
import json
from pathlib import Path

from lane_segmentation.culane import CATEGORIES, evaluate_list


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--list-dir", default="data/culane/list/test_split")
    p.add_argument("--gt-root", required=True)
    p.add_argument("--pred-root", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()
    results = {"note": "unofficial Python re-implementation; not comparable with official-tool numbers"}
    for category, name in CATEGORIES.items():
        results[category] = evaluate_list(Path(args.list_dir) / name, args.gt_root, args.pred_root)
        if category == "crossroad":  # GT 차선이 없는 범주: FP 개수만 의미가 있다
            results[category] = {k: results[category][k] for k in ("images", "fp")}
        print(category, results[category], flush=True)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
