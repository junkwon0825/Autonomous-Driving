"""CARLA 차선 데이터(thomasfermi, 3클래스: 0 배경, 1 왼쪽, 2 오른쪽) 학습·평가.

데이터 전체가 주행 한 번(Town04)이고 저자의 val 프레임이 train 프레임 사이에 섞여 있다.
그래서 val 점수는 처음 보는 도로에 대한 일반화가 아니다.
"""

import csv
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F

from lane_segmentation.model import UNet
from lane_segmentation.train import set_seed

NUM_CLASSES = 3
SIZE = (256, 512)  # H, W. 원본 512×1024 의 절반(종횡비 유지)


def frame_number(name):
    return int(re.search(r"_frame_(\d+)", name).group(1))


def list_frames(root, folder):
    """(이미지, 라벨, 프레임 번호) 목록을 프레임 번호 순으로 만든다."""
    root = Path(root)
    items = []
    for image in (root / folder).glob("*.png"):
        label = root / f"{folder}_label" / f"{image.stem}_label.png"
        items.append((image, label, frame_number(image.name)))
    return sorted(items, key=lambda item: item[2])


def split_frames(root, selection_fraction=0.1, gap=30):
    """저자 train 의 뒤쪽 연속 구간을 선택 split 으로 떼고, 경계의 gap 프레임은 버린다."""
    train = list_frames(root, "train")
    n = int(round(len(train) * selection_fraction))
    selection = train[-n:]
    first = selection[0][2]
    fit = [item for item in train[:-n] if item[2] < first - gap]
    return fit, selection, list_frames(root, "val")


def load_arrays(items, size=SIZE):
    height, width = size

    def load(item):
        with Image.open(item[0]) as source:
            image = source.convert("RGB").resize((width, height), Image.Resampling.BILINEAR)
        with Image.open(item[1]) as source:
            label = source.resize((width, height), Image.Resampling.NEAREST)
        return np.asarray(image, dtype=np.uint8), np.asarray(label, dtype=np.uint8)

    images = np.empty((len(items), height, width, 3), dtype=np.uint8)
    labels = np.empty((len(items), height, width), dtype=np.uint8)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, (image, label) in enumerate(pool.map(load, items)):
            images[i], labels[i] = image, label
    return torch.from_numpy(images), torch.from_numpy(labels)


def build_model():
    return UNet(out_channels=NUM_CLASSES)


def loss_terms(logits, target, smooth=1.0):
    """교차 엔트로피 + 차선 두 클래스의 soft Dice (Phase 2 의 BCE+Dice 를 3클래스로 옮긴 것)."""
    ce = F.cross_entropy(logits, target)
    p = logits.softmax(1)[:, 1:]
    t = F.one_hot(target, NUM_CLASSES).permute(0, 3, 1, 2)[:, 1:].float()
    dims = (2, 3)
    dice = 1 - ((2 * (p * t).sum(dims) + smooth) / (p.sum(dims) + t.sum(dims) + smooth)).mean()
    return ce + dice, ce, dice


def class_counts(prediction, target):
    """클래스별 (교집합, 예측+정답 화소 수)."""
    inter = np.array([((prediction == c) & (target == c)).sum().item() for c in range(NUM_CLASSES)])
    total = np.array([(prediction == c).sum().item() + (target == c).sum().item() for c in range(NUM_CLASSES)])
    return inter, total


def dice_scores(inter, total):
    """fastai DiceMulti 와 같은 정의: 데이터 전체를 합산한 클래스별 Dice 의 평균(배경 포함)."""
    per_class = np.where(total > 0, 2 * inter / np.maximum(total, 1), np.nan)
    return {"dice_background": float(per_class[0]), "dice_left": float(per_class[1]),
            "dice_right": float(per_class[2]), "dice_multi": float(np.nanmean(per_class)),
            "dice_lane_mean": float(np.nanmean(per_class[1:]))}


def run_epoch(model, data, device, batch_size, optimizer=None, generator=None):
    images, labels = data
    training = optimizer is not None
    model.train(training)
    order = torch.randperm(len(images), generator=generator) if training else torch.arange(len(images))
    totals = np.zeros(3)
    inter, total = np.zeros(NUM_CLASSES), np.zeros(NUM_CLASSES)
    with torch.enable_grad() if training else torch.inference_mode():
        for start in range(0, len(order), batch_size):
            index = order[start:start + batch_size]
            x = images[index].to(device).permute(0, 3, 1, 2).float().div_(255.0).contiguous()
            y = labels[index].to(device).long()
            logits = model(x)
            loss, ce, dice = loss_terms(logits, y)
            if training:
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
            totals += np.array([loss.item(), ce.item(), dice.item()]) * len(index)
            with torch.no_grad():
                i, t = class_counts(logits.argmax(1), y)
            inter += i
            total += t
    loss, ce, dice = totals / len(order)
    return {"loss": loss, "ce": ce, "dice_term": dice, **dice_scores(inter, total)}


def train(fit, selection, run_dir, seed=42, epochs=15, patience=4, batch_size=2, lr=1e-3, weight_decay=1e-4):
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    set_seed(seed)
    device = torch.device("cuda")
    train_data, sel_data = load_arrays(fit), load_arrays(selection)
    model = build_model().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    generator = torch.Generator().manual_seed(seed)
    best, stale, rows = float("inf"), 0, []
    for epoch in range(1, epochs + 1):
        started = time.perf_counter()
        tr = run_epoch(model, train_data, device, batch_size, optimizer, generator)
        va = run_epoch(model, sel_data, device, batch_size)
        row = {"epoch": epoch, **{f"train_{k}": v for k, v in tr.items()},
               **{f"sel_{k}": v for k, v in va.items()}, "seconds": time.perf_counter() - started}
        rows.append(row)
        with (run_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(rows)
        print(f"epoch={epoch} train={tr['loss']:.4f} sel={va['loss']:.4f} "
              f"sel_dice_multi={va['dice_multi']:.4f} sec={row['seconds']:.0f}", flush=True)
        if va["loss"] < best:
            best, stale = va["loss"], 0
            torch.save({"model_state_dict": model.state_dict(), "epoch": epoch}, run_dir / "best.pt")
        else:
            stale += 1
            if stale >= patience:
                break
    return rows


def evaluate(checkpoint, items, device="cuda"):
    """원본 해상도(512×1024)에서 argmax 로 채점한다. 이미지별 차선 Dice 도 돌려준다."""
    model = build_model()
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    model.load_state_dict(state["model_state_dict"])
    model.to(device).eval()
    inter, total = np.zeros(NUM_CLASSES), np.zeros(NUM_CLASSES)
    per_image = []
    with torch.inference_mode():
        for image_path, label_path, frame in items:
            with Image.open(image_path) as source:
                image = source.convert("RGB")
            width, height = image.size
            small = np.asarray(image.resize((SIZE[1], SIZE[0]), Image.Resampling.BILINEAR))
            x = torch.from_numpy(small.copy()).permute(2, 0, 1)[None].to(device).float().div_(255.0)
            logits = F.interpolate(model(x), (height, width), mode="bilinear", align_corners=False)
            target = torch.from_numpy(np.array(Image.open(label_path))).to(device).long()
            i, t = class_counts(logits.argmax(1)[0], target)
            inter += i
            total += t
            per_image.append({"image": image_path.name, "frame": frame,
                              "dice_lane_mean": dice_scores(i, t)["dice_lane_mean"]})
    return dice_scores(inter, total), per_image
