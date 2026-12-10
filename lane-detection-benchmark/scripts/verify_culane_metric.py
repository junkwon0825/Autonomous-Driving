"""V2: 우리 CULane F1 재구현과 CLRNet 구현(third_party/culane_metric)을 같은 예측에 적용해 비교.

python scripts/verify_culane_metric.py
판정 기준은 실행 전에 results/verification/culane_metric_crosscheck.json 의 "criteria" 에 적어 두었고,
이 스크립트는 그 항목을 바꾸지 않는다. 출력: 같은 json 의 "result" 와 .md.
CLRNet 파일은 수정하지 않고 그 함수(load_culane_img_data, culane_metric official=True)를 이미지마다 부른다.
"""
import importlib.util
import json
import os
import sys
import time
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from lane_segmentation import culane

ROOT = Path(__file__).resolve().parents[1]
RUN = "B0_s42_P"
GT_ROOT = ROOT / "data" / "culane"
PRED_ROOT = ROOT / "experiments" / "culane_pred" / RUN
LIST_DIR = GT_ROOT / "list" / "test_split"
OUTPUT = ROOT / "results" / "verification" / "culane_metric_crosscheck.json"

_other = None


def load_other():
    """official=True 경로에서 쓰지 않는 import 는 없으면 빈 모듈로 대체한다."""
    stubs = {"tqdm": ("tqdm",), "p_tqdm": ("t_map", "p_map"), "shapely": (), "shapely.geometry": ("LineString", "Polygon")}
    for name, attrs in stubs.items():
        try:
            importlib.import_module(name)
        except ImportError:
            module = types.ModuleType(name)
            for attr in attrs:
                setattr(module, attr, None)
            sys.modules[name] = module
    spec = importlib.util.spec_from_file_location("clrnet_culane_metric", ROOT / "third_party" / "culane_metric" / "culane_metric.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def init_worker():
    global _other
    cv2.setNumThreads(1)
    _other = load_other()


def drop_repeats(lanes):
    out = [[p for i, p in enumerate(lane) if i == 0 or p != lane[i - 1]] for lane in lanes]
    return [lane for lane in out if len(lane) >= 2]


def evaluate_one(entry):
    gt_path, pred_path = culane.lines_path(GT_ROOT, entry), culane.lines_path(PRED_ROOT, entry)
    gt, pred = culane.read_lines_file(gt_path), culane.read_lines_file(pred_path)
    ours = culane.count_image(gt, pred)
    other_gt, other_pred = _other.load_culane_img_data(gt_path), _other.load_culane_img_data(pred_path)
    error = ""
    try:
        other = _other.culane_metric(other_pred, other_gt, official=True)[0.5]
    except Exception as exc:  # 원본은 여기서 멈춘다. 연속 중복점을 지우고 다시 계산하며, 그런 이미지를 센다.
        error = f"{type(exc).__name__}: {exc}"
        other = _other.culane_metric(drop_repeats(other_pred), drop_repeats(other_gt), official=True)[0.5]
    return entry, ours, tuple(other), len(gt), len(pred), error


def metrics(counts):
    return culane.f1_from_counts(*(int(v) for v in counts))


def add(total, counts):
    return [a + b for a, b in zip(total, counts)]


def main():
    report = json.loads(OUTPUT.read_text(encoding="utf-8"))
    start = time.time()
    lists = {cat: [l.split()[0] for l in (LIST_DIR / name).read_text(encoding="utf-8").splitlines() if l.strip()]
             for cat, name in culane.CATEGORIES.items()}
    entries = [(cat, e) for cat, es in lists.items() for e in es]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 4) - 2), initializer=init_worker) as pool:
        rows = []
        for i, row in enumerate(pool.map(evaluate_one, [e for _, e in entries], chunksize=32)):
            rows.append(row)
            if (i + 1) % 5000 == 0:
                print(f"{i + 1}/{len(entries)}  {time.time() - start:.0f}s", flush=True)

    stored = json.loads((ROOT / "results" / "culane" / f"{RUN}_eval.json").read_text(encoding="utf-8"))
    categories, total_ours, total_other = {}, [0, 0, 0], [0, 0, 0]
    differing, errors, empty_gt, masked = 0, [], {}, {}
    for (cat, _), (entry, ours, other, n_gt, n_pred, error) in zip(entries, rows):
        c = categories.setdefault(cat, {"images": 0, "ours": [0, 0, 0], "other": [0, 0, 0], "images_with_different_counts": 0})
        c["images"] += 1
        c["ours"], c["other"] = add(c["ours"], ours), add(c["other"], other)
        total_ours, total_other = add(total_ours, ours), add(total_other, other)
        if tuple(ours) != tuple(other):
            c["images_with_different_counts"] += 1
            differing += 1
        if error:
            errors.append({"image": entry, "error": error})
        if cat != "crossroad" and n_gt == 0:
            e = empty_gt.setdefault(cat, {"images": 0, "pred_lanes": 0, "ours": [0, 0, 0], "other": [0, 0, 0]})
            e["images"] += 1
            e["pred_lanes"] += n_pred
            e["ours"], e["other"] = add(e["ours"], ours), add(e["other"], other)
            mask = GT_ROOT / "laneseg_label_w16_test" / (entry.lstrip("/").rsplit(".", 1)[0] + ".png")
            if np.asarray(Image.open(mask)).any():  # 좌표 GT 는 비었는데 마스크에는 차선이 있는 이미지
                m = masked.setdefault(cat, {"images": 0, "pred_lanes": 0, "ours": [0, 0, 0], "other": [0, 0, 0]})
                m["images"] += 1
                m["pred_lanes"] += n_pred
                m["ours"], m["other"] = add(m["ours"], ours), add(m["other"], other)

    table, ok = {}, True
    for cat, c in categories.items():
        a, b = metrics(c["ours"]), metrics(c["other"])
        saved = stored[cat]
        assert a["fp"] == saved["fp"] and (cat == "crossroad" or (a["tp"] == saved["tp"] and a["fn"] == saved["fn"])), \
            f"ours recomputed differs from stored eval: {cat}"
        row = {"images": c["images"], "images_with_different_counts": c["images_with_different_counts"], "ours": a, "other": b}
        if cat == "crossroad":
            row["fp_relative_diff"] = abs(a["fp"] - b["fp"]) / max(a["fp"], 1)
            row["match"] = row["fp_relative_diff"] <= 0.005
        else:
            row["delta_f1"] = b["f1"] - a["f1"]
            row["match"] = abs(row["delta_f1"]) <= 0.005
        ok &= row["match"]
        table[cat] = row
    overall = {"ours": metrics(total_ours), "other": metrics(total_other)}
    overall["delta_f1"] = overall["other"]["f1"] - overall["ours"]["f1"]
    overall["match"] = abs(overall["delta_f1"]) <= 0.005
    ok &= overall["match"]

    keys = ("tp", "fp", "fn")
    report["status"] = "done"
    report["result"] = {
        "verdict": "일치" if ok else "불일치",
        "grade": "MEASURED, 단일 실행(B0 seed 42 P)",
        "images": len(rows),
        "images_with_different_counts": differing,
        "ours_recomputed_equals_stored_eval": True,
        "categories": table,
        "overall": overall,
        "max_abs_delta_f1": max(abs(r["delta_f1"]) for r in list(table.values()) + [overall] if "delta_f1" in r),
        "empty_gt_outside_crossroad": {k: {"images": v["images"], "pred_lanes": v["pred_lanes"],
                                           "ours": dict(zip(keys, v["ours"])), "other": dict(zip(keys, v["other"]))}
                                       for k, v in empty_gt.items()},
        "empty_gt_images_total": sum(v["images"] for v in empty_gt.values()),
        "empty_lines_but_mask_has_lanes": {k: {"images": v["images"], "pred_lanes": v["pred_lanes"],
                                               "ours": dict(zip(keys, v["ours"])), "other": dict(zip(keys, v["other"]))}
                                           for k, v in masked.items()},
        "empty_lines_but_mask_has_lanes_total": sum(v["images"] for v in masked.values()),
        "other_needed_duplicate_point_removal": {"images": len(errors), "examples": errors[:5]},
        "seconds": round(time.time() - start),
    }
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_markdown(report)
    print(json.dumps({k: report["result"][k] for k in ("verdict", "max_abs_delta_f1", "images_with_different_counts",
                                                       "empty_gt_images_total",
                                                       "empty_lines_but_mask_has_lanes_total", "seconds")}, ensure_ascii=False))


def write_markdown(report):
    r = report["result"]
    lines = ["# V2: CULane F1 구현 교차 확인", "",
             f"- 판정: **「{r['verdict']}」** ({r['grade']})",
             f"- 기준(실행 전 기록): {report['criteria']['rule']}",
             f"- 우리 구현: `{report['criteria']['ours']}`",
             f"- 비교 구현: {report['criteria']['other']}",
             f"- 예측: `{report['criteria']['prediction']}`, {r['images']:,}장",
             "", "| 범주 | 장수 | 우리 F1 | CLRNet F1 | ΔF1 | TP/FP/FN 이 다른 이미지 | 판정 |", "|---|---:|---:|---:|---:|---:|---|"]
    for cat, c in r["categories"].items():
        if cat == "crossroad":
            lines.append(f"| crossroad (FP) | {c['images']:,} | {c['ours']['fp']} | {c['other']['fp']} | "
                         f"상대 차 {c['fp_relative_diff']:.4f} | {c['images_with_different_counts']} | {'일치' if c['match'] else '불일치'} |")
        else:
            lines.append(f"| {cat} | {c['images']:,} | {c['ours']['f1']:.4f} | {c['other']['f1']:.4f} | {c['delta_f1']:+.4f} | "
                         f"{c['images_with_different_counts']} | {'일치' if c['match'] else '불일치'} |")
    o = r["overall"]
    lines.append(f"| **전체** | {r['images']:,} | {o['ours']['f1']:.4f} | {o['other']['f1']:.4f} | {o['delta_f1']:+.4f} | "
                 f"{r['images_with_different_counts']} | {'일치' if o['match'] else '불일치'} |")
    lines += ["", f"## `.lines.txt`는 비었는데 w16 마스크에는 차선이 있는 이미지: {r['empty_lines_but_mask_has_lanes_total']}장", ""]
    for cat, v in r["empty_lines_but_mask_has_lanes"].items():
        lines.append(f"- {cat}: {v['images']}장, 예측 차선 {v['pred_lanes']}개. 우리 TP/FP/FN "
                     f"{v['ours']['tp']}/{v['ours']['fp']}/{v['ours']['fn']}, CLRNet {v['other']['tp']}/{v['other']['fp']}/{v['other']['fn']}.")
    lines += ["", "두 구현이 똑같이 처리한다. GT를 `.lines.txt`에서만 읽으므로 이 이미지의 GT 차선은 0개이고, 예측 차선은 모두 FP, "
              "FN은 0이다. 마스크의 차선은 F1에 들어가지 않는다.",
              f"참고: crossroad를 뺀 범주에서 `.lines.txt`가 빈 이미지는 모두 {r['empty_gt_images_total']}장이며 "
              "위 이미지를 뺀 나머지는 마스크도 비어 있다.", "",
              "## 한계", "", "- 공식 C++ 도구는 실행하지 않았다. 두 Python 구현이 같다는 것이 공식 도구와 같다는 뜻은 아니다.",
              "- 예측 한 세트(B0 seed 42, P)만 비교했다.",
              f"- 원본 구현이 오류를 낸 이미지(연속 중복점 제거 후 재계산): {r['other_needed_duplicate_point_removal']['images']}장."]
    OUTPUT.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
