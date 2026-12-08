"""사전 등록 §5 규칙을 그대로 적용 (선택 split 0531 결과만 읽는다).

python scripts/decide.py compose   # 효과 판정 + C1 구성 -> results/phase2_composition.json, configs/phase2/C1.yaml
python scripts/decide.py finalize  # (C1 선택 후) 최고 설정 + 반복 대상 -> results/phase2_decisions.json
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "runs"
CONFIGS = ROOT / "configs" / "phase2"


def load(run):
    selection = json.loads((RUNS / f"{run}_s42" / "selection.json").read_text(encoding="utf-8"))
    with (RUNS / f"{run}_s42" / "sel_per_image.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return selection, [r["image"] for r in rows], np.array([float(r["dice"]) for r in rows])


def paired_bootstrap(a, b, n=10000):
    """a - b 의 이미지 단위 짝지은 부트스트랩 95% CI (rng 0)."""
    diff = a - b
    rng = np.random.default_rng(0)
    means = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(n)])
    return float(diff.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def effect(delta, low, high):
    if delta >= 0.010 and low > 0:
        return "effective"
    if delta <= -0.010 and high < 0:
        return "worse"
    return "unclear"


def compare(run):
    selection, images, dice = load(run)
    _, base_images, base = load("B0")
    assert images == base_images
    delta, low, high = paired_bootstrap(dice, base)
    return {"mean_dice": selection["dice"]["mean_dice"], "f1": selection["tusimple"]["f1"],
            "tau": selection["tau_dice"], "delta_vs_B0": delta, "ci95": [low, high],
            "verdict": effect(delta, low, high), "note": "단일 실행(seed 42)"}


def compose():
    effects = {run: compare(run) for run in ("E1", "L1", "L2", "S1", "T1")}
    ok = {run for run, e in effects.items() if e["verdict"] == "effective"}
    loss = None
    losses = [r for r in ("L1", "L2") if r in ok]
    if losses:
        loss = losses[0]
        if len(losses) == 2 and effects["L2"]["delta_vs_B0"] - effects["L1"]["delta_vs_B0"] >= 0.001:
            loss = "L2"
    elements = [r for r in ("E1",) if r in ok] + ([loss] if loss else []) + [r for r in ("S1",) if r in ok]
    elements += [r for r in ("T1",) if r in ok]
    trained_elements = [e for e in elements if e != "T1"]
    # §5.3-4: 요소 2개 이상이면 C1. 학습 요소가 1개뿐이면(그 요소 + T1) 같은 체크포인트에 TTA 만 얹는다.
    run_c1 = len(elements) >= 2
    config = None
    if run_c1:
        config = yaml.safe_load((CONFIGS / "B0.yaml").read_text(encoding="utf-8"))
        config["id"] = "C1"
        if "E1" in elements:
            config["model"] = "resnet34"
        if loss:
            config["loss"] = {"L1": "bce_dice", "L2": "focal_dice"}[loss]
        if "S1" in elements:
            config["image_size"] = [360, 640]
        if "T1" in elements:
            config["tta"] = True
        if len(trained_elements) == 1:
            config["checkpoint"] = f"experiments/{trained_elements[0]}_s{{seed}}/best.pt"
        (CONFIGS / "C1.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    payload = {"baseline_B0_mean_dice": load("B0")[0]["dice"]["mean_dice"], "effects": effects,
               "elements": elements, "run_C1": run_c1, "C1_config": config}
    (ROOT / "results" / "phase2_composition.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def finalize():
    composition = json.loads((ROOT / "results" / "phase2_composition.json").read_text(encoding="utf-8"))
    candidates = ["B0", "E1", "L1", "L2", "S1", "T1"] + (["C1"] if composition["run_C1"] else [])
    table = {}
    for run in candidates:
        selection = load(run)[0]
        done_run = "B0" if run == "T1" else run
        if run == "C1" and composition["C1_config"].get("checkpoint"):
            done_run = composition["C1_config"]["checkpoint"].split("/")[1].split("_")[0]
        done = json.loads((RUNS / f"{done_run}_s42" / "done.json").read_text(encoding="utf-8"))
        table[run] = {"mean_dice": selection["dice"]["mean_dice"], "parameters": done["parameters"],
                      "tta": selection["tta"]}
    top = max(v["mean_dice"] for v in table.values())
    near = [r for r in candidates if top - table[r]["mean_dice"] < 0.001]
    best = min(near, key=lambda r: (table[r]["parameters"], table[r]["tta"]))
    if composition["run_C1"]:
        third = "C1"
    else:
        order = ["L1", "L2", "S1"]
        third = max(order, key=lambda r: (table[r]["mean_dice"], -order.index(r)))
    payload = {"candidates_sel0531": table, "best": best, "repeat_targets": ["B0", "E1", third],
               "repeat_seeds": [7, 2026], "run_C1": composition["run_C1"]}
    if composition["run_C1"]:
        payload["C1_vs_B0"] = compare("C1")
    (ROOT / "results" / "phase2_decisions.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("compose", "finalize"))
    {"compose": compose, "finalize": finalize}[parser.parse_args().step]()
