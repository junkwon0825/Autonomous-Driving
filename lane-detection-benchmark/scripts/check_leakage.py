"""사전 등록 §8.2 누수 점검. 차단 항목 위반 시 종료 코드 1."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def rows(split):
    with (DATA / "splits" / f"{split}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def md5(path):
    return hashlib.md5(path.read_bytes()).hexdigest()


def ahash(path):
    with Image.open(path) as im:
        a = np.asarray(im.convert("L").resize((8, 8), Image.Resampling.BILINEAR), dtype=np.float32)
    return np.packbits((a > a.mean()).ravel())


def clip_number(row):
    stem = row["raw_file"].split("/")[2].split("_")[0]
    return stem


def main():
    splits = {s: rows(s) for s in ("train", "sel", "test")}
    checks, fail = {}, []

    def check(name, value, ok=None):
        checks[name] = {"value": value, "pass": ok}
        if ok is False:
            fail.append(name)

    counts = {s: len(r) for s, r in splits.items()}
    check("L1_counts", counts, counts == {"train": 3268, "sel": 358, "test": 2782})
    paths = {s: {r["image"] for r in v} for s, v in splits.items()}
    check("L2_path_overlap_train_sel", len(paths["train"] & paths["sel"]), not paths["train"] & paths["sel"])
    groups = {s: sorted({r["sequence_id"] for r in splits[s]}) for s in ("train", "sel")}
    check("L3_groups", groups, groups == {"train": ["0313", "0601"], "sel": ["0531"]})
    digests = {s: [md5(DATA / r["image"]) for r in v] for s, v in splits.items()}
    sets = {s: set(v) for s, v in digests.items()}
    for a, b, expected in (("train", "sel", 0), ("train", "test", 0), ("sel", "test", 7)):
        n = len(sets[a] & sets[b])
        check(f"L4_md5_{a}_{b}", n, n == expected)
    dup_sel = [r["raw_file"] for r, d in zip(splits["test"], digests["test"]) if d in sets["sel"]]
    check("L4_test_images_identical_to_sel", dup_sel)
    # L5/L6: 19자리 클립 이름만 시간 정보로 해석
    def stamps(split, group=None):
        return np.array(sorted(int(clip_number(r)) for r in splits[split]
                               if len(clip_number(r)) == 19 and (group is None or r["sequence_id"] == group)), dtype=np.int64)
    tr, sel, te = stamps("train"), stamps("sel"), stamps("test")
    check("L5_clipnumber_train_sel", len(np.intersect1d(tr, sel)), len(np.intersect1d(tr, sel)) == 0)
    check("L5_clipnumber_train_test", len(np.intersect1d(tr, te)), len(np.intersect1d(tr, te)) == 0)
    check("L5_clipnumber_sel_test", len(np.intersect1d(sel, te)), len(np.intersect1d(sel, te)) == 7)

    def nearest_gap_s(x, ref):
        i = np.clip(np.searchsorted(ref, x), 1, len(ref) - 1)
        return np.minimum(np.abs(x - ref[i - 1]), np.abs(x - ref[i])) / 1e9

    for name, x, ref in (("test0601_to_train0601", stamps("test", "0601"), stamps("train", "0601")),
                         ("test_to_sel", te, sel), ("sel_to_test", sel, te), ("train_to_sel", tr, sel)):
        gap = nearest_gap_s(x, ref)
        check(f"L6_gap_{name}", {"n": len(gap), "min_s": float(gap.min()), "within_1.5s": int((gap <= 1.5).sum()),
                                 "within_3s": int((gap <= 3).sum()), "within_10s": int((gap <= 10).sum())})
    train_hash = np.stack([ahash(DATA / r["image"]) for r in splits["train"]])
    near = {}
    for s in ("sel", "test"):
        n = 0
        for r in splits[s]:
            distance = np.unpackbits(train_hash ^ ahash(DATA / r["image"]), axis=1).sum(axis=1)
            n += int((distance <= 4).any())
        near[s] = n
    check("L7_ahash_le4_images_with_train_neighbor", near)
    names = {s: {Path(r["image"]).name for r in v} for s, v in splits.items()}
    check("L8_filename_collision_trainsel_vs_test", len((names["train"] | names["sel"]) & names["test"]),
          not (names["train"] | names["sel"]) & names["test"])
    leaked = [s for s in ("train", "sel") for r in splits[s] if "test" in r["mask"] or "/test/" in r["image"]]
    check("L10_test_paths_in_train_or_sel", len(leaked), not leaked)
    out = {"failed": fail, "checks": checks}
    (ROOT / "results" / "leakage_check.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
