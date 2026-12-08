"""results/runs/*/ 에서 ablation 표와 그림 생성 -> results/ablation.csv, ablation.md, figures/."""
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from decide import paired_bootstrap

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "runs"
CHANGE = {
    "B0": "기준: scratch U-Net, BCE, 288x512", "E1": "smp Unet-ResNet34 ImageNet (묶음 교체)",
    "L1": "손실 BCE+Dice", "L2": "손실 Focal+Dice", "S1": "입력 360x640", "T1": "B0 + hflip TTA",
    "C1": "조합 (원인 주장 안 함)", "M1": "smp Unet-MobileNetV2 ImageNet (Phase 5, 묶음 교체)",
    "E0": "smp Unet-ResNet34 scratch (사후 추가 탐색)",
}
ORDER = list(CHANGE)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def per_image(path):
    if not path.is_file():
        return None
    with path.open(encoding="utf-8") as f:
        return np.array([float(r["dice"]) for r in csv.DictReader(f)])


def collect():
    rows = []
    for folder in sorted(RUNS.iterdir()):
        if "_s" not in folder.name or folder.name.startswith("baseline"):
            continue
        run, seed = folder.name.rsplit("_s", 1)
        selection, test = read_json(folder / "selection.json"), read_json(folder / "test.json")
        done = read_json(folder / "done.json")
        if run in ("T1",):
            done = None
        if selection is None:
            continue
        row = {"run": run, "seed": int(seed), "change": CHANGE.get(run, run),
               "parameters": done and done["parameters"], "epochs_run": done and done["epochs_run"],
               "best_epoch": done and done["best_epoch"],
               "train_minutes": done and round(done["train_seconds"] / 60, 1),
               "tau": selection["tau_dice"], "sel_dice": selection["dice"]["mean_dice"],
               "sel_f1": selection["tusimple"]["f1"], "pp": json.dumps(selection["postprocess"])}
        if test:
            row.update(test_dice=test["dice"]["mean_dice"], test_acc=test["tusimple"]["accuracy"],
                       test_fp=test["tusimple"]["fp"], test_fn=test["tusimple"]["fn"], test_f1=test["tusimple"]["f1"],
                       test_dice_ex7=test["dice_excluding_7"]["mean_dice"],
                       run_time_ms=test["run_time_ms"]["mean"], over_200ms=test["run_time_ms"]["over_200ms"])
            base = per_image(RUNS / f"B0_s{seed}" / "test_per_image.csv")
            if run != "B0" and base is not None:
                delta, low, high = paired_bootstrap(per_image(folder / "test_per_image.csv"), base, n=2000)
                row.update(test_delta_dice=delta, test_ci_low=low, test_ci_high=high)
        rows.append(row)
    return sorted(rows, key=lambda r: (ORDER.index(r["run"]) if r["run"] in ORDER else 99, r["seed"] != 42, r["seed"]))


METRICS = ("sel_dice", "test_dice", "test_acc", "test_fp", "test_fn", "test_f1")


def aggregate(rows):
    out = {}
    for run in dict.fromkeys(r["run"] for r in rows):
        group = [r for r in rows if r["run"] == run and "test_dice" in r]
        if not group:
            continue
        out[run] = {"n": len(group), "seeds": [r["seed"] for r in group]}
        for key in METRICS:
            values = [r[key] for r in group]
            out[run][key] = {"mean": float(np.mean(values)), "values": values,
                             "std": float(np.std(values, ddof=1)) if len(values) > 1 else None}
    return out


def fmt(value):
    if value["std"] is None:
        return f"{value['mean']:.4f}"
    if len(value["values"]) == 2:
        return " / ".join(f"{v:.4f}" for v in value["values"])
    return f"{value['mean']:.4f} ± {value['std']:.4f}"


def markdown(rows, groups):
    composition = read_json(ROOT / "results" / "phase2_composition.json")
    lines = ["# Ablation 결과 (MEASURED)", "",
             "학습 0313+0601 (3,268) / 선택 0531 (358) / 보고 TuSimple test (2,782). τ·후처리는 실행마다 0531에서 선택.",
             "TuSimple 지표는 로컬 공식 스크립트 계산(리더보드 제출 아님). F1은 P=1-FP, R=1-FN 파생값.",
             "`results/runs/<run>/` 의 json에서 `scripts/summarize.py` 가 생성.", "",
             "## seed 42 (단일 실행 비교, B0 대비 한 변수)", "",
             "| ID | 변경 | 0531 Dice | Δ0531 [95% CI] | 판정 | test Dice | Δtest [95% CI] | Acc | FP | FN | F1 | 학습(분) |",
             "|---|---|---:|---|---|---:|---|---:|---:|---:|---:|---:|"]
    for r in (r for r in rows if r["seed"] == 42):
        effect = (composition or {}).get("effects", {}).get(r["run"])
        if r["run"] == "C1":
            decisions = read_json(ROOT / "results" / "phase2_decisions.json")
            effect = (decisions or {}).get("C1_vs_B0")
        sel = (f"{effect['delta_vs_B0']:+.4f} [{effect['ci95'][0]:+.4f}, {effect['ci95'][1]:+.4f}]" if effect else "—")
        verdict = {"effective": "효과 있음", "worse": "악화", "unclear": "차이 불명"}.get(effect and effect["verdict"], "—")
        if r["run"] == "C1":
            verdict = "조합"
        test = (f"{r['test_delta_dice']:+.4f} [{r['test_ci_low']:+.4f}, {r['test_ci_high']:+.4f}]"
                if "test_delta_dice" in r else "—")
        values = " | ".join(f"{r[k]:.4f}" if k in r else "—" for k in ("test_acc", "test_fp", "test_fn", "test_f1"))
        lines.append(f"| {r['run']} | {r['change']} | {r['sel_dice']:.4f} | {sel} | {verdict} | "
                     f"{r.get('test_dice', float('nan')):.4f} | {test} | {values} | {r['train_minutes'] or '—'} |")
    lines += ["", "부트스트랩 CI는 이미지 표본 변동만 반영하고 학습 무작위성(seed)은 반영하지 않는다.", "",
              "## seed 반복 (평균 ± 표본 표준편차; n=2면 두 값)", "",
              "| ID | n | seeds | 0531 Dice | test Dice | Acc | FP | FN | F1 |", "|---|---:|---|---:|---:|---:|---:|---:|---:|"]
    for run, g in groups.items():
        if g["n"] > 1:
            lines.append(f"| {run} | {g['n']} | {g['seeds']} | " + " | ".join(fmt(g[k]) for k in METRICS) + " |")
    lines += ["", "## 선택된 τ·후처리", "", "| run | τ_dice | 후처리 (τ_pp, gate, min_points, band) | run_time 평균 ms | 200ms 초과 |",
              "|---|---:|---|---:|---:|"]
    for r in rows:
        pp = json.loads(r["pp"])
        lines.append(f"| {r['run']}_s{r['seed']} | {r['tau']} | {pp['threshold']}, {pp['gate']:.0f}, {pp['min_points']}, "
                     f"{pp['band']} | {r.get('run_time_ms', float('nan')):.1f} | {r.get('over_200ms', '—')} |")
    return "\n".join(lines) + "\n"


def figures(rows, groups):
    out = ROOT / "results" / "figures"
    runs = [r for r in ORDER if r in groups]
    figure, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for axis, key, title in zip(axes, ("test_dice", "test_f1", "test_acc"),
                                ("test mean Dice", "test lane F1 (derived)", "test TuSimple Accuracy")):
        for i, run in enumerate(runs):
            values = groups[run][key]["values"]
            axis.bar(i, np.mean(values), color="#4c78a8", alpha=0.7)
            axis.scatter([i] * len(values), values, color="black", s=14, zorder=3)
        everything = [v for run in runs for v in groups[run][key]["values"]]
        axis.set_ylim(min(everything) - 0.02, max(everything) + 0.01)
        axis.set_xticks(range(len(runs)), runs)
        axis.set_title(title + " (axis does not start at 0)", fontsize=10)
    figure.tight_layout()
    figure.savefig(out / "ablation_test.png", dpi=130)
    plt.close(figure)
    figure, axis = plt.subplots(figsize=(9, 5))
    for r in (r for r in rows if r["seed"] == 42 and r["run"] != "T1"):
        path = RUNS / f"{r['run']}_s42" / "metrics.csv"
        if path.is_file():
            with path.open(encoding="utf-8") as f:
                log = list(csv.DictReader(f))
            axis.plot([int(x["epoch"]) for x in log], [float(x["val_dice_at_0.5"]) for x in log],
                      marker="o", ms=3, label=r["run"])
    axis.set_xlabel("epoch")
    axis.set_ylabel("0531 Dice @0.5 (input resolution, reference only)")
    axis.legend()
    figure.tight_layout()
    figure.savefig(out / "val_dice_curves.png", dpi=130)
    plt.close(figure)


def main():
    rows = collect()
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (ROOT / "results" / "ablation.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)
    groups = aggregate(rows)
    (ROOT / "results" / "ablation_groups.json").write_text(json.dumps(groups, indent=2), encoding="utf-8")
    (ROOT / "results" / "ablation.md").write_text(markdown(rows, groups), encoding="utf-8")
    if groups:
        figures(rows, groups)
    print(markdown(rows, groups))


if __name__ == "__main__":
    main()
