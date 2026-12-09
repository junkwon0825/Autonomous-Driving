"""CULane 좌표 변환: CULane 합성 차선 -> TuSimple 공간 확률맵 -> 후처리 v1 -> CULane 좌표, 오차가 작아야 한다."""
import cv2
import numpy as np

from lane_segmentation import culane_predict as cp
from lane_segmentation.culane import count_image, read_lines_file
from lane_segmentation.tusimple import PostprocessConfig, mask_to_lanes


def synthetic_lanes():
    ys = np.linspace(40, 585, 30)
    left = [(500 + 0.5 * (y - 590) * -1, y) for y in ys]                  # 아래(590)에서 x=500, 위로 갈수록 오른쪽
    right = [(1100 - 0.5 * (y - 590) * -1, y) for y in ys]
    return [left, right]


def render(lanes_c):
    """CULane 차선을 TuSimple 720x1280 공간 이진 마스크로 그린다 (학습 마스크와 비슷한 굵기 ~18 px)."""
    mask = np.zeros((cp.TS_H, cp.TS_W), np.uint8)
    for lane in lanes_c:
        pts = np.round(cp.culane_to_tusimple_points(lane)).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(mask, [pts], False, 1, thickness=18)
    return mask.astype(bool)


def test_geometry_constants():
    assert cp.PADDED_H == 923 and cp.PAD_TOP == 333
    assert abs(cp.CU_W / cp.TS_W - 1.28125) < 1e-12
    assert cp.H_SAMPLES[0] == 260 and cp.H_SAMPLES[-1] == 710
    img = np.ones((cp.CU_H, cp.CU_W, 3), np.uint8)
    padded = cp.pad_top_black(img)
    assert padded.shape == (923, 1640, 3) and padded[:333].sum() == 0 and padded[333:].min() == 1


def test_roundtrip_error_small():
    lanes_c = synthetic_lanes()
    lanes_t = mask_to_lanes(render(lanes_c), cp.H_SAMPLES, PostprocessConfig(gate=40.0, min_points=8, band=1))
    assert len(lanes_t) == 2
    pred = [cp.lane_to_culane_points(l) for l in lanes_t]
    assert all(len(p) >= 10 for p in pred)
    # 각 예측 점에서 가장 가까운 GT 점(같은 y 에서 보간한 x)과의 x 오차
    errors = []
    for p in pred:
        gt = min(lanes_c, key=lambda g: abs(np.interp(p[-1][1], [q[1] for q in g], [q[0] for q in g]) - p[-1][0]))
        gy, gx = [q[1] for q in gt], [q[0] for q in gt]
        errors += [abs(np.interp(y, gy, gx) - x) for x, y in p]
    assert max(errors) < 8.0, max(errors)   # CULane px (1640 폭 기준). 선 굵기 30 px 에 비해 충분히 작다
    assert all(0 <= y < cp.CU_H for p in pred for _, y in p)


def test_text_roundtrip_scores_perfect_f1(tmp_path):
    lanes_c = synthetic_lanes()
    lanes_t = mask_to_lanes(render(lanes_c), cp.H_SAMPLES, PostprocessConfig(gate=40.0, min_points=8, band=1))
    path = tmp_path / "x.lines.txt"
    path.write_text(cp.lanes_to_culane_text(lanes_t), encoding="utf-8")
    pred = read_lines_file(path)
    tp, fp, fn = count_image(lanes_c, pred)
    assert (tp, fp, fn) == (2, 0, 0)


def test_empty_and_invalid():
    assert cp.lanes_to_culane_text([]) == ""
    assert cp.lanes_to_culane_text([[-2] * len(cp.H_SAMPLES)]) == ""
    # y_c >= 590 은 버린다 (y_t=730 -> 602): h_samples 밖 값으로 변환식 확인
    assert cp.lane_to_culane_points([100.0], [730]) == []
    assert len(cp.lane_to_culane_points([100.0], [720])) == 1
