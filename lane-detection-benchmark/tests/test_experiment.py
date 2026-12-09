import numpy as np
import torch

from lane_segmentation import evaluation as ev
from lane_segmentation.experiment import build_model, compute_loss, dice_loss, focal_loss


def test_histogram_dice_matches_direct_binarization():
    rng = np.random.default_rng(0)
    u8 = rng.integers(0, 256, (40, 60), dtype=np.uint8)
    gt = rng.random((40, 60)) > 0.7
    pos, neg = ev.histograms(u8, gt)
    for tau in (0.05, 0.35, 0.5, 0.95):
        pred = ev.binarize(u8, tau)
        np.testing.assert_array_equal(pred, u8 / 255.0 >= tau)
        direct = 2 * (pred & gt).sum() / (pred.sum() + gt.sum())
        assert ev.dice_from_counts(*ev.counts_at(pos, neg, tau)) == direct
    assert ev.dice_from_counts(0, 0, 0) == 1.0
    assert ev.dice_from_counts(0, 5, 0) == 0.0


def test_lane_f1_definition():
    assert ev.lane_f1(0.0, 0.0) == 1.0
    assert ev.lane_f1(1.0, 1.0) == 0.0
    assert abs(ev.lane_f1(0.2, 0.1) - 2 * 0.8 * 0.9 / 1.7) < 1e-12


def test_losses_match_preregistered_definitions():
    from torchvision.ops import sigmoid_focal_loss

    z = torch.randn(2, 1, 8, 8)
    g = (torch.rand(2, 1, 8, 8) > 0.8).float()
    assert torch.allclose(focal_loss(z, g), sigmoid_focal_loss(z, g, alpha=0.25, gamma=2.0, reduction="mean"))
    p = torch.sigmoid(z)
    per_image = [(2 * (p[i] * g[i]).sum() + 1) / (p[i].sum() + g[i].sum() + 1) for i in range(2)]
    assert torch.allclose(dice_loss(z, g), 1 - torch.stack(per_image).mean())
    total, terms = compute_loss("focal_dice", z, g)
    assert torch.allclose(total, terms["focal"] + terms["dice"])


def test_smp_wrapper_handles_non_multiple_of_32_input():
    model = build_model("resnet34", pretrained=False).eval()
    with torch.inference_mode():
        assert model(torch.rand(1, 3, 72, 96)).shape == (1, 1, 72, 96)


def test_grid_contains_default_and_has_108_combos():
    combos = ev.grid_combos()
    assert len(combos) == 108 and ev.DEFAULT in combos
