"""사후 분석(POST-HOC): 이미 나온 test 예측을 TuSimple 날짜 폴더(0530/0531/0601)별로 다시 집계한다.

새 학습·새 선택 없음. 사전 등록된 판정을 바꾸지 않으며, 결과는 원인 가설을 세우는 데만 쓴다.
입력: results/runs/<run>/test_pred.json, test_per_image.csv, data/tusimple/test_label.json
출력: results/posthoc_by_folder.json, results/posthoc_by_folder.md
"""
import csv
import json
import statistics as st
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "third_party" / "tusimple"))
from lane_py3 import LaneEval  # noqa: E402  공식 평가 로직 그대로

GROUPS = {"B0": "scratch U-Net · BCE", "E1": "ResNet34 U-Net", "L1": "BCE+Dice", "T1": "B0 + 좌우 반전 TTA"}
SEEDS = [42, 7, 2026]
FOLDERS = ["0530", "0531", "0601"]


def folder(raw_file):
    return raw_file.split("/")[1]


def read_lines(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def tusimple_by_folder(pred_path, gt_records):
    preds = {r["raw_file"]: r for r in read_lines(pred_path)}
    out = {}
    with tempfile.TemporaryDirectory() as td:
        for f in FOLDERS:
            gt = [r for r in gt_records if folder(r["raw_file"]) == f]
            gp, pp = Path(td) / f"gt_{f}.json", Path(td) / f"pred_{f}.json"
            gp.write_text("\n".join(json.dumps(r) for r in gt), encoding="utf-8")
            pp.write_text("\n".join(json.dumps(preds[r["raw_file"]]) for r in gt), encoding="utf-8")
            res = {d["name"]: d["value"] for d in json.loads(LaneEval.bench_one_submit(str(pp), str(gp)))}
            p, r = 1 - res["FP"], 1 - res["FN"]
            out[f] = {"n": len(gt), "acc": res["Accuracy"], "fp": res["FP"], "fn": res["FN"], "f1": 2 * p * r / (p + r) if p + r else 0.0}
    return out


def dice_by_folder(csv_path):
    acc = defaultdict(list)
    for row in csv.DictReader(open(csv_path, encoding="utf-8")):
        acc[folder(row["raw_file"])].append(float(row["dice"]))
    return {f: st.mean(acc[f]) for f in FOLDERS}


def main():
    gt_records = read_lines(ROOT / "data" / "tusimple" / "test_label.json")
    per_run, groups = {}, {}
    for g in GROUPS:
        rows = []
        for s in SEEDS:
            run = ROOT / "results" / "runs" / f"{g}_s{s}"
            if not (run / "test_pred.json").is_file():
                continue
            m = tusimple_by_folder(run / "test_pred.json", gt_records)
            d = dice_by_folder(run / "test_per_image.csv")
            for f in FOLDERS:
                m[f]["dice"] = d[f]
            per_run[f"{g}_s{s}"] = m
            rows.append(m)
        groups[g] = {f: {k: {"mean": st.mean(r[f][k] for r in rows), "std": st.stdev(r[f][k] for r in rows) if len(rows) > 1 else 0.0}
                         for k in ("dice", "acc", "fp", "fn", "f1")} | {"n": rows[0][f]["n"], "seeds": len(rows)} for f in FOLDERS}
    out = {"grade": "MEASURED, POST-HOC (사후 분석, 사전 등록 판정과 무관)", "per_run": per_run, "groups": groups}
    (ROOT / "results" / "posthoc_by_folder.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    md = ["# 사후 분석: TuSimple test 날짜 폴더별 성능 (POST-HOC)", "",
          "> 이미 나온 test 예측(`results/runs/*/test_pred.json`)을 폴더별로 다시 집계했다. 새 학습·새 선택 없음, 사전 등록 판정은 바뀌지 않는다.",
          "> 공식 `lane_py3.py`(지표 로직 원본)로 폴더별 Acc·FP·FN, F1 = 2PR/(P+R) (P=1−FP, R=1−FN). Dice는 이미지별 평균. seed 3개 평균 ± 표준편차.", ""]
    for key, label in [("dice", "test Dice"), ("acc", "Accuracy"), ("fn", "FN"), ("fp", "FP"), ("f1", "F1")]:
        md += [f"## {label}", "", "| 설정 | " + " | ".join(f"{f} (n={groups['B0'][f]['n']})" for f in FOLDERS) + " |", "|---|" + "---:|" * len(FOLDERS)]
        for g, desc in GROUPS.items():
            md.append(f"| {g} {desc} | " + " | ".join(f"{groups[g][f][key]['mean']:.4f} ± {groups[g][f][key]['std']:.4f}" for f in FOLDERS) + " |")
        md.append("")
    md += ["## B0 대비 차이 (평균의 차, seed 3개)", "", "| 설정 | 지표 | " + " | ".join(FOLDERS) + " |", "|---|---|" + "---:|" * len(FOLDERS)]
    for g in ("E1", "L1", "T1"):
        for key in ("dice", "fn"):
            md.append(f"| {g} | {key} | " + " | ".join(f"{groups[g][f][key]['mean'] - groups['B0'][f][key]['mean']:+.4f}" for f in FOLDERS) + " |")
    (ROOT / "results" / "posthoc_by_folder.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
