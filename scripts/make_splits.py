"""Phase 2 고정 분할 manifest 생성: 학습 0313+0601 / 선택 0531 / 보고 TuSimple test.

경로는 data/ 기준 상대 경로. test 정답 마스크는 scripts/make_test_masks.py 가 만든다.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from lane_segmentation.tusimple import raw_file_to_kaggle_name, read_json_lines

ROOT = Path(__file__).resolve().parents[1]
RAW = "raw/lanesegmentationchallenge"


def rows_for(label_files, split, gt_dir=None):
    rows = []
    for label_file in label_files:
        for record in read_json_lines(label_file):
            name = raw_file_to_kaggle_name(record["raw_file"])
            if split == "test":
                image = f"{RAW}/test/test/frames/{name}"
                mask = f"tusimple/test_masks/{Path(name).stem}.png"
            else:
                image = f"{RAW}/train/train/frames/{name}"
                mask = f"{RAW}/train/train/lane-masks/{name}"
            rows.append({"image": image, "mask": mask, "sequence_id": name.split("_", 1)[0].split("-")[0],
                         "raw_file": record["raw_file"],
                         "gt": f"tusimple/{gt_dir}/{Path(name).stem}.png" if gt_dir else ""})
    return sorted(rows, key=lambda r: r["image"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output-dir", default=str(ROOT / "data" / "splits"))
    p.add_argument("--report", default=str(ROOT / "results" / "splits.json"))
    args = p.parse_args()
    labels = ROOT / "data" / "tusimple"
    splits = {
        "train": rows_for([labels / "label_data_0313.json", labels / "label_data_0601.json"], "train"),
        "sel": rows_for([labels / "label_data_0531.json"], "sel", "sel0531_masks"),
        "sel0601": rows_for([labels / "label_data_0601.json"], "sel", "sel0601_masks"),
        "test": rows_for([labels / "test_label.json"], "test", "test_masks"),
    }
    expected = {"train": 3268, "sel": 358, "sel0601": 410, "test": 2782}
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    report = {"counts": {}, "sha256": {}, "overlap": {}}
    for split, rows in splits.items():
        assert len(rows) == expected[split], (split, len(rows))
        assert all((ROOT / "data" / r["image"]).is_file() for r in rows), f"missing image in {split}"
        path = out / f"{split}.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=("image", "mask", "sequence_id", "raw_file", "gt"), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        report["counts"][split] = len(rows)
        report["sha256"][split] = hashlib.sha256(path.read_bytes()).hexdigest()
    for a, b in (("train", "sel"), ("train", "test"), ("sel", "test")):
        for key in ("image", "raw_file"):
            n = len({r[key] for r in splits[a]} & {r[key] for r in splits[b]})
            report["overlap"][f"{a}-{b}:{key}"] = n
            assert n == 0
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
