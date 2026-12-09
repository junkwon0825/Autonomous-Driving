"""체크포인트 -> TuSimple 예측 JSON (+ 선택: 확률맵 캐시).

예) python scripts/predict_tusimple.py --config configs/baseline.yaml --checkpoint experiments/baseline/best.pt \
      --tasks data/tusimple/test_tasks_0627.json --image-root data/raw/lanesegmentationchallenge/test/test/frames \
      --threshold 0.35 --output results/tusimple/baseline_test_pred.json
평가는 공식 lane.py:  python third_party/tusimple/lane.py <pred.json> data/tusimple/test_label.json
"""
import argparse
import time
from pathlib import Path

import numpy as np
import torch
import yaml
from PIL import Image
from torch.nn import functional as F

from lane_segmentation.evaluate import load_checkpoint
from lane_segmentation.train import select_device
from lane_segmentation.tusimple import (
    PostprocessConfig, mask_to_lanes, prediction_record, raw_file_to_kaggle_name, read_json_lines, write_json_lines,
)


@torch.inference_mode()
def probability_map(model, image_path, image_size, device):
    with Image.open(image_path) as src:
        image = src.convert("RGB")
    h, w = image_size
    x = torch.from_numpy(np.asarray(image.resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0)
    logits = model(x.permute(2, 0, 1).unsqueeze(0).to(device))
    logits = F.interpolate(logits, size=(image.size[1], image.size[0]), mode="bilinear", align_corners=False)
    return torch.sigmoid(logits)[0, 0].cpu().numpy()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--tasks", required=True, help="test_tasks_0627.json 또는 label_data_*.json (raw_file, h_samples 사용)")
    p.add_argument("--image-root", required=True, help="Kaggle 형식 파일명이 있는 폴더")
    p.add_argument("--threshold", type=float, required=True, help="보고용이 아닌 split에서 고른 값")
    p.add_argument("--output", required=True)
    p.add_argument("--save-prob-dir", default=None, help="확률맵 uint8 PNG 캐시 (후처리 튜닝 재사용)")
    args = p.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    device = select_device(cfg.get("device", "auto"))
    model, _ = load_checkpoint(args.checkpoint, device)
    pp = PostprocessConfig(threshold=args.threshold)
    prob_dir = Path(args.save_prob_dir) if args.save_prob_dir else None
    if prob_dir:
        prob_dir.mkdir(parents=True, exist_ok=True)

    records = []
    for i, task in enumerate(read_json_lines(args.tasks)):
        name = raw_file_to_kaggle_name(task["raw_file"])
        if device.type == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        prob = probability_map(model, Path(args.image_root) / name, tuple(cfg["image_size"]), device)
        lanes = mask_to_lanes(prob, task["h_samples"], pp)
        run_ms = (time.perf_counter() - t0) * 1000
        records.append(prediction_record(task["raw_file"], lanes, run_ms))
        if prob_dir:
            Image.fromarray((prob * 255).astype(np.uint8)).save(prob_dir / name.replace(".jpg", ".png"))
        if (i + 1) % 200 == 0:
            print(f"{i + 1} images")
    write_json_lines(records, args.output)
    print(f"wrote {len(records)} predictions -> {args.output}")


if __name__ == "__main__":
    main()
