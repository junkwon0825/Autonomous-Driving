"""CULane 예측 좌표 시각·수치 확인 (2026-12-10).

GT `.lines.txt`와 예측 `.lines.txt`를 원본 이미지에 겹쳐 그리고(선택), 예측 차선마다
같은 y에서 가장 가까운 GT 차선까지의 가로 거리(px)를 잰다. 좌표 변환이 어긋났다면
예측 차선이 정답과 체계적으로 떨어져 보이고 거리가 커진다.

오버레이 이미지는 CULane 라이선스(재배포 금지) 때문에 experiments/(git 제외)에만 쓴다.
커밋하는 것은 수치(JSON)뿐이다.

예: python scripts/diag_culane/visual_overlay.py --run B0_s42_P --names driver_100_30frame/05251517_0433.MP4/01650 ...
"""
import argparse, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def read_lines(p):
    if not p.exists():
        return []
    out = []
    for line in p.read_text().splitlines():
        v = [float(x) for x in line.split()]
        if len(v) >= 4:
            out.append(np.array(v).reshape(-1, 2))
    return out


def x_at(lane, y):
    ys, xs = lane[:, 1], lane[:, 0]
    o = np.argsort(ys)
    ys, xs = ys[o], xs[o]
    if y < ys[0] or y > ys[-1]:
        return None
    return float(np.interp(y, ys, xs))


def nearest_gap(pred, gts):
    """예측 차선의 각 점에서 같은 y의 GT 차선들 중 가장 가까운 가로 거리 → 중앙값."""
    gaps = []
    for x, y in pred:
        c = [abs(x - g) for g in (x_at(l, y) for l in gts) if g is not None]
        if c:
            gaps.append(min(c))
    return (float(np.median(gaps)), len(gaps)) if gaps else (None, 0)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--run", default="B0_s42_P")
    a.add_argument("--names", nargs="+", required=True, help="확장자 없는 상대 경로")
    a.add_argument("--data", default=str(ROOT / "data" / "culane"))
    a.add_argument("--pred-root", default=str(ROOT / "experiments" / "culane_pred"))
    a.add_argument("--overlay-dir", default=str(ROOT / "experiments" / "culane_overlay"))
    a.add_argument("--no-overlay", action="store_true")
    a.add_argument("--out", default=str(ROOT / "results" / "verification" / "culane_visual_check.json"))
    args = a.parse_args()
    data, pred_root = Path(args.data), Path(args.pred_root) / args.run
    rows = []
    for n in args.names:
        gts = read_lines(data / f"{n}.lines.txt")
        prs = read_lines(pred_root / f"{n}.lines.txt")
        lanes = []
        for p in prs:
            med, k = nearest_gap(p, gts)
            lanes.append({"y_range": [round(float(p[:, 1].min()), 1), round(float(p[:, 1].max()), 1)],
                          "points": int(len(p)), "points_with_gt_at_same_y": k,
                          "median_gap_to_nearest_gt_px": None if med is None else round(med, 1)})
        rows.append({"name": n, "gt_lanes": len(gts), "pred_lanes": len(prs), "pred": lanes})
        if not args.no_overlay:
            from PIL import Image, ImageDraw
            im = Image.open(data / f"{n}.jpg").convert("RGB")
            d = ImageDraw.Draw(im)
            for l in gts:
                d.line([tuple(p) for p in l], fill=(0, 255, 0), width=8)
            for l in prs:
                d.line([tuple(p) for p in l], fill=(255, 0, 0), width=4)
            o = Path(args.overlay_dir) / args.run / f"{n.replace('/', '__')}.jpg"
            o.parent.mkdir(parents=True, exist_ok=True)
            im.save(o, quality=85)
    gaps = [l["median_gap_to_nearest_gt_px"] for r in rows for l in r["pred"] if l["median_gap_to_nearest_gt_px"] is not None]
    res = {"run": args.run, "images": rows,
           "summary": {"images": len(rows), "gt_lanes": sum(r["gt_lanes"] for r in rows),
                       "pred_lanes": sum(r["pred_lanes"] for r in rows),
                       "pred_lanes_median_gap_px": gaps},
           "note": "CULane 원본 해상도(1640x590) 기준 px. 오버레이 이미지는 커밋하지 않는다."}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
