"""CARLA 학습·평가: Phase 2 최고 설정(L1: scratch U-Net, 교차 엔트로피+Dice)을 3클래스로 옮겨 실행.

python scripts/run_carla.py            # 학습(선택 split 으로 early stopping) 후 저자 val 129장 평가 1회
"""
import csv
from pathlib import Path

import numpy as np
import torch

from lane_segmentation import carla
from lane_segmentation.experiment import ROOT, git_state, sha256, write_json

RAW = ROOT / "data" / "carla" / "raw"
RUN = ROOT / "experiments" / "carla_s42"
OUT = ROOT / "results" / "carla"


def main():
    if (OUT / "val.json").is_file():
        raise SystemExit("results/carla/val.json exists; the val set is evaluated once")
    fit, selection, val = carla.split_frames(RAW)
    train_frames = np.array([item[2] for item in fit])
    gaps = np.array([np.abs(train_frames - item[2]).min() for item in val])
    split = {"fit": len(fit), "selection": len(selection), "val": len(val),
             "fit_frames": [fit[0][2], fit[-1][2]], "selection_frames": [selection[0][2], selection[-1][2]],
             "val_nearest_fit_frame_gap": {"median": float(np.median(gaps)), "max": int(gaps.max()),
                                           "within_5_frames": int((gaps <= 5).sum())}}
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "split.json", split)
    print(split, flush=True)
    rows = carla.train(fit, selection, RUN)
    scores, per_image = carla.evaluate(RUN / "best.pt", val)
    selection_scores, _ = carla.evaluate(RUN / "best.pt", selection)
    best_epoch = torch.load(RUN / "best.pt", map_location="cpu", weights_only=True)["epoch"]
    write_json(OUT / "val.json", {
        "grade": "MEASURED", "note": "단일 실행(seed 42)", "metric": "dice_multi = fastai DiceMulti 정의(배경 포함)",
        "val": scores, "selection": selection_scores, "best_epoch": best_epoch, "epochs_run": len(rows),
        "git": git_state(), "checkpoint_sha256": sha256(RUN / "best.pt"),
        "dataset_zip_sha256": "ac825f9d3b2dc8d720667fb077abbbd4a76e963900a1e8df9afe53746742c245",
        "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__})
    for name, data in (("metrics.csv", rows), ("val_per_image.csv", per_image)):
        with (OUT / name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    print(scores)


if __name__ == "__main__":
    main()
