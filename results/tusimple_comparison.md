# TuSimple test 비교표

> 2026-12-08. 우리 수치는 **로컬에서 공식 스크립트(`lane_py3.py`)로 계산한 값이며 리더보드 제출이 아니다**.
> 논문 수치는 PDF 본문을 직접 열어 확인한 것만 적었다(EXTERNAL). 학습 데이터·백본·입력 크기·후처리가 모두 달라 **조건을 맞춘 비교가 아니다**.

## 우리 모델 (MEASURED)

| 모델 | 학습 / 선택 | Acc | FP | FN | F1 (파생) | mean Dice | 원본 파일 |
|---|---|---:|---:|---:|---:|---:|---|
| baseline: scratch U-Net, BCE, 288×512 (기존 Kaggle 체크포인트) | 0313+0531 / 0601, 단일 실행 | 0.9335 | 0.1081 | 0.1068 | 0.8925 | 0.7609 (τ 0.30) | `results/tusimple/baseline_test_eval.json` |
| B0: scratch U-Net, BCE, 288×512 | 0313+0601 / 0531, seed 3개 평균±표준편차 | 0.9438 ± 0.0018 | 0.0852 ± 0.0084 | 0.0729 ± 0.0039 | 0.9209 ± 0.0037 | 0.7846 ± 0.0042 | `results/ablation_groups.json` |
| E1: ResNet34 U-Net (ImageNet) | 같음, seed 3개 | 0.9456 ± 0.0009 | 0.0827 ± 0.0076 | 0.0653 ± 0.0030 | 0.9259 ± 0.0028 | 0.7835 ± 0.0009 | `results/ablation_groups.json` |
| L1: scratch U-Net, BCE+Dice | 같음, seed 3개 | 0.9386 ± 0.0013 | 0.0860 ± 0.0056 | 0.0916 ± 0.0043 | 0.9112 ± 0.0041 | 0.7800 ± 0.0061 | `results/ablation_groups.json` |
| M1: MobileNetV2 U-Net (ImageNet) | 같음, 단일 실행 | 0.9472 | 0.0803 | 0.0712 | 0.9242 | 0.7861 | `results/ablation_groups.json` |

- B0·E1·L1·M1의 τ·후처리는 실행마다 0531에서 선택했다(`results/ablation.md`). baseline 행과 새 행은 학습 데이터·epoch·선택 split이 달라 한 변수 비교가 아니다.
- 아래는 baseline 행 설명이다.
- 후처리(0601에서 F1 기준 선택): τ 0.3, gate 60, min_points 8, band 1. gate·min_points·band 세 값이 격자 끝에서 선택됐다(격자 밖에 더 나은 값이 있을 수 있음, test를 본 뒤에는 넓히지 않음).
- F1 = 2PR/(P+R), P = 1 − FP, R = 1 − FN. 공식 스크립트 출력이 아니라 파생값이며, 다른 논문의 F1 정의와 같다고 가정하면 안 된다.
- run_time: 평균 46.8 ms, p95 51.4 ms, 200 ms 초과 0장 (이미지 열기~후처리 완료, RTX 4060 Laptop, batch 1). 공식 200 ms 규칙 적용.
- 이 baseline은 0531로 학습했고, test 2,782장 중 7장이 0531 학습 이미지와 바이트 동일하다. 7장을 뺀 2,775장: Acc 0.9335, FP 0.1084, FN 0.1071.

## 논문 수치 (EXTERNAL, TuSimple test)

| 방법 | Acc (%) | FP | FN | 확인한 위치 |
|---|---:|---:|---:|---|
| ENet | 93.02 | 0.0886 | 0.0734 | SAD 논문 Table 2 |
| LaneNet | 96.38 | 0.0780 | 0.0244 | SAD 논문 Table 2, LaneNet 논문(96.4 / 0.0780 / 0.0244) |
| EL-GAN | 96.39 | 0.0412 | 0.0336 | SAD 논문 Table 2 |
| SCNN | 96.53 | 0.0617 | 0.0180 | SAD 논문 Table 2, SCNN 논문 초록(Acc 96.53) |
| ENet-SAD | 96.64 | 0.0602 | 0.0205 | SAD 논문 Table 2, 저자 저장소 README |
| UFLD ResNet-18 | 95.87 | 미확인 | 미확인 | UFLD 논문 Table 5 |
| UFLD ResNet-34 | 96.06 | 미확인 | 미확인 | UFLD 논문 Table 5 |

출처:
- SAD: https://arxiv.org/abs/1908.00821 · 저장소 https://github.com/cardwing/Codes-for-Lane-Detection
- SCNN: https://arxiv.org/abs/1712.06080
- LaneNet: https://arxiv.org/abs/1802.05591
- UFLD: https://arxiv.org/abs/2004.11757
