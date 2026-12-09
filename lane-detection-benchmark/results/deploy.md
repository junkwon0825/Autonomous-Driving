# 배포 측정 (Phase 5, MEASURED, 단일 실행)

GPU NVIDIA GeForce RTX 4060 Laptop GPU (노트북), torch 2.11.0+cu128, onnxruntime-gpu 1.23.2, 입력 1×3×288×512, warmup 50, 측정 200회.
원자료 `results/deploy.json`·`deploy.csv`, 생성 `scripts/deploy.py`. 지연은 **모델 forward 만**이며 이미지 읽기·후처리는 빠져 있다.

## 정확도–속도

| 모델 | test Dice | TuSimple Acc | FP | FN | 파라미터 | ONNX MB | PyTorch FP32 ms (평균/p95) | FP16 autocast ms | ONNX Runtime CUDA ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 scratch U-Net | 0.7866 | 0.9417 | 0.0890 | 0.0757 | 7,763,041 | 31.1 | 7.87 / 11.01 | 5.47 / 7.15 | 7.37 / 8.30 |
| E1 ResNet34 U-Net | 0.7843 | 0.9453 | 0.0828 | 0.0671 | 24,436,369 | 97.7 | 7.75 / 11.45 | 8.53 / 10.14 | 6.08 / 6.43 |
| M1 MobileNetV2 U-Net | 0.7861 | 0.9472 | 0.0803 | 0.0712 | 6,628,945 | 26.5 | 9.14 / 12.36 | 12.16 / 16.64 | 5.12 / 6.75 |

세 지연 열은 같은 정의다(host: numpy 입력 → GPU → forward → numpy 출력). GPU 텐서 입력만 잰 값(device)은 csv에 있다.

## ONNX 출력 일치 (0531 이미지 20장, PyTorch CUDA FP32 기준)

| 모델 | 실행 공급자 | 로짓 최대 절대오차 | 0 기준 부호가 다른 화소 수 |
|---|---|---:|---:|
| B0 scratch U-Net | CUDAExecutionProvider | 0.0073 | 3 |
| B0 scratch U-Net | CPUExecutionProvider | 0.0079 | 2 |
| E1 ResNet34 U-Net | CUDAExecutionProvider | 0.0235 | 11 |
| E1 ResNet34 U-Net | CPUExecutionProvider | 0.0320 | 8 |
| M1 MobileNetV2 U-Net | CUDAExecutionProvider | 0.0553 | 11 |
| M1 MobileNetV2 U-Net | CPUExecutionProvider | 0.0262 | 15 |

부호 비교의 전체 화소 수는 20×288×512 = 2,949,120. 부호 기준은 로짓 0(확률 0.5)이며, 실행별로 고른 τ에서의 일치는 따로 재지 않았다.

## 읽는 법과 한계

- 파라미터가 가장 적은 M1이 PyTorch에서는 B0보다 느렸고 ONNX Runtime에서는 빨랐다. 파라미터 수로 지연을 예측할 수 없다는 관측이며 원인은 분석하지 않았다.
- 노트북 GPU라 전원·온도 상태에 따라 값이 흔들린다. 세션 1회 측정이다.
- 측정 도중 알게 된 것: onnxruntime-gpu 1.32.0은 CUDA 13용이라 torch cu128 환경에서 CUDA 실행이 CPU로 넘어갔다. 1.23.2로 낮춰 다시 쟀다.
- NPU에서는 실행하지 않았다 (`docs/npu_notes.md`).
