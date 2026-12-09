"""TuSimple 라벨을 동일성 확인에서 고른 굵기로 래스터화 (사전 등록 2.3, 3.1).

data/tusimple/{test_masks, sel0531_masks, sel0601_masks}/<kaggle_stem>.png
"""
import json
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from PIL import Image

from lane_segmentation.tusimple import rasterize_lanes, raw_file_to_kaggle_name, read_json_lines

ROOT = Path(__file__).resolve().parents[1]
SETS = {"test_masks": "test_label.json", "sel0531_masks": "label_data_0531.json",
        "sel0601_masks": "label_data_0601.json"}


def draw(out, thickness, record):
    mask = rasterize_lanes(record["lanes"], record["h_samples"], thickness)
    name = Path(raw_file_to_kaggle_name(record["raw_file"])).stem
    Image.fromarray(mask.astype(np.uint8) * 255).save(out / f"{name}.png")
    return float(mask.mean())


def main():
    thickness = json.loads((ROOT / "results" / "dataset_identity_overlay.json").read_text())["best_thickness"]
    report = {"thickness": thickness}
    for folder, label in SETS.items():
        out = ROOT / "data" / "tusimple" / folder
        out.mkdir(parents=True, exist_ok=True)
        records = read_json_lines(ROOT / "data" / "tusimple" / label)
        with ProcessPoolExecutor(max_workers=8) as pool:
            fractions = list(pool.map(partial(draw, out, thickness), records, chunksize=16))
        report[folder] = {"count": len(fractions), "foreground_fraction": float(np.mean(fractions)),
                          "empty": int(sum(f == 0 for f in fractions))}
    (ROOT / "results" / "gt_masks.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
