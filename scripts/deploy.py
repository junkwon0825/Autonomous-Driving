"""Phase 5: ONNX export(opset 17) · onnxruntime 일치 확인 · 지연 측정. GPU 가 비어 있을 때 실행한다.

python scripts/deploy.py            # B0_s42, E1_s42, M1_s42 -> results/deploy.json, deploy.csv

지연 두 가지 (batch 1, 1x3x288x512, warmup 50, 측정 200):
- device: GPU 텐서 입력 -> forward -> cuda.synchronize (PyTorch 만)
- host:   numpy 입력 -> GPU -> forward -> numpy 출력 (PyTorch·ONNX Runtime 같은 정의)
"""
import csv
import json
import time
from pathlib import Path

import numpy as np
import torch

from lane_segmentation.experiment import ROOT, cached_arrays, load_model, write_json

import onnxruntime as ort  # torch 를 먼저 import 해 CUDA DLL 을 찾게 한다

WARMUP, RUNS, SHAPE = 50, 200, (1, 3, 288, 512)


def stats(times):
    t = np.array(times) * 1000
    return {"mean_ms": float(t.mean()), "p95_ms": float(np.percentile(t, 95)), "fps_from_mean": float(1000 / t.mean())}


def measure(step):
    times = []
    for i in range(WARMUP + RUNS):
        start = time.perf_counter()
        step()
        if i >= WARMUP:
            times.append(time.perf_counter() - start)
    return stats(times)


def torch_timings(model, array, half):
    device_x = torch.from_numpy(array).cuda()
    host_x = torch.from_numpy(array)

    def forward(x):
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16, enabled=half):
            return model(x)

    def device_step():
        forward(device_x)
        torch.cuda.synchronize()

    def host_step():
        forward(host_x.cuda()).float().cpu().numpy()

    torch.cuda.synchronize()
    return {"device": measure(device_step), "host": measure(host_step)}


def main():
    outputs = ROOT / "experiments" / "onnx"
    outputs.mkdir(parents=True, exist_ok=True)
    torch.backends.cudnn.benchmark = False
    images, _ = cached_arrays("sel", (288, 512))
    samples = [images[i:i + 1].permute(0, 3, 1, 2).float().div(255).contiguous().numpy()
               for i in np.linspace(0, len(images) - 1, 20).astype(int)]
    results = {"gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "onnxruntime": ort.__version__,
               "input": list(SHAPE), "warmup": WARMUP, "runs": RUNS, "models": {}}
    if hasattr(ort, "preload_dlls"):
        ort.preload_dlls()
    for run in ("B0_s42", "E1_s42", "M1_s42"):
        checkpoint = ROOT / "experiments" / run / "best.pt"
        if not checkpoint.is_file():
            results["models"][run] = {"skipped": "no checkpoint"}
            continue
        model, _ = load_model(checkpoint, torch.device("cuda"))
        entry = {"parameters": sum(p.numel() for p in model.parameters()),
                 "state_dict_mb_fp32": sum(v.numel() * v.element_size() for v in model.state_dict().values()) / 1e6}
        entry["pytorch_fp32"] = torch_timings(model, samples[0], False)
        entry["pytorch_fp16_autocast"] = torch_timings(model, samples[0], True)
        path = outputs / f"{run}.onnx"
        try:
            torch.onnx.export(model, torch.from_numpy(samples[0]).cuda(), str(path), opset_version=17,
                              input_names=["image"], output_names=["logits"], dynamo=False)
            entry["onnx_mb"] = path.stat().st_size / 1e6
            with torch.inference_mode():
                reference = [model(torch.from_numpy(s).cuda()).cpu().numpy() for s in samples]
            for provider in ("CUDAExecutionProvider", "CPUExecutionProvider"):
                session = ort.InferenceSession(str(path), providers=[provider])
                if session.get_providers()[0] != provider:
                    entry[f"ort_{provider}"] = {"error": f"fell back to {session.get_providers()[0]}"}
                    continue
                outputs_ort = [session.run(None, {"image": s})[0] for s in samples]
                item = {
                    "max_abs_logit_diff": float(max(np.abs(a - b).max() for a, b in zip(reference, outputs_ort))),
                    "pixels_with_different_sign": int(sum(((a >= 0) != (b >= 0)).sum()
                                                          for a, b in zip(reference, outputs_ort))),
                    "samples": len(samples),
                }
                if provider == "CUDAExecutionProvider":
                    item["host"] = measure(lambda: session.run(None, {"image": samples[0]}))
                entry[f"ort_{provider}"] = item
        except Exception as error:  # 실패도 결과로 남긴다
            entry["onnx_error"] = f"{type(error).__name__}: {error}"
        results["models"][run] = entry
        print(run, json.dumps(entry, indent=1), flush=True)
        del model
        torch.cuda.empty_cache()
    write_json(ROOT / "results" / "deploy.json", results)
    with (ROOT / "results" / "deploy.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("model", "backend", "scope", "mean_ms", "p95_ms", "fps", "parameters", "onnx_mb"))
        for run, entry in results["models"].items():
            for backend in ("pytorch_fp32", "pytorch_fp16_autocast", "ort_CUDAExecutionProvider"):
                for scope in ("device", "host"):
                    value = entry.get(backend, {}).get(scope)
                    if value:
                        writer.writerow((run, backend, scope, f"{value['mean_ms']:.2f}", f"{value['p95_ms']:.2f}",
                                         f"{value['fps_from_mean']:.1f}", entry["parameters"],
                                         f"{entry.get('onnx_mb', float('nan')):.1f}"))


if __name__ == "__main__":
    main()
