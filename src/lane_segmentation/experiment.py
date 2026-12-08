"""Phase 2 공통: 모델 · 손실 · 캐시 데이터 · 학습 (정의는 docs/preregistration.md §0, §1)."""

import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
import yaml
from PIL import Image
from torch import nn
from torch.nn import functional as F

from lane_segmentation.model import UNet
from lane_segmentation.train import set_seed

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
# 사전학습 가중치는 저장소 안(data/, git 제외)에만 받는다.
os.environ.setdefault("HF_HOME", str(DATA / "cache" / "hf"))
os.environ.setdefault("TORCH_HOME", str(DATA / "cache" / "torch"))

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


# ---------------------------------------------------------------- 모델
class Net(nn.Module):
    """[0,1] RGB 입력 -> 로짓. smp 모델은 ImageNet 정규화 + 32 배수 패딩(위아래/좌우 대칭)."""

    def __init__(self, base, normalize=False, multiple=None):
        super().__init__()
        self.base = base
        self.normalize = normalize
        self.multiple = multiple
        self.register_buffer("mean", torch.tensor(IMAGENET_MEAN).view(1, 3, 1, 1), persistent=False)
        self.register_buffer("std", torch.tensor(IMAGENET_STD).view(1, 3, 1, 1), persistent=False)

    def forward(self, x):
        if self.normalize:
            x = (x - self.mean) / self.std
        if not self.multiple:
            return self.base(x)
        height, width = x.shape[-2:]
        pad_h, pad_w = -height % self.multiple, -width % self.multiple
        top, left = pad_h // 2, pad_w // 2
        if pad_h or pad_w:
            x = F.pad(x, (left, pad_w - left, top, pad_h - top))
        return self.base(x)[..., top:top + height, left:left + width]


def build_model(name, pretrained=True):
    """pretrained=False 는 체크포인트를 곧바로 덮어쓸 때 다운로드를 피하기 위한 것."""
    if name == "unet":
        return Net(UNet())
    import segmentation_models_pytorch as smp

    encoder, weights = {
        "resnet34": ("resnet34", "imagenet"),
        "resnet34_scratch": ("resnet34", None),
        "mobilenet_v2": ("mobilenet_v2", "imagenet"),
    }[name]
    base = smp.Unet(encoder_name=encoder, encoder_weights=weights if pretrained else None,
                    in_channels=3, classes=1, activation=None)
    return Net(base, normalize=True, multiple=32)


def load_model(checkpoint_path, device):
    """Phase 2 체크포인트와 기존 baseline 체크포인트(UNet state_dict) 둘 다 읽는다."""
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    name = checkpoint.get("config", {}).get("model", "unet")
    model = build_model(name, pretrained=False)
    state = checkpoint["model_state_dict"]
    if not next(iter(state)).startswith("base."):
        model.base.load_state_dict(state)
    else:
        model.load_state_dict(state)
    return model.to(device).eval(), checkpoint


# ---------------------------------------------------------------- 손실 (사전 등록 §1)
def dice_loss(logits, targets, smooth=1.0):
    p = torch.sigmoid(logits)
    dims = (1, 2, 3)
    score = (2 * (p * targets).sum(dims) + smooth) / (p.sum(dims) + targets.sum(dims) + smooth)
    return 1 - score.mean()


def focal_loss(logits, targets, alpha=0.25, gamma=2.0):
    ce = F.binary_cross_entropy_with_logits(logits, targets, reduction="none")
    p = torch.sigmoid(logits)
    p_t = p * targets + (1 - p) * (1 - targets)
    a_t = alpha * targets + (1 - alpha) * (1 - targets)
    return (a_t * (1 - p_t) ** gamma * ce).mean()


LOSSES = {"bce": ("bce",), "bce_dice": ("bce", "dice"), "focal_dice": ("focal", "dice")}
TERMS = {"bce": F.binary_cross_entropy_with_logits, "dice": dice_loss, "focal": focal_loss}


def compute_loss(name, logits, targets):
    terms = {term: TERMS[term](logits, targets) for term in LOSSES[name]}
    return sum(terms.values()), terms


# ---------------------------------------------------------------- 데이터
def read_manifest(split):
    with (DATA / "splits" / f"{split}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _load_pair(row, size):
    height, width = size
    with Image.open(DATA / row["image"]) as source:
        image = source.convert("RGB").resize((width, height), Image.Resampling.BILINEAR)
    with Image.open(DATA / row["mask"]) as source:
        mask = source.convert("L").resize((width, height), Image.Resampling.NEAREST)
    return np.asarray(image, dtype=np.uint8), (np.asarray(mask) > 127).astype(np.uint8)


def cached_arrays(split, size):
    """LaneSegmentationDataset 과 같은 전처리를 uint8 배열로 한 번만 만들어 둔다."""
    if split == "test":
        raise ValueError("test split is never used for training or early stopping")
    cache = DATA / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    stem = f"{split}_{size[0]}x{size[1]}"
    image_path, mask_path = cache / f"{stem}_img.npy", cache / f"{stem}_mask.npy"
    if not (image_path.is_file() and mask_path.is_file()):
        rows = read_manifest(split)
        images = np.empty((len(rows), size[0], size[1], 3), dtype=np.uint8)
        masks = np.empty((len(rows), size[0], size[1]), dtype=np.uint8)
        with ThreadPoolExecutor(max_workers=8) as pool:
            for i, (image, mask) in enumerate(pool.map(lambda r: _load_pair(r, size), rows)):
                images[i], masks[i] = image, mask
        np.save(image_path, images)
        np.save(mask_path, masks)
    return torch.from_numpy(np.load(image_path)), torch.from_numpy(np.load(mask_path))


def to_batch(images, masks, index, device):
    x = images[index].to(device).permute(0, 3, 1, 2).float().div_(255.0)
    y = masks[index].to(device).unsqueeze(1).float()
    return x.contiguous(), y


# ---------------------------------------------------------------- 기록
def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def git_state():
    def run(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()

    return {"commit": run("rev-parse", "HEAD"),
            "dirty_code": run("status", "--porcelain", "--", "src", "scripts", "configs")}


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- 학습
def run_epoch(model, data, loss_name, device, batch_size, optimizer=None, generator=None, limit=None):
    images, masks = data
    training = optimizer is not None
    model.train(training)
    order = torch.randperm(len(images), generator=generator) if training else torch.arange(len(images))
    if limit:
        order = order[:limit]
    totals = {"loss": 0.0, **{t: 0.0 for t in LOSSES[loss_name]}, "dice_at_0.5": 0.0}
    sums = {k: torch.zeros((), device=device, dtype=torch.float64) for k in totals}
    count = 0
    with torch.enable_grad() if training else torch.inference_mode():
        for start in range(0, len(order), batch_size):
            index = order[start:start + batch_size]
            x, y = to_batch(images, masks, index, device)
            logits = model(x)
            loss, terms = compute_loss(loss_name, logits, y)
            if training:
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
            n = len(index)
            count += n
            sums["loss"] += loss.detach() * n
            for name, value in terms.items():
                sums[name] += value.detach() * n
            with torch.no_grad():
                pred = logits >= 0
                target = y >= 0.5
                inter = (pred & target).sum((1, 2, 3)).float()
                denom = pred.sum((1, 2, 3)).float() + target.sum((1, 2, 3)).float()
                sums["dice_at_0.5"] += torch.where(denom == 0, 1.0, 2 * inter / denom).sum()
    return {k: (v / count).item() for k, v in sums.items()}


def train_run(config, run_dir, command=None):
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    seed = int(config["seed"])
    set_seed(seed)
    device = torch.device("cuda")
    size = tuple(config["image_size"])
    batch_size = int(config["batch_size"])
    train_data = cached_arrays("train", size)
    val_data = cached_arrays("sel", size)
    model = build_model(config["model"]).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=float(config["learning_rate"]),
                                  weight_decay=float(config["weight_decay"]))
    generator = torch.Generator().manual_seed(seed)
    (run_dir / "config.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    meta = {
        "command": command or " ".join(sys.argv), "seed": seed, "git": git_state(),
        "data_sha256": {s: sha256(DATA / "splits" / f"{s}.csv") for s in ("train", "sel")},
        "archive_sha256": "22f5aeb5cd174da84ad96592a177a3fbb78db64d1b356f32befa795871eb1441",
        "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__,
        "parameters": sum(p.numel() for p in model.parameters()),
    }
    write_json(run_dir / "run.json", meta)
    best, best_epoch, stale, rows = float("inf"), 0, 0, []
    started = time.perf_counter()
    torch.cuda.reset_peak_memory_stats()
    for epoch in range(1, int(config["epochs"]) + 1):
        t0 = time.perf_counter()
        train = run_epoch(model, train_data, config["loss"], device, batch_size, optimizer, generator,
                          config.get("limit"))
        val = run_epoch(model, val_data, config["loss"], device, batch_size, limit=config.get("limit"))
        row = {"epoch": epoch, **{f"train_{k}": v for k, v in train.items()},
               **{f"val_{k}": v for k, v in val.items()}, "seconds": time.perf_counter() - t0}
        rows.append(row)
        with (run_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(rows)
        print(f"epoch={epoch} train={train['loss']:.5f} val={val['loss']:.5f} "
              f"val_dice0.5={val['dice_at_0.5']:.4f} sec={row['seconds']:.0f}", flush=True)
        if not np.isfinite(val["loss"]):
            raise RuntimeError("non-finite validation loss")
        if val["loss"] < best:
            best, best_epoch, stale = val["loss"], epoch, 0
            torch.save({"model_state_dict": model.state_dict(), "epoch": epoch, "best_val_loss": best,
                        "config": config}, run_dir / "best.pt")
        else:
            stale += 1
            if stale >= int(config["early_stopping_patience"]):
                print(f"early stopping after {epoch} epochs", flush=True)
                break
    summary = {**meta, "best_epoch": best_epoch, "best_val_loss": best, "epochs_run": len(rows),
               "train_seconds": time.perf_counter() - started,
               "peak_vram_mb": torch.cuda.max_memory_allocated() / 2**20,
               "checkpoint_sha256": sha256(run_dir / "best.pt")}
    write_json(run_dir / "done.json", summary)
    return summary
