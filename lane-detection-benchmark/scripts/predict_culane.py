"""CULane test 예측: 체크포인트 -> `.lines.txt` + 이미지별 Dice CSV + 처리 시간 (docs/culane_preregistration.md §4).

python scripts/predict_culane.py --run B0_s42 --mode P
출력: experiments/culane_pred/<run>_<mode>/driver_xxx/<clip>.MP4/<frame>.lines.txt, per_image.csv, meta.json
모드 P(주): 위쪽 검은 띠 패딩 후 288x512. 모드 S(민감도): 패딩 없이 직접 축소.
체크포인트·tau_dice·후처리는 results/runs/<run>/selection.json 의 값을 그대로 쓴다. CULane 이미지로 고르는 값은 없다.
"""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F

from lane_segmentation import culane_predict as cp
from lane_segmentation.experiment import ROOT, load_model, sha256
from lane_segmentation.tusimple import PostprocessConfig, mask_to_lanes

DATA = ROOT / "data" / "culane"
IMAGE_SIZE = (288, 512)


class CulaneTest(torch.utils.data.Dataset):
    def __init__(self, entries, mode):
        self.entries, self.mode = entries, mode

    def __len__(self):
        return len(self.entries)

    def __getitem__(self, i):
        entry = self.entries[i]
        t0 = time.perf_counter()
        try:
            with Image.open(DATA / entry.lstrip("/")) as src:
                image = src.convert("RGB")
            if image.size != (cp.CU_W, cp.CU_H):
                raise ValueError(f"unexpected image size {image.size}")
            if self.mode == "P":  # 위쪽 검은 띠 333 px
                canvas = Image.new("RGB", (cp.CU_W, cp.PADDED_H), (0, 0, 0))
                canvas.paste(image, (0, cp.PAD_TOP))
                image = canvas
            h, w = IMAGE_SIZE
            small = np.asarray(image.resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
            x = torch.from_numpy(small).permute(2, 0, 1).contiguous()
            error = ""
        except Exception as exc:  # 처리 오류 이미지는 빈 예측 (사전 등록 §7)
            x, error = torch.zeros(3, *IMAGE_SIZE), f"{type(exc).__name__}: {exc}"
        gt_path = DATA / "laneseg_label_w16_test" / (entry.lstrip("/").rsplit(".", 1)[0] + ".png")
        try:
            gt = torch.from_numpy(np.asarray(Image.open(gt_path)) > 0)
            if gt.shape != (cp.CU_H, cp.CU_W):
                raise ValueError(f"gt shape {tuple(gt.shape)}")
        except Exception:
            gt = None
        return i, x, gt, error, (time.perf_counter() - t0) * 1000


def collate(batch):
    return batch


def postprocess(args):
    """720x1280 이진 마스크 -> CULane 텍스트. 반환: (텍스트, 차선 수, ms)."""
    mask, pp = args
    t0 = time.perf_counter()
    lanes = mask_to_lanes(mask, cp.H_SAMPLES, PostprocessConfig(**pp))
    text = cp.lanes_to_culane_text(lanes)
    return text, len(text.splitlines()), (time.perf_counter() - t0) * 1000


def lut(threshold, device):
    return torch.from_numpy(np.arange(256) / 255.0 >= threshold).to(device)


@torch.inference_mode()
def infer(model, x, mode, pp_lut, tau_lut):
    """x: (B,3,288,512) -> (lane_mask B×720×1280 bool, dice_mask B×590×1640 bool)."""
    logits = model(x)

    def to_u8(l):
        return torch.floor(torch.sigmoid(l).float() * 255).clamp(0, 255).long()

    if mode == "P":
        lane_u8 = to_u8(F.interpolate(logits, size=(cp.TS_H, cp.TS_W), mode="bilinear", align_corners=False))
        dice_u8 = to_u8(F.interpolate(logits, size=(cp.PADDED_H, cp.CU_W), mode="bilinear", align_corners=False))[:, :, cp.PAD_TOP:]
        lane_mask = pp_lut[lane_u8][:, 0]
    else:
        part = to_u8(F.interpolate(logits, size=(cp.S_ROWS, cp.TS_W), mode="bilinear", align_corners=False))
        lane_mask = torch.zeros(x.shape[0], cp.TS_H, cp.TS_W, dtype=torch.bool, device=x.device)
        lane_mask[:, cp.OFFSET:cp.OFFSET + cp.S_ROWS] = pp_lut[part][:, 0]
        dice_u8 = to_u8(F.interpolate(logits, size=(cp.CU_H, cp.CU_W), mode="bilinear", align_corners=False))
    return lane_mask, tau_lut[dice_u8][:, 0]


def file_hash(*paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).read_bytes())
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", required=True, help="예: B0_s42")
    p.add_argument("--mode", choices=("P", "S"), default="P")
    p.add_argument("--limit", type=int, default=0, help="디버그용: 앞 N장만 (결과 보고에는 쓰지 않는다)")
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--out-root", default=str(ROOT / "experiments" / "culane_pred"))
    args = p.parse_args()

    selection = json.loads((ROOT / "results" / "runs" / args.run / "selection.json").read_text(encoding="utf-8"))
    checkpoint = ROOT / selection["checkpoint"].replace("\\", "/")
    assert selection["checkpoint_sha256"] == sha256(checkpoint), "checkpoint changed after selection"
    pp, tau = selection["postprocess"], selection["tau_dice"]
    out = Path(args.out_root) / f"{args.run}_{args.mode}"
    out.mkdir(parents=True, exist_ok=True)
    code_hash = file_hash(__file__, ROOT / "src/lane_segmentation/culane_predict.py", ROOT / "src/lane_segmentation/tusimple.py")
    meta = {"run": args.run, "mode": args.mode, "checkpoint_sha256": selection["checkpoint_sha256"],
            "tau_dice": tau, "postprocess": pp, "code_sha256": code_hash, "image_size": IMAGE_SIZE}
    meta_path = out / "meta.json"
    if meta_path.is_file():  # 재개: 같은 코드·체크포인트인지 확인 (사전 등록 §7)
        old = json.loads(meta_path.read_text(encoding="utf-8"))
        if {k: old.get(k) for k in meta} != meta:
            sys.exit(f"meta mismatch with existing predictions in {out}; refusing to reuse")
    else:
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    entries = [l.split()[0] for l in (DATA / "list" / "test.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        entries = entries[:args.limit]
    csv_path = out / "per_image.csv"
    done = set()
    if csv_path.is_file():
        with csv_path.open(encoding="utf-8") as f:
            done = {row["image"] for row in csv.DictReader(f)}
    todo = [e for e in entries if e not in done]
    print(f"{args.run}_{args.mode}: {len(entries)} images, {len(done)} already done, {len(todo)} to run", flush=True)

    device = torch.device("cuda")
    model, _ = load_model(checkpoint, device)
    pp_lut, tau_lut = lut(pp["threshold"], device), lut(tau, device)
    loader = torch.utils.data.DataLoader(CulaneTest(todo, args.mode), batch_size=args.batch, num_workers=args.workers,
                                         collate_fn=collate, prefetch_factor=4, persistent_workers=False)
    new_file = not csv_path.is_file()
    f = csv_path.open("a", newline="", encoding="utf-8")
    writer = csv.writer(f)
    if new_file:
        writer.writerow(("image", "dice", "pred_px", "gt_px", "tp_px", "lanes", "error", "load_ms", "infer_ms", "post_ms", "run_ms"))
    start = time.time()
    count = 0
    with ProcessPoolExecutor(max_workers=3) as pool:
        for batch in loader:
            idx = [b[0] for b in batch]
            x = torch.stack([b[1] for b in batch]).to(device)
            torch.cuda.synchronize()
            t0 = time.perf_counter()
            lane_mask, dice_mask = infer(model, x, args.mode, pp_lut, tau_lut)
            gts = [b[2] for b in batch]
            gt_stack = torch.stack([g if g is not None else torch.zeros(cp.CU_H, cp.CU_W, dtype=torch.bool) for g in gts]).to(device)
            tp = (dice_mask & gt_stack).sum((1, 2)).cpu().numpy()
            pred_px = dice_mask.sum((1, 2)).cpu().numpy()
            gt_px = gt_stack.sum((1, 2)).cpu().numpy()
            masks = lane_mask.cpu().numpy()
            infer_ms = (time.perf_counter() - t0) * 1000 / len(batch)
            results = list(pool.map(postprocess, [(m, pp) for m in masks]))
            for k, b in enumerate(batch):
                entry = todo[idx[k]]
                text, n_lanes, post_ms = results[k]
                error = b[3]
                if error:
                    text, n_lanes = "", 0
                if b[2] is None:
                    error = (error + "; " if error else "") + "gt mask missing"
                path = out / (entry.lstrip("/").rsplit(".", 1)[0] + ".lines.txt")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
                denom = pred_px[k] + gt_px[k]
                dice = 1.0 if denom == 0 else 2.0 * tp[k] / denom
                writer.writerow((entry, f"{dice:.6f}" if b[2] is not None else "", int(pred_px[k]), int(gt_px[k]), int(tp[k]),
                                 n_lanes, error, f"{b[4]:.2f}", f"{infer_ms:.2f}", f"{post_ms:.2f}", f"{b[4] + infer_ms + post_ms:.2f}"))
            f.flush()
            count += len(batch)
            if count % (args.batch * 50) == 0:
                rate = count / (time.time() - start)
                print(f"{count}/{len(todo)}  {rate:.1f} img/s  eta {(len(todo) - count) / rate / 60:.0f} min", flush=True)
    f.close()
    print(f"finished {args.run}_{args.mode}: {count} images in {(time.time() - start) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
