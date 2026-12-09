"""사전 등록 §7: 0531 하위 36장 맹검 overlay 생성 / 태그 집계.

python scripts/failure_overlays.py make                # results/failures/blind/*.jpg + key.csv(태깅자는 열지 않는다)
python scripts/failure_overlays.py count               # results/failures/tags.csv (blind_id,tags,note) 집계
"""
import argparse
import collections
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from lane_segmentation.evaluation import binarize, load_gt
from lane_segmentation.experiment import DATA, ROOT, read_manifest

OUT = ROOT / "results" / "failures"
TAGS = ("먼 차선", "바랜 노면", "가림", "라벨 차이", "기타")


def worst(run, n=36):
    with (ROOT / "results" / "runs" / run / "sel_per_image.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return sorted(rows, key=lambda r: (float(r["dice"]), r["image"]))[:n]


def overlay(row, run, tau):
    with Image.open(DATA / row["image"]) as source:
        original = np.asarray(source.convert("RGB"))
    gt = load_gt(row)
    png = ROOT / "results" / "prob_cache" / run / "sel" / (Path(row["image"]).stem + ".png")
    pred = binarize(np.asarray(Image.open(png)), tau)
    mixed = original.astype(np.float32).copy()
    for mask, color in ((gt & ~pred, (0, 255, 0)), (pred & ~gt, (255, 0, 0)), (gt & pred, (255, 255, 0))):
        mixed[mask] = mixed[mask] * 0.45 + np.array(color) * 0.55
    return Image.fromarray(np.concatenate([original, mixed.astype(np.uint8)], axis=1))


def make():
    decisions = json.loads((ROOT / "results" / "phase2_decisions.json").read_text(encoding="utf-8"))
    runs = ["B0_s42"] + ([f"{decisions['best']}_s42"] if decisions["best"] != "B0" else [])
    manifest = {r["image"]: r for r in read_manifest("sel")}
    items = []
    for run in runs:
        tau = json.loads((ROOT / "results" / "runs" / run / "selection.json").read_text(encoding="utf-8"))["tau_dice"]
        items += [(run, tau, r["image"], float(r["dice"])) for r in worst(run)]
    order = np.random.default_rng(42).permutation(len(items))
    blind = OUT / "blind"
    blind.mkdir(parents=True, exist_ok=True)
    with (OUT / "key.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("blind_id", "run", "image", "dice", "tau"))
        for i, k in enumerate(order):
            run, tau, image, dice = items[k]
            blind_id = f"{i:03d}"
            canvas = overlay(manifest[image], run, tau)
            draw = ImageDraw.Draw(canvas)
            draw.rectangle((0, 0, 70, 22), fill=(0, 0, 0))
            draw.text((6, 5), blind_id, fill=(255, 255, 255))
            canvas.save(blind / f"{blind_id}.jpg", quality=88)
            writer.writerow((blind_id, run, image, f"{dice:.6f}", tau))
    overlap = len({i[2] for i in items if i[0] == runs[0]} & {i[2] for i in items if i[0] == runs[-1]})
    print(f"{len(items)} overlays, runs={runs}, shared images={overlap if len(runs) > 1 else len(items)}")


def count():
    with (OUT / "key.csv").open(encoding="utf-8") as f:
        key = {r["blind_id"]: r for r in csv.DictReader(f)}
    with (OUT / "tags.csv").open(encoding="utf-8-sig") as f:
        tags = {r["blind_id"].zfill(3): r for r in csv.DictReader(f)}
    assert set(tags) == set(key), (len(tags), len(key))
    runs = sorted({r["run"] for r in key.values()})
    counts = {run: collections.Counter() for run in runs}
    totals = collections.Counter(r["run"] for r in key.values())
    dices = collections.defaultdict(list)
    for blind_id, row in key.items():
        labels = [t.strip() for t in tags[blind_id]["tags"].split(";") if t.strip()]
        assert labels and set(labels) <= set(TAGS), (blind_id, labels)
        counts[row["run"]].update(labels)
        dices[row["run"]].append(float(row["dice"]))
    images = {run: {r["image"] for r in key.values() if r["run"] == run} for run in runs}
    summary = {
        "label": "AI 시각 판정, 사람 검토 필요", "split": "0531 (선택 split)",
        "runs": {run: {"n": totals[run], "mean_dice_of_worst": float(np.mean(dices[run])),
                       "tags": {t: counts[run][t] for t in TAGS}} for run in runs},
        "shared_images": len(set.intersection(*images.values())),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = ["# 실패 유형 건수 — AI 시각 판정, 사람 검토 필요", "",
             "0531(선택 split)에서 각 모델의 Dice 하위 36장. 복수 태그 허용이라 합계가 36을 넘을 수 있다. 모델명·Dice를 가린 상태로 태깅했다.", "",
             "| 태그 | " + " | ".join(runs) + " |", "|---|" + "---:|" * len(runs)]
    lines += [f"| {t} | " + " | ".join(str(counts[r][t]) for r in runs) + " |" for t in TAGS]
    lines += ["| 하위 36장 평균 Dice | " + " | ".join(f"{np.mean(dices[r]):.4f}" for r in runs) + " |", "",
              f"두 모델 하위 36장 중 겹치는 이미지: {summary['shared_images']}장",
              "overlay: `results/failures/blind/` (초록 = GT만, 빨강 = 예측만, 노랑 = 겹침), 대응표 `key.csv`, 태그 `tags.csv`"]
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("make", "count"))
    {"make": make, "count": count}[parser.parse_args().step]()
