import numpy as np
import pytest

from lane_segmentation.tusimple import (
    INVALID_X, PostprocessConfig, dice, kaggle_name_to_raw_file, mask_to_lanes,
    raw_file_to_kaggle_name, rasterize_lanes,
)

H_SAMPLES = list(range(240, 720, 10))


def _synthetic_lanes():
    # 소실점 쪽으로 모이는 차선 4개, 마지막은 휘어 있고 위쪽 일부가 보이지 않음(-2)
    lanes = []
    for i, (x_bottom, x_top) in enumerate([(150, 560), (500, 620), (850, 680), (1200, 740)]):
        lane = []
        for y in H_SAMPLES:
            x = float(np.interp(y, [240, 710], [x_top, x_bottom]))
            if i == 3:
                x += 0.0006 * (y - 240) * (710 - y)
            lane.append(INVALID_X if (i == 3 and y < 300) else round(x, 1))
        lanes.append(lane)
    return lanes


@pytest.mark.parametrize("raw,name", [
    ("clips/0313-1/6040/20.jpg", "0313-1_6040.jpg"),
    ("clips/0531/1492626270684175793/20.jpg", "0531_1492626270684175793.jpg"),
    ("clips/0530/1492626760788443246_0/20.jpg", "0530_1492626760788443246_0.jpg"),
])
def test_filename_mapping_roundtrip(raw, name):
    assert raw_file_to_kaggle_name(raw) == name
    assert kaggle_name_to_raw_file(name) == raw


def test_rasterize_thickness_and_dice():
    lanes = _synthetic_lanes()
    m = rasterize_lanes(lanes, H_SAMPLES, thickness=24)
    assert m.shape == (720, 1280)
    d = np.diff(np.concatenate(([0], m[600].astype(int), [0])))
    widths = np.flatnonzero(d == -1) - np.flatnonzero(d == 1)
    assert len(widths) == 4 and all(20 <= w <= 35 for w in widths)  # 기울어진 선은 수평 폭이 굵기보다 넓다
    assert dice(m, m) == 1.0
    assert dice(m, rasterize_lanes(lanes, H_SAMPLES, thickness=12)) < 1.0


def test_mask_to_lanes_recovers_synthetic_lanes():
    gt = _synthetic_lanes()
    mask = rasterize_lanes(gt, H_SAMPLES, thickness=24)
    pred = mask_to_lanes(mask, H_SAMPLES, PostprocessConfig())
    assert len(pred) == len(gt)
    for g in gt:
        # 가장 가까운 예측 차선에서 유효 GT 점의 대부분이 20px 안에 들어와야 함
        best = max(pred, key=lambda p: sum(1 for a, b in zip(g, p) if a >= 0 and b >= 0 and abs(a - b) < 20))
        hit = sum(1 for a, b in zip(g, best) if a >= 0 and b >= 0 and abs(a - b) < 20)
        assert hit / sum(1 for a in g if a >= 0) >= 0.85


def test_mask_to_lanes_empty_and_noise():
    empty = np.zeros((720, 1280), dtype=bool)
    assert mask_to_lanes(empty, H_SAMPLES) == []
    noise = empty.copy(); noise[500, 100:102] = True  # min_run 미만
    assert mask_to_lanes(noise, H_SAMPLES) == []


def test_mask_to_lanes_rejects_wrong_size():
    with pytest.raises(ValueError):
        mask_to_lanes(np.zeros((288, 512), dtype=bool), H_SAMPLES)
