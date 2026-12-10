"""문서의 핵심 수치를 결과 파일과 대조한다.

python scripts/verify_claims.py                  # PASS/FAIL 출력, FAIL 이 있으면 종료 코드 1
python scripts/verify_claims.py --write-evidence # docs/EVIDENCE.md 를 results/claims.json 에서 다시 만든다

항목마다 두 가지를 본다.
  1) 결과 파일에서 키 경로로 읽은 값을 서식에 맞춘 문자열 == claims.json 의 value
  2) 문서의 지정한 위치(절 + 줄)에서, 표는 칸에, 산문은 라벨과 함께(pattern, 예: "E1 {v} ms") value 가 있다
추가로 README.md·docs/DECK_SUMMARY.md 의 소수점·천 단위 수치 가운데 어느 항목에도 걸리지 않은 것이 있으면 FAIL.
한계: README·DECK_SUMMARY 만 본다. 쉼표 없는 정수는 항목으로 등록한 것만 검사한다.
RECORDED·EXTERNAL 은 파일 대조를 하지 않고 문서에 있는지만 보며 「파일 대조 불가」로 표시한다.
"""
import argparse
import csv
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = ROOT / "results" / "claims.json"
EVIDENCE = ROOT / "docs" / "EVIDENCE.md"
COVERED_DOCS = ("README.md", "docs/DECK_SUMMARY.md")
NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+)(?!\d|\.\d|,\d)")
_cache = {}


def load(name):
    if name not in _cache:
        path = ROOT / name
        if path.suffix == ".csv":
            with path.open(encoding="utf-8") as f:
                _cache[name] = list(csv.DictReader(f))
        else:
            _cache[name] = json.loads(path.read_text(encoding="utf-8"))
    return _cache[name]


def lookup(source):
    """{"file", "key"}: json 은 점 경로, csv 는 "열=값,열=값|열". {"op", "args"}: 계산값."""
    if "op" in source:
        values = [lookup(a) for a in source["args"]]
        if len(values) == 1 and isinstance(values[0], list):
            values = values[0]
        op = source["op"]
        if op == "sub":
            return values[0] - values[1]
        if op == "abs":
            return abs(values[0])
        return {"min": min, "max": max, "sum": sum, "len": len, "mean": statistics.mean,
                "stdev": statistics.stdev}[op](values)
    data = load(source["file"])
    key = source["key"]
    if source["file"].endswith(".csv"):
        condition, column = key.split("|")
        wanted = dict(item.split("=") for item in condition.split(","))
        rows = [r for r in data if all(r[k] == v for k, v in wanted.items())]
        if len(rows) != 1:
            raise KeyError(f"{key}: {len(rows)} rows")
        return float(rows[0][column])
    for part in key.split("."):
        data = data[int(part)] if isinstance(data, list) else data[part]
    return data


def render(value, fmt):
    if fmt == "verdict":  # 사전 등록 판정 코드 -> 문서 표기
        return {"unclear": "차이 불명", "effect": "효과 있음", "worse": "악화"}.get(value, str(value))
    if fmt == "s":
        return str(value)
    if fmt.endswith("%"):  # "pct.2f%": 비율 -> 백분율 숫자
        return format(value * 100, fmt[:-1])
    return format(value, fmt)


def normalize(text):
    return text.replace("−", "-").replace("**", "")


def section_lines(text, section):
    """section: 제목 줄의 일부. 그 제목부터 같은 수준 이상의 다음 제목 전까지. None 이면 문서 전체."""
    lines = text.splitlines()
    if not section:
        return list(enumerate(lines, 1))
    out, level, fence = [], None, False
    for number, line in enumerate(lines, 1):
        if line.startswith("```"):
            fence = not fence
        heading = None if fence else re.match(r"(#+) ", line)
        if heading:
            if level is not None and len(heading.group(1)) <= level:
                break
            if level is None and section in line:
                level = len(heading.group(1))
        if level is not None:
            out.append((number, line))
    return out


def contains(haystack, value):
    value = normalize(value)
    pattern = re.escape(value)
    if value[:1].isdigit():
        pattern = r"(?<![\d.,\-])" + pattern
    if value[-1:].isdigit():
        pattern += r"(?!\d|\.\d|,\d)"
    return re.search(pattern, normalize(haystack)) is not None


def locate(location, value):
    """(줄 번호, 오류 문구). anchor 는 절 안에서 정확히 한 줄이어야 한다."""
    text = (ROOT / location["doc"]).read_text(encoding="utf-8")
    matches = [(n, l) for n, l in section_lines(text, location.get("section"))
               if normalize(location["anchor"]) in normalize(l)]
    if len(matches) != 1:
        return None, f"{location['doc']}: anchor '{location['anchor']}' 가 {len(matches)}줄"
    number, line = matches[0]
    if "col" in location:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if location["col"] >= len(cells):
            return number, f"{location['doc']}:{number}: 칸 {location['col']} 없음"
        line = cells[location["col"]]
    expected = location.get("pattern", "{v}").replace("{v}", value)
    if not contains(line, expected):
        return number, f"{location['doc']}:{number}: '{expected}' 없음 (실제: {line.strip()[:80]})"
    return number, None


def check(claims):
    results, covered = [], {}
    for claim in claims["claims"]:
        problems = []
        if claim.get("source"):
            try:
                actual = render(lookup(claim["source"]), claim["fmt"])
                if normalize(actual) != normalize(claim["value"]):
                    problems.append(f"결과 파일 값 {actual} != claims 값 {claim['value']}")
            except (KeyError, IndexError, FileNotFoundError, ValueError) as exc:
                problems.append(f"결과 파일에서 읽지 못함: {type(exc).__name__} {exc}")
        for location in claim["docs"]:
            number, problem = locate(location, claim["value"])
            if problem:
                problems.append(problem)
            else:
                covered.setdefault((location["doc"], number), []).append(normalize(claim["value"]).lstrip("+-"))
        results.append((claim, problems))
    return results, covered


def uncovered(claims, covered):
    allowed = {(a["doc"], a["token"]) for a in claims.get("allow", [])}
    missing = []
    for doc in COVERED_DOCS:
        fence = False
        for number, line in enumerate((ROOT / doc).read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("```"):
                fence = not fence
                continue
            if fence:
                continue
            plain = normalize(re.sub(r"\]\([^)]*\)", "]", line))  # 링크 주소는 제외
            plain = re.sub(r"^#+ [\w.]+ ", "", plain)  # 제목의 절 번호는 제외
            values = covered.get((doc, number), [])
            for token in NUMBER.findall(plain):
                if (doc, token) not in allowed and token not in [v.rstrip("%") for v in values]:
                    missing.append(f"{doc}:{number}: {token}")
    return missing


def evidence(claims):
    lines = ["# 증빙 표", "",
             "한 번에 확인: `python scripts/verify_claims.py` (저장소의 결과 파일만 읽는다. GPU·데이터 불필요)", "",
             "이 파일은 `results/claims.json`에서 `python scripts/verify_claims.py --write-evidence`로 만든다. 직접 고치지 않는다.", "",
             "등급: MEASURED(이 저장소에서 실행) · RECORDED(기존 기록) · EXTERNAL(논문 등 외부) · PLANNED(미실시).",
             "「파일 대조」는 결과 파일의 값을 다시 읽어 비교했다는 뜻이다. RECORDED·EXTERNAL은 파일 대조 불가이며 출처만 적는다.",
             "자동 대조 범위는 README.md와 docs/DECK_SUMMARY.md다. JOURNEY·conclusions·EXPERIMENTS의 수치는 들어가지 않는다.", ""]
    for group in claims["groups"]:
        lines += [f"## {group['title']}", "",
                  f"- 만든 스크립트·명령: {group['command']}",
                  f"- 검증: {group['verification']}", "",
                  "| 주장 | 값 | 등급 | 결과 파일 (키) |", "|---|---:|---|---|"]
        for claim in claims["claims"]:
            if claim["group"] != group["id"]:
                continue
            source = claim.get("source")
            if source:
                parts = source["args"] if "op" in source else [source]
                parts = [a for p in parts for a in (p["args"] if "op" in p else [p])]
                prefix = f"{source['op']}: " if "op" in source else ""
                where = prefix + "<br>".join(f"`{p['file']}` `{p['key'].replace('|', ' → ')}`" for p in parts)
            else:
                where = "파일 대조 불가 — " + claim["note"]
            lines.append(f"| {claim['item']} | {claim['value']} | {claim['grade']} | {where} |")
        lines.append("")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write-evidence", action="store_true")
    p.add_argument("--quiet", action="store_true", help="FAIL 과 요약만 출력")
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    claims = json.loads(CLAIMS.read_text(encoding="utf-8"))
    if args.write_evidence:
        EVIDENCE.write_text(evidence(claims), encoding="utf-8", newline="\n")
        print(f"wrote {EVIDENCE.relative_to(ROOT)}")
        return 0
    results, covered = check(claims)
    failed = 0
    for claim, problems in results:
        status = "FAIL" if problems else ("PASS" if claim.get("source") else "문서만")
        failed += bool(problems)
        if problems or not args.quiet:
            note = "" if claim.get("source") else f"  (파일 대조 불가 — {claim['note']})"
            print(f"{status:5s} [{claim['grade']}] {claim['id']}: {claim['value']}{note}")
            for problem in problems:
                print(f"        {problem}")
    missing = uncovered(claims, covered)
    for line in missing:
        print(f"FAIL  대조 항목이 없는 수치 {line}")
    checked = sum(1 for c, _ in results if c.get("source"))
    print(f"\n항목 {len(results)}개 (파일 대조 {checked}, 문서만 {len(results) - checked}), "
          f"FAIL {failed}, 대조 항목이 없는 수치 {len(missing)}")
    return 1 if failed or missing else 0


if __name__ == "__main__":
    sys.exit(main())
