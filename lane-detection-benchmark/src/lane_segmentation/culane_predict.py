"""CULane zero-shot 예측의 좌표 변환 (docs/culane_preregistration.md §4).

P(주): 1640x590 위쪽에 검은 띠 333 px 를 붙여 1640x923(16:9)로 만든 뒤 288x512 로 줄인다.
       확률맵은 TuSimple 공간(720x1280)으로 키워 후처리 v1 을 그대로 적용한다. 원본 이미지는 이 공간의 260..720 행에 놓인다.
S(민감도): 패딩 없이 1640x590 -> 288x512. 확률맵은 460x1280 으로 키워 720x1280 캔버스의 260행부터 붙인다(위쪽은 0).
두 경우 모두 후처리 입력은 720x1280, h_samples = 260..710, 역변환 x_c = x_t*1.28125, y_c = (y_t-260)*1.28125.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np

CU_H, CU_W = 590, 1640
TS_H, TS_W = 720, 1280
PAD_TOP = 333                 # 1640*9/16 = 922.5 -> 923 ; 923 - 590
PADDED_H = CU_H + PAD_TOP     # 923
SCALE = CU_W / TS_W           # 1.28125
OFFSET = 260                  # 원본 이미지가 시작하는 TuSimple 행
S_ROWS = 460                  # S 모드: 590 / 1.28125 = 460.5 -> 460
H_SAMPLES = list(range(260, 720, 10))  # 260, 270, ..., 710
INVALID_X = -2


def lane_to_culane_points(lane: Sequence[float], h_samples: Sequence[int] = H_SAMPLES) -> list[tuple[float, float]]:
    """TuSimple 한 차선(x 목록, -2 = 없음) -> CULane 좌표 (x, y). 590 밖의 점은 버린다."""
    points = []
    for x_t, y_t in zip(lane, h_samples):
        if x_t == INVALID_X:
            continue
        x_c, y_c = x_t * SCALE, (y_t - OFFSET) * SCALE
        if 0 <= y_c < CU_H and 0 <= x_c < CU_W:
            points.append((x_c, y_c))
    return points


def lanes_to_culane_text(lanes: Sequence[Sequence[float]], h_samples: Sequence[int] = H_SAMPLES) -> str:
    """`.lines.txt` 내용: 한 줄 = 한 차선 'x1 y1 x2 y2 ...'. 점이 2개 미만인 차선은 쓰지 않는다."""
    out = []
    for lane in lanes:
        pts = lane_to_culane_points(lane, h_samples)
        if len(pts) >= 2:
            out.append(" ".join(f"{x:.2f} {y:.2f}" for x, y in pts))
    return "\n".join(out) + ("\n" if out else "")


def culane_to_tusimple_points(points: Sequence[Sequence[float]]) -> np.ndarray:
    """(테스트용) CULane 좌표 -> TuSimple 공간 좌표. 역변환의 정방향."""
    p = np.asarray(points, dtype=float)
    return np.stack([p[:, 0] / SCALE, p[:, 1] / SCALE + OFFSET], axis=1)


def pad_top_black(image: np.ndarray) -> np.ndarray:
    """H×W×3 (590×1640) -> 923×1640 (위쪽 검은 띠)."""
    if image.shape[:2] != (CU_H, CU_W):
        raise ValueError(f"expected {CU_H}x{CU_W}, got {image.shape[:2]}")
    out = np.zeros((PADDED_H, CU_W) + image.shape[2:], dtype=image.dtype)
    out[PAD_TOP:] = image
    return out
