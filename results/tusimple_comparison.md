# TuSimple test 비교표

> 2026-12-08. 우리 수치는 **로컬에서 공식 스크립트(`lane_py3.py`)로 계산한 값이며 리더보드 제출이 아니다**.
> 논문 수치는 PDF 본문을 직접 열어 확인한 것만 적었다(EXTERNAL). 학습 데이터·백본·입력 크기·후처리가 모두 달라 **조건을 맞춘 비교가 아니다**.

## 우리 모델 (MEASURED)

| 모델 | 학습 / 선택 | Acc | FP | FN | F1 (파생) | mean Dice | 원본 파일 |
|---|---|---:|---:|---:|---:|---:|---|
| baseline: scratch U-Net, BCE, 288×512 (기존 Kaggle 체크포인트) | 0313+0531 / 0601, 단일 실행 | 0.9335 | 0.1081 | 0.1068 | 0.8925 | 0.7609 (τ 0.30) | `results/tusimple/baseline_test_eval.json` |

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
