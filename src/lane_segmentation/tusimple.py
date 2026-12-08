"""TuSimple 형식 변환 유틸리티.

- 파일명 매핑: Kaggle `0313-1_6040.jpg` <-> TuSimple `clips/0313-1/6040/20.jpg`
- 라벨 래스터화: TuSimple 폴리라인 -> 이진 마스크 (데이터 동일성 확인, 로컬 테스트 Dice용)
- 후처리 v1: 이진/확률 마스크 -> 차선 인스턴스 -> h_samples 위치의 x 좌표 (TuSimple 예측 JSON 형식)

평가는 공식 tusimple-benchmark `lane.py`로 한다. 이 모듈은 지표를 다시 구현하지 않는다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
from PIL import Image, ImageDraw

INVALID_X = -2
IMAGE_W, IMAGE_H = 1280, 720


# ---------------------------------------------------------------- 1. data: 파일명 · 라벨 입출력
def raw_file_to_kaggle_name(raw_file: str) -> str:
    """`clips/0313-1/6040/20.jpg` -> `0313-1_6040.jpg`, `clips/0530/1492626760788443246_0/20.jpg` -> `0530_1492626760788443246_0.jpg`."""
    parts = Path(raw_file).parts
    if len(parts) < 4 or parts[0] != "clips":
        raise ValueError(f"unexpected TuSimple raw_file: {raw_file}")
    return f"{parts[1]}_{parts[2]}.jpg"


def kaggle_name_to_raw_file(name: str) -> str:
    stem = Path(name).stem
    folder, clip = stem.split("_", 1)
    return f"clips/{folder}/{clip}/20.jpg"


def read_json_lines(path: str | Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_json_lines(records: Iterable[dict], path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")


def rasterize_lanes(lanes: Sequence[Sequence[float]], h_samples: Sequence[int], thickness: int,
                    size: tuple[int, int] = (IMAGE_W, IMAGE_H)) -> np.ndarray:
    """TuSimple 라벨을 굵기 `thickness` px 폴리라인 마스크(bool, H×W)로 그린다. 연속된 유효 점끼리만 잇는다."""
    canvas = Image.new("L", size, 0)
    draw = ImageDraw.Draw(canvas)
    for lane in lanes:
        segment: list[tuple[float, float]] = []
        for x, y in zip(lane, h_samples):
            if x < 0:
                if len(segment) > 1:
                    draw.line(segment, fill=255, width=thickness, joint="curve")
                segment = []
                continue
            segment.append((float(x), float(y)))
        if len(segment) > 1:
            draw.line(segment, fill=255, width=thickness, joint="curve")
    return np.asarray(canvas) > 127


# ---------------------------------------------------------------- 2. postprocess v1: 마스크 -> 차선 인스턴스
@dataclass(frozen=True)
class PostprocessConfig:
    threshold: float = 0.5        # 확률 -> 이진 (별도 split에서 선택)
    band: int = 2                 # h_sample 위아래 ±band 행을 합쳐 끊긴 점선 보완
    min_run: int = 4              # 이 폭(px)보다 짧은 run은 잡음으로 버림
    gate: float = 40.0            # 이전 점 대비 허용 x 이동(px, 10px 행 간격 기준)
    max_gap_rows: int = 6         # 연속 h_sample을 이만큼 놓치면 트랙 종료
    min_points: int = 5           # 최소 점 수 미만 트랙 제거
    max_lanes: int = 5            # TuSimple은 이미지당 차선 ≤ 5
    poly_degree: int = 2          # x = f(y) 다항식 차수 (점이 적으면 자동으로 낮춤)


def row_centers(binary: np.ndarray, y: int, band: int, min_run: int) -> list[float]:
    """행 y(±band)의 차선 run 중심 x 목록."""
    y0, y1 = max(0, y - band), min(binary.shape[0], y + band + 1)
    row = binary[y0:y1].any(axis=0).astype(np.int8)
    d = np.diff(np.concatenate(([0], row, [0])))
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return [(s + e - 1) / 2.0 for s, e in zip(starts, ends) if e - s >= min_run]


def track_lanes(binary: np.ndarray, h_samples: Sequence[int], cfg: PostprocessConfig) -> list[dict[int, float]]:
    """아래(가까운 곳)에서 위로 행별 중심점을 가장 가까운 트랙에 붙인다. 반환: 트랙별 {y: x}."""
    tracks: list[dict] = []  # {"pts": {y:x}, "last": y, "miss": int}
    for y in sorted(h_samples, reverse=True):
        centers = row_centers(binary, y, cfg.band, cfg.min_run)
        alive = [t for t in tracks if t["miss"] <= cfg.max_gap_rows]
        pairs = []
        for ti, t in enumerate(alive):
            pred_x = _predict_x(t["pts"], y)
            for ci, cx in enumerate(centers):
                gate = cfg.gate * (1 + t["miss"])
                if abs(cx - pred_x) <= gate:
                    pairs.append((abs(cx - pred_x), ti, ci))
        used_t, used_c = set(), set()
        for _, ti, ci in sorted(pairs):
            if ti in used_t or ci in used_c:
                continue
            alive[ti]["pts"][y] = centers[ci]
            alive[ti]["miss"] = 0
            used_t.add(ti); used_c.add(ci)
        for ti, t in enumerate(alive):
            if ti not in used_t:
                t["miss"] += 1
        for ci, cx in enumerate(centers):
            if ci not in used_c:
                tracks.append({"pts": {y: cx}, "miss": 0})
    return [t["pts"] for t in tracks if len(t["pts"]) >= cfg.min_points]


def _predict_x(pts: dict[int, float], y: int) -> float:
    ys = sorted(pts)[:3]  # 가장 최근(위쪽) 점 최대 3개
    if len(ys) < 2:
        return pts[ys[0]]
    a, b = np.polyfit(ys, [pts[v] for v in ys], 1)
    return a * y + b


def fit_lane(pts: dict[int, float], h_samples: Sequence[int], degree: int, width: int = IMAGE_W) -> list[float]:
    ys = np.array(sorted(pts), dtype=float)
    xs = np.array([pts[int(v)] for v in ys])
    deg = int(min(degree, max(1, len(ys) // 4)))
    coef = np.polyfit(ys, xs, deg)
    out = []
    for h in h_samples:
        if ys.min() <= h <= ys.max():
            x = float(np.polyval(coef, h))
            out.append(round(x, 1) if 0 <= x < width else INVALID_X)
        else:
            out.append(INVALID_X)
    return out


def mask_to_lanes(mask: np.ndarray, h_samples: Sequence[int], cfg: PostprocessConfig = PostprocessConfig()) -> list[list[float]]:
    """확률(float) 또는 이진 마스크(H×W, 원본 해상도) -> TuSimple `lanes` 리스트."""
    binary = mask > cfg.threshold if mask.dtype != bool else mask
    if binary.shape != (IMAGE_H, IMAGE_W):
        raise ValueError(f"mask must be resized to {IMAGE_H}x{IMAGE_W}, got {binary.shape}")
    tracks = sorted(track_lanes(binary, h_samples, cfg), key=len, reverse=True)[: cfg.max_lanes]
    lanes = [fit_lane(t, h_samples, cfg.poly_degree) for t in tracks]
    lanes = [l for l in lanes if sum(x != INVALID_X for x in l) >= cfg.min_points]
    return sorted(lanes, key=_bottom_x)


def _bottom_x(lane: Sequence[float]) -> float:
    valid = [x for x in lane if x != INVALID_X]
    return valid[-1] if valid else 1e9


def prediction_record(raw_file: str, lanes: list[list[float]], run_time_ms: float) -> dict:
    return {"raw_file": raw_file, "lanes": lanes, "run_time": float(run_time_ms)}


def dice(a: np.ndarray, b: np.ndarray) -> float:
    inter = np.logical_and(a, b).sum()
    s = a.sum() + b.sum()
    return 1.0 if s == 0 else float(2 * inter / s)
