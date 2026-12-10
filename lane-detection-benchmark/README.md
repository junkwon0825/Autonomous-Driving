# Lane Detection Benchmark — 차선 분할을 표준 벤치마크로 다시 검증

학부 Kaggle 차선 분할 모델을 TuSimple 공식 지표로 다시 평가했다. 한 번에 한 항목씩 바꾼 비교에서 **사전에 정한 효과 기준을 넘은 변경은 없었고**, TuSimple로만 학습한 모델은 CULane에서 **대부분의 차선을 놓쳤다**.

- 과정: [docs/JOURNEY.md](docs/JOURNEY.md) · 수치별 근거: [docs/EVIDENCE.md](docs/EVIDENCE.md) · 해석: [docs/conclusions.md](docs/conclusions.md) · 실험 기록: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md)
- 발표 자료(34장, 학부 과제 + 고도화): [docs/deck/lane_segmentation_deck.pdf](docs/deck/lane_segmentation_deck.pdf)
- 수치 등급: **MEASURED**(이 저장소에서 실행) · **RECORDED**(기존 기록) · **EXTERNAL**(외부 문헌) · **PLANNED**(안 함). 표시가 없으면 MEASURED다.
- TuSimple 지표는 로컬에서 공식 스크립트로 계산했다. **리더보드 제출이 아니다.**

## 1. 문제와 데이터

도로 영상에서 차선 화소를 분할하고, 후처리로 차선 좌표를 뽑아 채점한다. 출발점은 `lane-segmentation/`(커밋 `c2df282`)의 코드이고 기존 Kaggle 점수는 Public 0.75676 / Private 0.75864다(RECORDED).

Kaggle 대회 데이터는 TuSimple이었다([docs/dataset_identity.md](docs/dataset_identity.md)).

- 학습 3,626장의 파일 이름이 TuSimple 라벨과 일치하고, 공식 라벨을 굵기 18 px로 그리면 대회 마스크와 평균 Dice 0.9668이다.
- 대회 test 2,782장은 TuSimple test와 1:1로 대응한다.

| 용도 | 데이터 | 장수 |
|---|---|---:|
| 학습 | 0313 + 0601 | 3,268 |
| 선택 (early stopping·임계값·후처리) | 0531 | 358 |
| 보고 | TuSimple test | 2,782 |

방법: scratch U-Net(기준)과 smp U-Net(ResNet34·MobileNetV2, ImageNet), AdamW 1e-3, batch 2, 최대 15 epoch, 증강 없음, 입력 288×512. 후처리(이진화 → 행 단위 군집 → 차선 연결 → 다항식)는 0531에서 F1로 골랐다. 판정 규칙은 첫 실행 전에 [docs/preregistration.md](docs/preregistration.md)에 고정했다.

## 2. 핵심 결과

### 2.1 TuSimple 공식 지표 (test 2,782장)

| 모델 | 반복 | Acc | FP | FN | test Dice |
|---|---|---:|---:|---:|---:|
| 기존 Kaggle 체크포인트 | 단일 | 0.9335 | 0.1081 | 0.1068 | 0.7609 |
| B0 scratch U-Net | seed 3개 | 0.9438 ± 0.0018 | 0.0852 ± 0.0084 | 0.0729 ± 0.0039 | 0.7846 ± 0.0042 |
| E1 ResNet34 U-Net | seed 3개 | 0.9456 ± 0.0009 | 0.0827 ± 0.0076 | 0.0653 ± 0.0030 | 0.7835 ± 0.0009 |
| L1 BCE+Dice 손실 | seed 3개 | 0.9386 ± 0.0013 | 0.0860 ± 0.0056 | 0.0916 ± 0.0043 | 0.7800 ± 0.0061 |
| T1 좌우 반전 TTA | seed 3개 | 0.9384 ± 0.0037 | 0.0925 ± 0.0056 | 0.0865 ± 0.0118 | 0.7860 ± 0.0043 |
| M1 MobileNetV2 U-Net | 단일 | 0.9472 | 0.0803 | 0.0712 | 0.7861 |

- 기존 체크포인트는 학습 데이터·epoch·선택 split이 B0와 달라 차이의 원인을 나눌 수 없다. 사전 고정 τ 0.35에서의 test Dice는 0.7613이다.
- 논문 수치(Acc 93.02–96.64%, EXTERNAL)는 조건이 맞지 않는 참고용이다: [results/tusimple_comparison.md](results/tusimple_comparison.md).

### 2.2 한 항목씩 바꾼 비교 (seed 42, 단일 실행)

「효과 있음」 = 0531 mean Dice가 B0보다 +0.010 이상이고 부트스트랩 95% CI 하한 > 0.

| ID | 변경 | 0531 Δ Dice | 판정 | test Dice | Acc | FP | FN |
|---|---|---:|---|---:|---:|---:|---:|
| B0 | 기준 | — | — | 0.7866 | 0.9417 | 0.0890 | 0.0757 |
| E1 | ResNet34 U-Net, ImageNet (여러 요소 동시 교체) | −0.0011 | 차이 불명 | 0.7843 | 0.9453 | 0.0828 | 0.0671 |
| L1 | 손실 BCE+Dice | +0.0075 | 차이 불명 | 0.7851 | 0.9371 | 0.0838 | 0.0954 |
| L2 | 손실 Focal+Dice | +0.0072 | 차이 불명 | 0.7745 | 0.9356 | 0.0878 | 0.0977 |
| S1 | 입력 360×640 | −0.0034 | 차이 불명 | 0.7845 | 0.9439 | 0.0966 | 0.0743 |
| T1 | 좌우 반전 TTA | −0.0046 | 차이 불명 | 0.7822 | 0.9349 | 0.0990 | 0.0954 |

- 다섯 변경 모두 「차이 불명」이라 조합 실험(C1)은 하지 않았다.
- 규칙상 선택된 설정은 0531이 가장 높은 L1이다. 그러나 seed 3개 평균으로 보면 **L1의 test Dice는 B0·E1·T1보다 낮고 FN은 B0·E1보다 높다.** L1을 「가장 좋은 모델」이라고 하지 않는다.
- 날짜 폴더별로 다시 집계하면(사후 분석) L1의 Dice 우위는 test 0531 폴더에서만 보인다(+0.0053, 0601에서는 −0.0192): [docs/posthoc_by_folder.md](docs/posthoc_by_folder.md).
- 전체 표·CI: [results/ablation.md](results/ablation.md), 그림: `results/figures/`.

### 2.3 CULane zero-shot (test 34,680장, 추가 학습 없음, seed 3개)

규칙은 결과 전에 [docs/culane_preregistration.md](docs/culane_preregistration.md)에 고정했다. F1은 **비공식 Python 재구현**이라 논문 수치와 직접 비교하지 않는다.

| 범주 | 장수 | B0 F1 | E1 F1 |
|---|---:|---:|---:|
| **전체** | 34,680 | **0.1547 ± 0.0333** | **0.0886 ± 0.0252** |
| normal | 9,621 | 0.3016 ± 0.0532 | 0.1869 ± 0.0410 |
| arrow | 890 | 0.2006 ± 0.0562 | 0.1055 ± 0.0352 |
| curve | 422 | 0.1990 ± 0.0366 | 0.1087 ± 0.0375 |
| crowded | 8,113 | 0.1033 ± 0.0303 | 0.0548 ± 0.0231 |
| dazzle_light | 486 | 0.0846 ± 0.0286 | 0.0285 ± 0.0235 |
| no_line | 4,067 | 0.0615 ± 0.0234 | 0.0291 ± 0.0132 |
| shadow | 930 | 0.0337 ± 0.0129 | 0.0230 ± 0.0116 |
| night | 7,029 | 0.0023 ± 0.0014 | 0.0016 ± 0.0008 |
| crossroad (FP 개수) | 3,122 | 1184 | 1899 |

- 전체 Recall은 B0 0.1035, E1 0.0575다(Precision 0.3295 / 0.1945). 놓침이 지배적이다.
- 사전 등록 판정: 전체 F1에서 E1의 seed 3개가 모두 B0보다 낮아 「E1이 낮음」. 다만 E1 최고와 B0 최저의 간격은 0.0062이다.
- H1(기술 통계, 성과로 주장하지 않음): F1 최하위 4개 범주가 {night, no_line, shadow, dazzle_light}와 겹친 수는 B0 4개, E1 4개다.
- 해석과 점검: [docs/culane_results.md](docs/culane_results.md).

### 2.4 배포 (단일 실행, RTX 4060 Laptop, batch 1, 288×512, 모델 forward만)

| 모델 | 파라미터 | ONNX MB | PyTorch FP32 ms | FP16 autocast ms | ONNX Runtime ms | test Dice (seed 42) |
|---|---:|---:|---:|---:|---:|---:|
| B0 | 7,763,041 | 31.1 | 7.87 | 5.47 | 7.37 | 0.7866 |
| E1 | 24,436,369 | 97.7 | 7.75 | 8.53 | 6.08 | 0.7843 |
| M1 | 6,628,945 | 26.5 | 9.14 | 12.16 | 5.12 | 0.7861 |

런타임에 따라 속도 순서가 바뀌었다. NPU에서는 실행하지 않았다([docs/npu_notes.md](docs/npu_notes.md)). 상세: [results/deploy.md](results/deploy.md).

## 3. 그 밖의 결과

- **CARLA 3클래스 (단일 실행):** val DiceMulti 0.9238(배경 포함), 차선 두 클래스 평균 0.8865. 주행 한 번의 데이터이고 val 129장 중 101장이 학습 프레임 5프레임 이내라 일반화 성능이 아니다. 노트북 [notebooks/carla_lane.ipynb](notebooks/carla_lane.ipynb) (Kaggle 공개·제출 안 함).
- **실패 유형 (0531 Dice 하위 36장, seed 42, AI 시각 판정·사람 검토 전, 복수 태그):**

| 태그 | B0 | L1 |
|---|---:|---:|
| 먼 차선 | 26 | 24 |
| 바랜 노면 | 20 | 20 |
| 가림 | 20 | 21 |
| 라벨 차이 | 24 | 22 |
| 기타 | 2 | 4 |

## 4. 검증

- **사전 등록·test 1회:** 선택 파일을 커밋한 뒤에만 test가 실행된다. 개봉 전에 별도 점검을 했다([docs/pre_unseal_check.md](docs/pre_unseal_check.md)).
- **V1 예측 경로 재현:** CULane 예측 코드(전처리·추론·임계값)를 TuSimple test에 그대로 적용했다. 기존 B0 seed 42 값과의 차이는 |ΔAcc| 0.000004, |ΔFP| 0.00009, |ΔFN| 0.00000 → 「일치」. CULane 전용 처리(위쪽 검은 띠 패딩과 그 잘라내기, 좌표 역변환, 고정 h_samples)는 크기가 달라 이 검사에 들어가지 않는다([results/verification/tusimple_e2e.json](results/verification/tusimple_e2e.json)).
- **V2 F1 교차 확인:** 같은 예측(B0 seed 42)을 CLRNet의 Python 구현으로도 채점했다. 범주별·전체 |ΔF1| 최대 0.0013 → 「일치」. 공식 C++ 도구와의 대조는 아니다([results/verification/culane_metric_crosscheck.md](results/verification/culane_metric_crosscheck.md)).
- **문서 수치 대조:** `python scripts/verify_claims.py`가 이 README와 덱 요약의 수치를 결과 파일에서 다시 읽어 비교한다. JOURNEY·결론 문서의 수치와, 항목으로 등록하지 않은 쉼표 없는 정수는 대조 범위 밖이다.

## 5. 한계

- CULane F1은 비공식 재구현이다. 공식 C++ 도구를 쓰지 않았다.
- TuSimple test 0601 폴더는 학습에 쓴 0601 주행과 시간상 인접하다(819장 모두 10초 이내). 새 주행에 대한 일반화 값이 아니다.
- CARLA 검증 프레임은 학습 프레임과 인접하다.
- 실패 유형 태그는 AI 판정이며 사람이 검토하지 않았다.
- CULane으로 미세조정하지 않았다(zero-shot만).
- seed는 3개뿐이고, L2·S1·M1·E0는 단일 실행이다. T1 seed 7·2026은 test 개봉 후 규칙대로 늦게 실행했다.
- 선택 split이 358장, 하루치다. 부트스트랩 CI는 seed·장면 변동을 반영하지 않는다.
- 후처리 값 일부가 격자 끝에서 선택됐다. M1은 best epoch가 상한과 같아 수렴 전일 수 있다.
- E1은 구조·사전학습·정규화를 함께 바꾼 비교다. 사전학습만 분리한 E0 비교는 0531에서만 했고 차이 불명이다.
- 지연은 노트북 GPU 한 대, 한 번의 세션 값이다.

## 6. 재현

데이터(`data/`)와 체크포인트(`experiments/`)는 저장소에 없다. Windows, Python 3.12, 아래는 Git Bash 문법이다.

주의: `check_identity.py`, `make_gt_masks.py`, `check_leakage.py`, `summarize.py`, `summarize_culane.py`, `check_culane_data.py`, `posthoc_by_folder.py`, `deploy.py`, `run_carla.py`, `make_carla_notebook.py`, `verify_e2e_tusimple.py`, `verify_culane_metric.py`는 옵션(`--help` 포함)을 보지 않고 바로 실행한다. 대부분 결과 파일을 다시 쓴다.

```bash
# 환경
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pip install -e .
PY=.venv/Scripts/python.exe
$PY -m pytest -q
$PY scripts/verify_claims.py          # 결과 파일만 읽음 (GPU·데이터 불필요)

# 데이터 준비
#  - Kaggle lanesegmentationchallenge ZIP -> data/lanesegmentationchallenge.zip (대회 규칙 동의 후 직접 받기)
#  - TuSimple 라벨 JSON -> data/tusimple/
$PY -m lane_segmentation.prepare_data --archive data/lanesegmentationchallenge.zip \
    --data-root data/raw/lanesegmentationchallenge --processed-root data/processed --seed 42
powershell -File scripts/download_tusimple_labels.ps1

# Phase 1: 동일성·정답 마스크·분할·누수 점검, 기존 모델 평가
$PY scripts/check_identity.py
$PY scripts/make_gt_masks.py
$PY scripts/make_splits.py
$PY scripts/check_leakage.py
#  기존 Kaggle 체크포인트: configs/phase2/baseline_kaggle.yaml 로 run.py select -> test, test --fixed-tau 0.35

# Phase 2: 실험 하나 = 학습 -> 0531 선택 -> (선택 파일 커밋) -> test 1회
$PY scripts/run.py train  --config configs/phase2/B0.yaml      # E1·L1·L2·S1·T1·M1, seed 반복은 --seed 7 / 2026
$PY scripts/run.py select --config configs/phase2/B0.yaml
$PY scripts/run.py test   --config configs/phase2/B0.yaml
$PY scripts/decide.py compose
$PY scripts/decide.py finalize
$PY scripts/summarize.py
$PY scripts/posthoc_by_folder.py                                # 사후 분석
$PY scripts/failure_overlays.py make                            # 태그 작성 후 count
$PY scripts/run.py train --config configs/phase2/E0.yaml        # E0 (0531 비교만)

# Phase 3: CARLA (Kaggle thomasfermi 데이터 -> data/carla/raw/)
$PY scripts/run_carla.py
$PY scripts/make_carla_notebook.py

# Phase 4: CULane (data/culane/ 에 test 아카이브 3개, list/, laneseg_label_w16_test/)
$PY scripts/check_culane_data.py
$PY scripts/predict_culane.py --run B0_s42 --mode P            # B0·E1 × seed 42·7·2026, 민감도는 B0_s42 --mode S
$PY scripts/evaluate_culane.py --gt-root data/culane --pred-root experiments/culane_pred/B0_s42_P --output results/culane/B0_s42_P_eval.json
$PY scripts/aggregate_culane.py --eval results/culane/B0_s42_P_eval.json --pred-dir experiments/culane_pred/B0_s42_P --output results/culane/B0_s42_P.json
PYTHONIOENCODING=utf-8 $PY scripts/summarize_culane.py

# Phase 5: 배포 (GPU가 비어 있을 때)
$PY scripts/deploy.py

# 마무리 검증
PYTHONIOENCODING=utf-8 $PY scripts/verify_e2e_tusimple.py       # V1 (GPU)
PYTHONIOENCODING=utf-8 $PY scripts/verify_culane_metric.py      # V2 (CPU)
```

`run.py test`는 결과 파일이 있으면 다시 돌지 않는다. 처음부터 재현하려면 새 clone에서 `results/runs/`를 비우고 시작한다.

## 7. 저장소 지도

```
src/lane_segmentation/   data·model·train(기존), tusimple(라벨·후처리), experiment·evaluation(Phase 2), carla, culane
scripts/                 실행 스크립트, diag_culane/ (CULane 점검)
configs/  tests/  notebooks/
results/                 runs/(실행별), culane/, verification/, claims.json, 표·그림
docs/                    JOURNEY, EVIDENCE, 결론, 사전 등록, 결과 문서, process/(지시서·보고·진행 기록)
third_party/             tusimple/(공식 평가 스크립트), culane_metric/(CLRNet, Apache-2.0)
data/ · experiments/     git 제외
```
