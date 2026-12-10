"""results/culane/<run>_<mode>.json 7개 -> results/culane/summary.md, summary.json (docs/culane_preregistration.md §5–6)."""
import json
from pathlib import Path

import numpy as np

from lane_segmentation.culane import CATEGORIES

R = Path("results/culane")
MODELS, SEEDS = ("B0", "E1"), (42, 7, 2026)
H1_SET = {"night", "no_line", "shadow", "dazzle_light"}

load = lambda tag: json.loads((R / f"{tag}.json").read_text(encoding="utf-8"))
runs = {m: [load(f"{m}_s{s}_P") for s in SEEDS] for m in MODELS}
sens = load("B0_s42_S")


def stat(values):
    return {"mean": float(np.mean(values)), "std": float(np.std(values, ddof=1)), "seeds": [float(v) for v in values]}


def fmt(s, digits=4):
    return f"{s['mean']:.{digits}f} ± {s['std']:.{digits}f}"


out = {"categories": {}, "overall": {}, "h1": {}}
for cat in CATEGORIES:
    out["categories"][cat] = {"images": runs["B0"][0]["categories"][cat]["images"]}
    for m in MODELS:
        c = [r["categories"][cat] for r in runs[m]]
        e = {k: stat([x[k] for x in c]) for k in ("fp", "dice_mean", "empty_predictions")}
        if cat != "crossroad":
            e.update({k: stat([x[k] for x in c]) for k in ("f1", "precision", "recall")})
        out["categories"][cat][m] = e
for m in MODELS:
    out["overall"][m] = {k: stat([r["overall"][k] for r in runs[m]]) for k in ("f1", "precision", "recall", "tp", "fp", "fn")}
    out["overall"][m]["mean_run_ms"] = stat([r["mean_run_ms_all"] for r in runs[m]])
    ranked = sorted((c for c in CATEGORIES if c != "crossroad"), key=lambda c: out["categories"][c][m]["f1"]["mean"])
    out["h1"][m] = {"lowest4": ranked[:4], "overlap": sorted(H1_SET & set(ranked[:4]))}
b0, e1 = out["overall"]["B0"]["f1"]["seeds"], out["overall"]["E1"]["f1"]["seeds"]
out["h2"] = "E1이 높음" if min(e1) > max(b0) else "E1이 낮음" if max(e1) < min(b0) else "차이 불명"
out["errors_total"] = {f"{m}_s{s}_P": runs[m][i]["errors_total"] for m in MODELS for i, s in enumerate(SEEDS)}
out["errors_total"]["B0_s42_S"] = sens["errors_total"]

md = ["# CULane zero-shot 요약 (MEASURED)", "",
      "TuSimple로만 학습, CULane test 34,680장. F1은 **비공식 Python 재구현**(공식 도구 수치와 직접 비교 불가). "
      "± 는 seed 3개(42·7·2026)의 표본 표준편차. 주 분석 P. 생성: `scripts/summarize_culane.py`.", "",
      "## 범주별 F1 · Dice", "",
      "Dice는 학습 라벨과 GT 굵기가 달라 범주 간 상대 비교로만 읽는다. Crossroad는 GT 차선이 없어 F1 대신 아래 FP 표를 본다.", "",
      "| 범주 | 장수 | B0 F1 | E1 F1 | B0 Dice | E1 Dice |", "|---|---:|---:|---:|---:|---:|"]
for cat, v in out["categories"].items():
    f1 = [fmt(v[m]["f1"]) if "f1" in v[m] else "—" for m in MODELS]
    md.append(f"| {cat} | {v['images']:,} | {f1[0]} | {f1[1]} | {fmt(v['B0']['dice_mean'])} | {fmt(v['E1']['dice_mean'])} |")
md += ["", "## 전체 F1 (TP/FP/FN 합, Crossroad는 FP만)", "",
       "| 모델 | seed 42 | seed 7 | seed 2026 | 평균 ± 표준편차 | Precision | Recall |", "|---|---:|---:|---:|---:|---:|---:|"]
for m in MODELS:
    o = out["overall"][m]
    md.append(f"| {m} | " + " | ".join(f"{v:.4f}" for v in o["f1"]["seeds"]) + f" | {fmt(o['f1'])} | {fmt(o['precision'])} | {fmt(o['recall'])} |")
md += ["", f"H2 판정(사전 등록 §6): **{out['h2']}**", "", "## H1: F1이 가장 낮은 4개 범주", ""]
for m in MODELS:
    h = out["h1"][m]
    md.append(f"- {m}: {', '.join(h['lowest4'])} → 미리 적은 {{night, no_line, shadow, dazzle_light}}와 {len(h['overlap'])}개 겹침")
md += ["", "## Crossroad FP 개수", "", "| 모델 | seed 42 | seed 7 | seed 2026 | 평균 ± 표준편차 |", "|---|---:|---:|---:|---:|"]
for m in MODELS:
    s = out["categories"]["crossroad"][m]["fp"]
    md.append(f"| {m} | " + " | ".join(f"{int(v):,}" for v in s["seeds"]) + f" | {fmt(s, 0)} |")
p = runs["B0"][0]
md += ["", "## 민감도: S(패딩 없음) vs P (B0 seed 42, 단일 실행)", "", "| 범주 | P F1 | S F1 | P Dice | S Dice |", "|---|---:|---:|---:|---:|"]
for cat in CATEGORIES:
    a, b = p["categories"][cat], sens["categories"][cat]
    f1 = ["—", "—"] if cat == "crossroad" else [f"{a['f1']:.4f}", f"{b['f1']:.4f}"]
    md.append(f"| {cat} | {f1[0]} | {f1[1]} | {a['dice_mean']:.4f} | {b['dice_mean']:.4f} |")
md.append(f"| **전체** | {p['overall']['f1']:.4f} | {sens['overall']['f1']:.4f} | | |")
md.append(f"| Crossroad FP | {p['categories']['crossroad']['fp']:,} | {sens['categories']['crossroad']['fp']:,} | | |")
md += ["", "## 처리 시간과 오류", "",
       "이미지당 읽기·전처리 + 추론(배치 16 분할) + 후처리 시간의 합. 병렬 처리라 실제 처리량이나 단일 영상 지연이 아니다.", "",
       "| 모델 | ms/장 (seed 3개) |", "|---|---:|"]
md += [f"| {m} | {fmt(out['overall'][m]['mean_run_ms'], 1)} |" for m in MODELS]
md += ["", f"처리 오류 이미지: 7개 실행 합계 {sum(out['errors_total'].values())}장.", ""]
(R / "summary.md").write_text("\n".join(md), encoding="utf-8")
(R / "summary.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print("\n".join(md))
