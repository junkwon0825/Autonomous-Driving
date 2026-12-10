"""CULane test 데이터 점검 -> results/culane/data_check.json (이미지·.lines.txt·범주 목록·w16 마스크 1:1)."""
import json
from pathlib import Path

D = Path("data/culane")
entries = [l.split()[0] for l in (D / "list/test.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
split = D / "list/test_split"
cats = {p.name: [l.split()[0] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] for p in sorted(split.glob("test*.txt"))}
stem = lambda e: e.lstrip("/").rsplit(".", 1)[0]
miss_img = [e for e in entries if not (D / e.lstrip("/")).is_file()]
miss_lines = [e for e in entries if not (D / (stem(e) + ".lines.txt")).is_file()]
miss_mask = [e for e in entries if not (D / "laneseg_label_w16_test" / (stem(e) + ".png")).is_file()]
want = {stem(e) for e in entries}
masks = {str(p.relative_to(D / "laneseg_label_w16_test")).replace("\\", "/")[:-4] for p in (D / "laneseg_label_w16_test").rglob("*.png")}
extra_masks = sorted(masks - want)
all_cat = [e for v in cats.values() for e in v]
out = {
    "test_images": len(entries), "unique_entries": len(set(entries)),
    "category_counts": {k: len(v) for k, v in cats.items()}, "category_sum": len(all_cat),
    "category_union_equals_test": {e.lstrip("/") for e in all_cat} == {e.lstrip("/") for e in entries},
    "note": "test.txt 항목은 앞에 / 가 있고 범주 목록은 없다. 비교 시 정규화함",
    "missing_images": {"n": len(miss_img), "examples": miss_img[:5]},
    "missing_lines_txt": {"n": len(miss_lines), "examples": miss_lines[:5]},
    "missing_w16_masks": {"n": len(miss_mask), "examples": miss_mask[:5]},
    "w16_mask_files": len(masks), "w16_masks_not_in_test": {"n": len(extra_masks), "examples": extra_masks[:5]},
}
Path("results/culane").mkdir(parents=True, exist_ok=True)
Path("results/culane/data_check.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
