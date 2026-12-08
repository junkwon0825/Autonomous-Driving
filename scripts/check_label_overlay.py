"""데이터 동일성 확정용: TuSimple 라벨 JSON을 굵기 k로 그려 Kaggle 마스크와 Dice 비교.

예) python scripts/check_label_overlay.py --labels data/tusimple/label_data_0313.json data/tusimple/label_data_0531.json \
      data/tusimple/label_data_0601.json --mask-root data/raw/lanesegmentationchallenge/train/train/lane-masks \
      --thickness 16 20 24 28 --sample 300 --output results/dataset_identity_overlay.json
"""
import argparse
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image

from lane_segmentation.tusimple import dice, rasterize_lanes, raw_file_to_kaggle_name, read_json_lines


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--labels", nargs="+", required=True)
    p.add_argument("--mask-root", required=True)
    p.add_argument("--thickness", nargs="+", type=int, default=[16, 20, 24, 28])
    p.add_argument("--sample", type=int, default=0, help="0이면 전체")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output", required=True)
    args = p.parse_args()

    records = [r for path in args.labels for r in read_json_lines(path)]
    mask_root = Path(args.mask_root)
    names = [raw_file_to_kaggle_name(r["raw_file"]) for r in records]
    missing = [n for n in names if not (mask_root / n).is_file()]
    if args.sample:
        random.Random(args.seed).shuffle(records)
        records = records[: args.sample]

    scores = {k: [] for k in args.thickness}
    for r in records:
        path = mask_root / raw_file_to_kaggle_name(r["raw_file"])
        if not path.is_file():
            continue
        target = np.asarray(Image.open(path).convert("L")) > 127
        for k in args.thickness:
            scores[k].append(dice(rasterize_lanes(r["lanes"], r["h_samples"], k), target))

    summary = {
        "label_records": len(names), "unique_names": len(set(names)), "missing_masks": len(missing),
        "missing_examples": missing[:5], "evaluated": len(next(iter(scores.values()))),
        "dice_by_thickness": {k: {"mean": float(np.mean(v)), "p05": float(np.percentile(v, 5)), "min": float(np.min(v))}
                              for k, v in scores.items() if v},
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
