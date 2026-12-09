"""CULane 차선 F1 의 **비공식 Python 재구현** (공식 C++ 도구가 아니다).

규칙: 차선을 1640x590 캔버스에 30 px 굵기로 그려 GT-예측 간 IoU 를 구하고, 1:1 최대 매칭 후
IoU > 0.5 이면 TP. F1 = 2PR/(P+R) (TP/FP/FN 은 전체 이미지 합).
공식 도구와의 알려진 차이: 공식 도구는 점들을 스플라인으로 보간해 그리지만 여기서는 선분으로 잇는다.
따라서 이 값은 논문 수치와 직접 비교하지 않는다.
"""

from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

SIZE = (590, 1640)  # H, W
CATEGORIES = {
    "normal": "test0_normal.txt", "crowded": "test1_crowd.txt", "dazzle_light": "test2_hlight.txt",
    "shadow": "test3_shadow.txt", "no_line": "test4_noline.txt", "arrow": "test5_arrow.txt",
    "curve": "test6_curve.txt", "crossroad": "test7_cross.txt", "night": "test8_night.txt",
}


def read_lines_file(path):
    """`*.lines.txt`: 한 줄 = 한 차선, 'x1 y1 x2 y2 ...'. 점이 2개 미만인 줄은 버린다."""
    lanes = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        values = [float(v) for v in line.split()]
        points = list(zip(values[0::2], values[1::2]))
        if len(points) >= 2:
            lanes.append(points)
    return lanes


def draw_lane(points, width=30, size=SIZE):
    canvas = np.zeros(size, dtype=np.uint8)
    pts = np.round(np.asarray(points, dtype=np.float64)).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(canvas, [pts], False, 1, thickness=width)
    return canvas.astype(bool)


def iou_matrix(gt, pred, width=30):
    gt_masks = [draw_lane(lane, width) for lane in gt]
    pred_masks = [draw_lane(lane, width) for lane in pred]
    matrix = np.zeros((len(gt), len(pred)))
    for i, a in enumerate(gt_masks):
        for j, b in enumerate(pred_masks):
            union = np.logical_or(a, b).sum()
            matrix[i, j] = np.logical_and(a, b).sum() / union if union else 0.0
    return matrix


def count_image(gt, pred, iou_threshold=0.5, width=30):
    """(TP, FP, FN)."""
    if not gt or not pred:
        return 0, len(pred), len(gt)
    matrix = iou_matrix(gt, pred, width)
    rows, cols = linear_sum_assignment(matrix, maximize=True)
    tp = int((matrix[rows, cols] > iou_threshold).sum())
    return tp, len(pred) - tp, len(gt) - tp


def f1_from_counts(tp, fp, fn):
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}


def lines_path(root, image_entry):
    return Path(root) / (image_entry.lstrip("/").rsplit(".", 1)[0] + ".lines.txt")


def evaluate_list(image_list, gt_root, pred_root):
    total = np.zeros(3, dtype=np.int64)
    entries = [l.split()[0] for l in Path(image_list).read_text(encoding="utf-8").splitlines() if l.strip()]
    for entry in entries:
        gt = read_lines_file(lines_path(gt_root, entry))
        pred_file = lines_path(pred_root, entry)
        pred = read_lines_file(pred_file) if pred_file.is_file() else None
        if pred is None:
            raise FileNotFoundError(f"missing prediction: {pred_file}")
        total += count_image(gt, pred)
    return {"images": len(entries), **f1_from_counts(*(int(v) for v in total))}
