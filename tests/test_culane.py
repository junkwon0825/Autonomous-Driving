from lane_segmentation.culane import count_image, evaluate_list, f1_from_counts, read_lines_file

LEFT = [(400.0, 590.0), (700.0, 300.0)]
RIGHT = [(1200.0, 590.0), (900.0, 300.0)]


def shift(lane, dx):
    return [(x + dx, y) for x, y in lane]


def test_exact_and_near_predictions_match():
    assert count_image([LEFT, RIGHT], [RIGHT, LEFT]) == (2, 0, 0)
    assert count_image([LEFT], [shift(LEFT, 5)]) == (1, 0, 0)


def test_far_prediction_is_false_positive_and_false_negative():
    assert count_image([LEFT], [shift(LEFT, 60)]) == (0, 1, 1)


def test_one_to_one_matching_counts_duplicates_as_false_positives():
    assert count_image([LEFT], [LEFT, shift(LEFT, 2)]) == (1, 1, 0)


def test_empty_cases():
    assert count_image([], [LEFT]) == (0, 1, 0)
    assert count_image([LEFT], []) == (0, 0, 1)
    assert f1_from_counts(0, 0, 0)["f1"] == 0.0
    assert f1_from_counts(2, 0, 0)["f1"] == 1.0


def test_evaluate_list_reads_lines_files(tmp_path):
    for root in ("gt", "pred"):
        (tmp_path / root / "d" / "v").mkdir(parents=True)
        (tmp_path / root / "d" / "v" / "00000.lines.txt").write_text(
            "400 590 700 300\n1200 590 900 300\n10 10\n", encoding="utf-8")
    (tmp_path / "list.txt").write_text("/d/v/00000.jpg\n", encoding="utf-8")
    assert len(read_lines_file(tmp_path / "gt" / "d" / "v" / "00000.lines.txt")) == 2
    result = evaluate_list(tmp_path / "list.txt", tmp_path / "gt", tmp_path / "pred")
    assert result["images"] == 1 and result["f1"] == 1.0
