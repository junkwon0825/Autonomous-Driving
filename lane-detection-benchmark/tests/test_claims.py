"""문서 수치 대조(scripts/verify_claims.py)를 pytest 에 연결한다. 결과 파일과 문서만 읽는다."""
import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify_claims", ROOT / "scripts" / "verify_claims.py")
vc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vc)


def claims():
    return json.loads(vc.CLAIMS.read_text(encoding="utf-8"))


def test_all_claims_match_results_and_documents():
    data = claims()
    results, covered = vc.check(data)
    failures = [(c["id"], p) for c, p in results if p]
    assert not failures, failures
    assert not vc.uncovered(data, covered)


def test_evidence_table_is_up_to_date():
    assert vc.EVIDENCE.read_text(encoding="utf-8") == vc.evidence(claims())


def test_wrong_value_is_detected():
    data = claims()
    claim = copy.deepcopy(next(c for c in data["claims"] if c["id"] == "culane.gap"))
    claim["value"] = "0.0063"  # 반올림한 값끼리 뺀 옛 표기
    results, _ = vc.check({"claims": [claim]})
    assert results[0][1]


def test_prose_locations_check_label_with_value():
    for claim in claims()["claims"]:
        for location in claim["docs"]:
            assert "col" in location or "{v}" in location.get("pattern", ""), claim["id"]


def test_swapped_values_in_one_line_are_detected(tmp_path, monkeypatch):
    """같은 줄 안에서 두 모델의 값이나 정수가 바뀌면 FAIL 이어야 한다."""
    data = claims()
    for doc in vc.COVERED_DOCS:
        target = tmp_path / doc
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((ROOT / doc).read_text(encoding="utf-8"), encoding="utf-8")
    deck = tmp_path / "docs" / "DECK_SUMMARY.md"
    text = deck.read_text(encoding="utf-8")
    for old, new in (("B0 7.37 ms, E1 6.08 ms", "B0 6.08 ms, E1 7.37 ms"), ("가림 20", "가림 21"), ("101/129", "129/101")):
        assert old in text
        text = text.replace(old, new)
    deck.write_text(text, encoding="utf-8")
    monkeypatch.setattr(vc, "ROOT", tmp_path)
    failed = set()
    for claim in data["claims"]:
        for location in claim["docs"]:
            if location["doc"] == "docs/DECK_SUMMARY.md" and vc.locate(location, claim["value"])[1]:
                failed.add(claim["id"])
    assert {"deploy.B0.ort_CUDAExecutionProvider.host.mean_ms", "deploy.E1.ort_CUDAExecutionProvider.host.mean_ms",
            "fail.B0.가림", "carla.near", "carla.val"} <= failed
