"""동일성 확정: 학습 3,626장 전체를 굵기 12~32(2px)로 overlay Dice + 테스트 raw_file 1:1 대응 확인."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from lane_segmentation.tusimple import dice, rasterize_lanes, raw_file_to_kaggle_name, read_json_lines

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "lanesegmentationchallenge"
LABELS = ROOT / "data" / "tusimple"
THICKNESS = list(range(12, 33, 2))


def score(record):
    name = raw_file_to_kaggle_name(record["raw_file"])
    target = np.asarray(Image.open(RAW / "train/train/lane-masks" / name).convert("L")) > 127
    return name, [dice(rasterize_lanes(record["lanes"], record["h_samples"], k), target) for k in THICKNESS]


def main():
    records = [r for f in ("0313", "0531", "0601") for r in read_json_lines(LABELS / f"label_data_{f}.json")]
    names = [raw_file_to_kaggle_name(r["raw_file"]) for r in records]
    train_masks = {p.name for p in (RAW / "train/train/lane-masks").glob("*.jpg")}
    train_frames = {p.name for p in (RAW / "train/train/frames").glob("*.jpg")}
    with ProcessPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(score, [r for r, n in zip(records, names) if n in train_masks], chunksize=16))
    matrix = np.array([s for _, s in results])
    by_k = {
        str(k): {"mean": float(matrix[:, i].mean()), "p05": float(np.percentile(matrix[:, i], 5)),
                 "min": float(matrix[:, i].min())}
        for i, k in enumerate(THICKNESS)
    }
    best = max(THICKNESS, key=lambda k: by_k[str(k)]["mean"])
    test_names = [raw_file_to_kaggle_name(r["raw_file"]) for r in read_json_lines(LABELS / "test_label.json")]
    test_frames = {p.name for p in (RAW / "test/test/frames").glob("*.jpg")}
    summary = {
        "train": {
            "label_records": len(names), "unique_names": len(set(names)),
            "kaggle_masks": len(train_masks), "kaggle_frames": len(train_frames),
            "names_match_exactly": set(names) == train_masks == train_frames and len(names) == len(set(names)),
            "evaluated": len(results),
        },
        "dice_by_thickness": by_k,
        "best_thickness": best,
        "best_mean_dice": by_k[str(best)]["mean"],
        "best_p05_dice": by_k[str(best)]["p05"],
        "test": {
            "label_records": len(test_names), "unique_names": len(set(test_names)),
            "kaggle_frames": len(test_frames),
            "one_to_one": set(test_names) == test_frames and len(test_names) == len(set(test_names)),
        },
    }
    out = ROOT / "results"
    (out / "dataset_identity_overlay.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    i = THICKNESS.index(best)
    with (out / "dataset_identity_per_image.csv").open("w", encoding="utf-8") as f:
        f.write("name,dice_at_best_thickness\n")
        f.writelines(f"{n},{s[i]:.6f}\n" for n, s in results)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
