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
