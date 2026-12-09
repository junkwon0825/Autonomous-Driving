import numpy as np
import torch

from lane_segmentation import carla


def test_frame_number():
    assert carla.frame_number("Town04_x_frame_102_validation_set.png") == 102


def test_dice_scores_pooled_over_pixels():
    target = torch.tensor([[0, 0, 1, 2]])
    prediction = torch.tensor([[0, 1, 1, 0]])
    scores = carla.dice_scores(*carla.class_counts(prediction, target))
    assert np.isclose(scores["dice_background"], 0.5)
    assert np.isclose(scores["dice_left"], 2 / 3)
    assert scores["dice_right"] == 0.0
    assert np.isclose(scores["dice_multi"], (0.5 + 2 / 3) / 3)


def test_perfect_logits_give_small_loss():
    target = torch.randint(0, 3, (2, 16, 16))
    logits = torch.nn.functional.one_hot(target, 3).permute(0, 3, 1, 2).float() * 30
    loss, _, _ = carla.loss_terms(logits, target)
    assert loss.item() < 1e-3


def test_model_has_three_channels():
    assert carla.build_model()(torch.zeros(1, 3, 32, 64)).shape == (1, 3, 32, 64)
