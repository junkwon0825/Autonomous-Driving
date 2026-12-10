# Lane Detection Benchmark — 차선 분할을 표준 벤치마크로 다시 검증

학부 Kaggle *Lane Segmentation Challenge* 모델을 **TuSimple 공식 지표**로 다시 평가하고, 무엇이 성능을 바꾸는지 **한 번에 한 항목씩** 비교했다. 계획 [docs/PLAN.md](docs/PLAN.md), 결론 [docs/conclusions.md](docs/conclusions.md), 실험 기록 [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

수치 등급: **MEASURED**(이 저장소에서 실행) · **RECORDED**(기존 기록) · **EXTERNAL**(원문을 확인한 외부 수치) · **PLANNED**(안 함). 아래 TuSimple 지표는 로컬에서 공식 스크립트로 계산한 값이며 **리더보드 제출이 아니다.**

## 1. 문제

도로 영상에서 차선 화소를 분할하고, 후처리로 차선 좌표를 뽑아 TuSimple 지표(Accuracy, FP, FN)로 채점한다.

출처: `junkwon0825/Autonomous-Driving`의 `lane-segmentation/` (커밋 `c2df282` 기준 복사, 원 저장소는 수정하지 않음). 기존 기록(RECORDED): Kaggle Public 0.75676 / Private 0.75864.

## 2. 데이터 정체

Kaggle 대회 데이터는 TuSimple이다 (MEASURED, [docs/dataset_identity.md](docs/dataset_identity.md)).
- 학습 3,626장의 파일 이름이 TuSimple 라벨과 일치. 공식 라벨을 굵기 18 px로 그리면 대회 마스크와 평균 Dice 0.9668.
- 대회 test 2,782장은 TuSimple test와 1:1 대응.

| 용도 | 데이터 | 장수 |
|---|---|---:|
| 학습 | 0313 + 0601 | 3,268 |
| 선택 (early stopping·임계값·후처리) | 0531 | 358 |
| 보고 | TuSimple test | 2,782 |

누수 점검(`results/leakage_check.json`): 선택 0531의 7장이 test와 바이트 동일해 7장을 뺀 값도 함께 계산했다. test 0601 819장은 모두 학습 0601 클립과 10초 이내(811장은 3초 이내)라 같은 주행에 대한 평가다.

## 3. 방법

- 모델: scratch U-Net(기준, 776만 파라미터), smp U-Net + ResNet34/MobileNetV2(ImageNet).
- 학습: AdamW 1e-3, batch 2, 최대 15 epoch, patience 4, 증강 없음, 입력 288×512.
- 후처리: 이진화 → 행 단위 군집 → 차선 연결 → 다항식. 108조합을 0531에서 F1 기준으로 선택.
- 판정 규칙은 첫 실행 전에 [docs/preregistration.md](docs/preregistration.md)에 고정: 0531 mean Dice가 기준보다 **+0.010 이상**이고 부트스트랩 95% CI 하한 > 0일 때만 "효과 있음". test는 실행당 한 번.

## 4. 결과 (MEASURED)

### 4.1 한 항목씩 바꾼 비교 (seed 42, 단일 실행)

| ID | 변경 | 0531 Δ Dice | 판정 | test Dice | Acc | FP | FN |
|---|---|---:|---|---:|---:|---:|---:|
| B0 | 기준 | — | — | 0.7866 | 0.9417 | 0.0890 | 0.0757 |
| E1 | ResNet34 U-Net, ImageNet (여러 요소 동시 교체) | −0.0011 | 차이 불명 | 0.7843 | 0.9453 | 0.0828 | 0.0671 |
| L1 | 손실 BCE+Dice | +0.0075 | 차이 불명 | 0.7851 | 0.9371 | 0.0838 | 0.0954 |
| L2 | 손실 Focal+Dice | +0.0072 | 차이 불명 | 0.7745 | 0.9356 | 0.0878 | 0.0977 |
| S1 | 입력 360×640 | −0.0034 | 차이 불명 | 0.7845 | 0.9439 | 0.0966 | 0.0743 |
| T1 | 좌우 반전 TTA | −0.0046 | 차이 불명 | 0.7822 | 0.9349 | 0.0990 | 0.0954 |

**효과 기준을 넘은 변경은 하나도 없었다.** 그래서 조합 실험(C1)은 하지 않았다. 전체 표·CI: [results/ablation.md](results/ablation.md), 그림: `results/figures/`.

### 4.2 seed 3개 (42, 7, 2026) 평균 ± 표준편차

| ID | 0531 Dice | test Dice | Acc | FP | FN |
|---|---:|---:|---:|---:|---:|
| B0 | 0.7674 ± 0.0055 | 0.7846 ± 0.0042 | 0.9438 ± 0.0018 | 0.0852 ± 0.0084 | 0.0729 ± 0.0039 |
| E1 | 0.7646 ± 0.0021 | 0.7835 ± 0.0009 | 0.9456 ± 0.0009 | 0.0827 ± 0.0076 | 0.0653 ± 0.0030 |
| L1 | 0.7722 ± 0.0039 | 0.7800 ± 0.0061 | 0.9386 ± 0.0013 | 0.0860 ± 0.0056 | 0.0916 ± 0.0043 |
| T1 | 0.7687 ± 0.0047 | 0.7860 ± 0.0043 | 0.9384 ± 0.0037 | 0.0925 ± 0.0056 | 0.0865 ± 0.0118 |

규칙상 선택된 설정은 0531이 가장 높은 L1이지만, **test에서는 L1의 Dice 평균이 네 설정 중 가장 낮고 FN이 B0·E1보다 높다.** L1을 "최고 성능"이라고 말할 수 없다.

### 4.3 기존 baseline과 논문

- 기존 Kaggle 체크포인트(단일 실행): test Dice 0.7613 (사전 고정 τ 0.35) / 0.7609 (0601에서 고른 τ 0.30), Acc 0.9335 / FP 0.1081 / FN 0.1068. 학습 데이터·epoch·선택 split이 새 B0와 달라 원인을 나눌 수 없다.
- 논문 수치(EXTERNAL, Acc 93.02–96.64%)와의 비교표: [results/tusimple_comparison.md](results/tusimple_comparison.md). 조건이 맞지 않는 참고용이다.

### 4.4 배포 ([results/deploy.md](results/deploy.md))

단일 실행. RTX 4060 Laptop, batch 1, 288×512, 모델 forward만(후처리 제외).

| 모델 | PyTorch FP32 ms | ONNX Runtime ms | test Dice (seed 42) |
|---|---:|---:|---:|
| B0 | 7.87 | 7.37 | 0.7866 |
| E1 | 7.75 | 6.08 | 0.7843 |
| M1 | 9.14 | 5.12 | 0.7861 |

NPU에서는 실행하지 않았다. 검토 메모: [docs/npu_notes.md](docs/npu_notes.md).

### 4.5 CARLA (3클래스, 단일 실행)

val DiceMulti 0.9238 (배경 포함), 차선 두 클래스 평균 0.8865. **주행 한 번의 데이터이고 val 129장 중 101장이 학습 프레임 5프레임 이내**라 일반화 성능이 아니다. 노트북: [notebooks/carla_lane.ipynb](notebooks/carla_lane.ipynb) (공개·제출하지 않음).

### 4.6 CULane

TuSimple로만 학습한 B0·E1을 CULane test 34,680장에 **추가 학습 없이** 평가했다. 규칙은 결과를 보기 전에 [docs/culane_preregistration.md](docs/culane_preregistration.md)에 고정. F1은 **비공식 Python 재구현**이라 논문 수치와 직접 비교하지 않는다.

| 모델 (seed 3개) | 전체 F1 | Precision | Recall | normal F1 | night F1 |
|---|---:|---:|---:|---:|---:|
| B0 | 0.1547 ± 0.0333 | 0.3295 ± 0.0378 | 0.1035 ± 0.0302 | 0.3016 ± 0.0532 | 0.0023 ± 0.0014 |
| E1 | 0.0886 ± 0.0252 | 0.1945 ± 0.0610 | 0.0575 ± 0.0162 | 0.1869 ± 0.0410 | 0.0016 ± 0.0008 |

**두 모델 모두 CULane에서는 대부분의 차선을 놓쳤다.** 사전 등록 규칙상 「E1이 낮음」이지만 E1 최고와 B0 최저의 간격은 0.0063이다. 범주별 표 [results/culane/summary.md](results/culane/summary.md), 해석과 점검 [docs/culane_results.md](docs/culane_results.md).

## 5. 실패 분석

0531에서 Dice 하위 36장을 모델 이름·점수를 가리고 태깅 (seed 42 단일 실행, **AI 시각 판정, 사람 검토 필요**, 복수 태그).

| 태그 | B0 | L1 |
|---|---:|---:|
| 먼 차선 | 26 | 24 |
| 바랜 노면 | 20 | 20 |
| 가림 | 20 | 21 |
| 라벨 차이 | 24 | 22 |
| 기타 | 2 | 4 |

두 모델의 하위 36장 중 24장이 겹친다.

## 6. 한계

- 선택 split이 358장, 하루치다. 부트스트랩 CI는 학습 seed와 장면 변동을 반영하지 않는다.
- seed 반복은 B0·E1·L1·T1만 했다(T1 seed 7·2026은 test 개봉 후 규칙대로 늦게 실행). 나머지는 단일 실행이다.
- 후처리 값 일부가 격자 끝에서 선택됐다.
- M1은 best epoch가 상한(15)과 같아 수렴 전에 멈췄을 수 있다.
- E1은 구조·사전학습·정규화를 함께 바꾼 비교다. 사전학습만 분리한 E0 비교는 0531에서만 했고 차이 불명이다.
- 모든 지연 측정은 노트북 GPU 한 대, 한 번의 세션이다.
- CULane F1은 공식 C++ 도구로 확인하지 않았다.

## 7. 재현

데이터(`data/`)와 체크포인트(`experiments/`)는 저장소에 없다. Windows, Python 3.12 기준이며 아래는 Git Bash 문법이다.

주의: `check_identity.py`, `make_gt_masks.py`, `check_leakage.py`, `summarize.py`, `deploy.py`는 옵션(`--help` 포함)을 보지 않고 바로 실행해 결과 파일을 다시 쓴다.

```bash
python3.12 -m venv .venv   # Python 3.12 실행 파일 경로를 쓴다
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pip install -e .
.venv/Scripts/python.exe -m pytest tests -q

# 준비: data/raw/lanesegmentationchallenge/ (대회 데이터), data/tusimple/ (공식 라벨 JSON, scripts/download_tusimple_labels.ps1)
PY=.venv/Scripts/python.exe
$PY scripts/check_identity.py
$PY scripts/make_gt_masks.py
$PY scripts/make_splits.py
$PY scripts/check_leakage.py

# 실험 하나: 학습 → 0531에서 선택 → (선택 파일을 커밋한 뒤) test 1회
$PY scripts/run.py train  --config configs/phase2/B0.yaml
$PY scripts/run.py select --config configs/phase2/B0.yaml
$PY scripts/run.py test   --config configs/phase2/B0.yaml
# seed 반복은 --seed 7, --seed 2026

$PY scripts/decide.py compose      # 효과 판정
$PY scripts/decide.py finalize     # 선택 설정·반복 대상
$PY scripts/summarize.py           # 표·그림
$PY scripts/deploy.py              # ONNX·지연 (GPU가 비어 있을 때)
$PY scripts/run_carla.py           # CARLA
$PY scripts/make_carla_notebook.py # CARLA 노트북 생성·실행
$PY scripts/run.py train --config configs/phase2/E0.yaml   # E0 (0531 비교만)
$PY scripts/failure_overlays.py make    # 블라인드 overlay (태그 작성 후 count)
# Phase 4 CULane (data/culane/ 에 test 아카이브 3개와 w16 test 마스크)
$PY scripts/check_culane_data.py
$PY scripts/predict_culane.py --run B0_s42 --mode P   # B0·E1 × seed 42·7·2026, 민감도는 B0_s42 --mode S
$PY scripts/evaluate_culane.py --gt-root data/culane --pred-root experiments/culane_pred/B0_s42_P --output results/culane/B0_s42_P_eval.json
$PY scripts/aggregate_culane.py --eval results/culane/B0_s42_P_eval.json --pred-dir experiments/culane_pred/B0_s42_P --output results/culane/B0_s42_P.json
PYTHONIOENCODING=utf-8 $PY scripts/summarize_culane.py
# Phase 1 baseline: configs/phase2/baseline_kaggle.yaml 로 select -> test, test --fixed-tau 0.35
```

`test`는 결과 파일이 이미 있으면 다시 돌지 않는다. 처음부터 재현하려면 새 clone에서 `results/runs/`를 비우고 시작한다.

## 구조

```
src/lane_segmentation/   data·model·train(baseline), tusimple(라벨·후처리), experiment·evaluation(Phase 2), carla, culane
scripts/  configs/  tests/  notebooks/  docs/  results/        data/ · experiments/ 는 git 제외
third_party/tusimple/    공식 평가 스크립트
```
