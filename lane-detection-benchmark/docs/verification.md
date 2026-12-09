# 독립 검증 보고 (문서 수치·주장 ↔ 원본 결과 파일)

> 작성 2026-12-09, verifier. 검증 대상 작업에는 참여하지 않았다. 원본 `results/` 파일을 CPU에서 다시 읽고 다시 계산했다. 재계산 스크립트는 저장소 밖 scratchpad(`recompute.py`, `grid_onnx.py`)에 있다.
> 대상: `README.md`, `docs/DECK_SUMMARY.md`, `docs/conclusions.md`, `results/tusimple_comparison.md`, `results/deploy.md`, `docs/EXPERIMENTS.md`, `docs/npu_notes.md`(수치 부분).
> 표기: 일치 / 불일치 / 근거 없음(원본 파일에서 확인할 수 없음).

## 0. 검증 중 사고 (반드시 읽을 것)

README 재현 명령의 인자를 확인하려고 `--help`를 붙여 스크립트를 실행했다. 그런데 `summarize.py`, `deploy.py`, `check_identity.py`, `make_gt_masks.py`, `check_leakage.py`는 argparse가 없어 `--help`를 무시하고 **실제로 실행됐다**(2026-12-09 00:45–00:47). 영향은 다음과 같다.

| 다시 쓰인 파일 | 확인 결과 |
|---|---|
| `results/ablation.csv`, `ablation.md`, `ablation_groups.json`, `figures/ablation_test.png`, `figures/val_dice_curves.png` (summarize) | `git diff` 비어 있음. HEAD와 바이트 동일 |
| `results/dataset_identity_overlay.json`, `dataset_identity_per_image.csv` (check_identity) | HEAD와 바이트 동일 |
| `results/gt_masks.json`, `data/tusimple/{test_masks,sel0531_masks,sel0601_masks}/*.png` (make_gt_masks) | `gt_masks.json`은 HEAD와 동일. test 마스크 2,782장의 digest가 `results/test_data_hashes.json` 값(`fe9f7123…`)과 일치. sel 마스크는 기록된 해시가 없어 바이트 비교는 못 했고, 전경 비율(`gt_masks.json`)은 같다 |
| `results/leakage_check.json` (check_leakage) | HEAD와 바이트 동일 |
| `experiments/onnx/B0_s42.onnx`, `E1_s42.onnx` (deploy, git 제외) | 다시 export됨. 크기는 이전과 같다(31,051,203 / 97,743,779 B). deploy.py는 B0·E1 GPU 지연 측정 도중 출력 파이프가 닫혀 멈췄다. `results/deploy.json`·`deploy.csv`는 다시 쓰이지 않았다(수정 시각 00:07 그대로) |

**결과 파일 내용은 바뀌지 않았다.** 다만 "새 추론 금지" 규칙과 달리 deploy.py가 GPU forward를 실행했다. README §7에 "아래 스크립트는 `--help`를 받지 않고 바로 실행된다"는 주의를 적는 것이 좋다.

## 1. 확인 방법

1. `results/runs/*/test.json`·`selection.json`에서 평균·표준편차(ddof=1)·범위를 다시 계산해 `ablation_groups.json`과 문서 표를 대조했다.
2. `third_party/tusimple/lane_py3.py`(원본 `lane.py`와의 차이는 ujson→json·print·예외 메시지뿐임을 diff로 확인, `lane.py` SHA-256이 README 기록과 일치)를 CLI로 실행해 `B0_s42`·`L1_s42`의 `test_pred.json`을 `data/tusimple/test_label.json`으로 다시 채점했다. run_time은 파일 값 그대로 썼고 최대값은 81.5 ms(B0)·66.7 ms(L1)라 200 ms 규칙은 걸리지 않는다.
3. `sel_per_image.csv`에서 이미지 단위 짝지은 부트스트랩(10,000회, `default_rng(0)`, 백분위 95%)을 다시 구현해 효과 판정을 재계산했다.
4. `test_per_image.csv`에서 seed별·폴더별 Δ, baseline 폴더 평균, Spearman 상관을 다시 계산했다.
5. `failures/tags.csv`·`key.csv`에서 태그 수를 다시 세고, `sel_per_image.csv`로 하위 36장 선정을 재현했다.
6. `deploy.json`, `carla/*.json`, `leakage_check.json`, `dataset_identity_overlay.json`, `culane_lists.json`, `postprocess_grid.json`, `done.json`, configs, ONNX 그래프(노드 수 확인용 `onnx.load`, 추론 없음)를 대조했다.

## 2. 확인한 항목 (일치)

### 2.1 공식 스크립트 재채점 (과제 2)

| 실행 | 재채점 Acc / FP / FN | test.json | 결과 |
|---|---|---|---|
| B0_s42 | 0.9417401620964643 / 0.08898873711957818 / 0.07566498921639118 | 같음 | 일치(전 자릿수) |
| L1_s42 | 0.9370699394063848 / 0.08384855020369043 / 0.09537502995446949 | 같음 | 일치(전 자릿수) |

F1 = 2PR/(P+R), P=1−FP, R=1−FN 파생식도 모든 실행의 test.json `f1`과 일치한다.

### 2.2 효과 판정 재계산 (과제 3, 0531, seed 42, B0_s42 대비)

| ID | Δ | 95% CI | 판정 | 문서 값 |
|---|---:|---|---|---|
| E1 | −0.0011 | [−0.0063, +0.0040] | 차이 불명 | 일치 |
| L1 | +0.0075 | [+0.0035, +0.0115] | 차이 불명 (Δ<0.010) | 일치 |
| L2 | +0.0072 | [+0.0027, +0.0119] | 차이 불명 | 일치 |
| S1 | −0.0034 | [−0.0072, +0.0003] | 차이 불명 | 일치 |
| T1 | −0.0046 | [−0.0088, −0.0006] | 차이 불명 (\|Δ\|<0.010) | 일치 |
| E1−E0 | +0.0019 | [−0.0038, +0.0076] | 차이 불명 | 일치 |
| E0−B0 | −0.0030 | [−0.0080, +0.0022] | 차이 불명 | 일치 |
| (참고) M1 | +0.0018 | [−0.0034, +0.0069] | 차이 불명 | 문서에 없음 |

`phase2_composition.json`, `e0_sel0531.json`의 원값과 소수점 끝자리까지 같다. "효과 기준을 넘은 변경 0개, C1 미실시, best=L1"은 일치한다.

### 2.3 그 밖에 일치한 수치

- `ablation_groups.json`의 7개 그룹 × 6개 지표 평균·표준편차: runs에서 다시 계산한 값과 1e-12 이내로 같다. README §4.2, conclusions §1.2·§2·§4, tusimple_comparison, EXPERIMENTS의 평균±표준편차·범위·차이(−0.0046, −0.0053, +0.0187, −0.0097, −0.0010, +0.0017, −0.0025, −0.0076, +0.0050)가 모두 반올림까지 일치한다.
- README §4.1 표(seed 42 test Dice/Acc/FP/FN, 6행)가 일치한다.
- conclusions §1.2 seed별 L1−B0 Δ와 CI 6개(0531·test), 폴더별 Δ 9개(0530 1,248 / 0531 715 / 0601 819장), Spearman 0.2571이 일치한다.
- conclusions §3: baseline 폴더 평균 0.7875/0.7572/0.7235, B0 3-seed 0.8045/0.7669/0.7697, 0601 차이 −0.0462가 일치한다. 학습 3,216장, epoch 12/best 3(`docs/baseline_experiments.md`), B0 best epoch 7/11/9가 일치한다.
- conclusions §6.1: 후처리 격자는 108조합(τ_pp {0.3,0.4,0.5,0.6} × gate {30,40,60} × min_points {3,5,8} × band {1,2,3})이다. 13개 실행 모두 min_points 8, τ_pp 0.3은 13개 중 10개, baseline gate 60·min_points 8·band 1이 일치한다.
- conclusions §6.2: ex7 민감도(B0 0.7866→0.7866, L1 0.7851→0.7851, baseline 0.7609→0.7608, L1 Acc 0.9371→0.9370)가 일치한다. §6.4의 L2 test Δ −0.0121 [−0.0142, −0.0099]도 일치한다.
- `leakage_check.json`: 358/3,268/2,782, sel∩test 7장, 819·811장(최소 1.9908 s), 340·1,028·214장, 2,473.4736 s, L7 146/1,419가 일치한다.
- 데이터 정체: 3,626장 이름 일치, k=18 평균 Dice 0.9668, test 2,782 1:1이 일치한다.
- 실패 태깅: 태그 수(B0 26/20/20/24/2, L1 24/20/21/22/4), 하위 36장 평균 Dice 0.5968/0.6054, 공유 24장, 72행이 일치한다. 하위 36장 선정(Dice 오름차순, 동점 시 파일명)도 재현된다.
- CARLA: DiceMulti 0.9238, 차선 평균 0.8865, val 129장 중 101장이 5프레임 이내, 중앙값 1프레임이 일치한다.
- 배포: 파라미터, ONNX MB, PyTorch FP32·FP16·ORT 평균/p95(host), 로짓 최대 오차, 부호가 다른 화소 수, warmup 50/200회, onnxruntime 1.23.2가 모두 일치한다.
- npu_notes ONNX 노드 수: B0 Conv 19·Relu 18·MaxPool 4·ConvTranspose 4·Concat 4, E1 Conv 47·Relu 43·Add 18·Resize 5, M1 Conv 63·Clip 35·Resize 5, BatchNormalization 0, opset 17, Resize nearest/asymmetric/floor가 일치한다. 단, B0·E1 그래프는 §0의 재export 파일로 확인했다.
- CULane test 34,680장, 9개 범주가 일치한다.
- baseline: Acc 0.9335/FP 0.1081/FN 0.1068/F1 0.8925, Dice 0.7609(τ0.30)·0.7613(τ0.35), run_time 46.8/51.4/0, ex7 0.9335/0.1084/0.1071, val Dice 0.686(τ0.5)이 일치한다.
- E0/E1 config는 `model: resnet34_scratch` 대 `resnet34`만 다르다. 코드에서도 encoder_weights만 다르고 정규화는 같다. 따라서 "초기화 하나만 다름"은 일치한다.
- pytest 25 passed(`results/logs/pytest_phase0.txt`)가 일치한다.

## 3. 불일치·문제 목록

| # | 파일·위치 | 문서 값/문장 | 원본 값/근거 | 고칠 방법 |
|---|---|---|---|---|
| 1 | `docs/npu_notes.md` §1 표(smp 행) "Pad·Slice", §4 "`Pad`·`Slice`를 지원하지 않으면" | ONNX 그래프에 Pad가 있다고 서술 | `experiments/onnx/E1_s42.onnx`·`M1_s42.onnx`에 **Pad 노드 0개**. 패딩 관련 노드는 Sub·Div·Mod·Cast·Shape·Slice·Concat·Unsqueeze | "Pad"를 "동적 패딩에서 나온 Mod·Shape·Slice·Concat"으로 고친다. 또는 고정 크기 export 뒤 다시 센다 |
| 2 | baseline test Dice: README §4.3·DECK A2·EXPERIMENTS P1-4는 **0.7613**, conclusions §3·tusimple_comparison은 **0.7609** | 두 값이 섞여 있다. DECK A2는 τ를 적지 않고 0.7613을 Acc/FP/FN(τ_dice 0.30 선택 실행)과 나란히 둔다 | 0.7613 = `baseline_test_dice_tau035.json`(τ 0.35 사전 고정), 0.7609 = `baseline_test_eval.json`(τ 0.30, 0601 선택) | 문서 하나의 값으로 통일한다(권장: 사전 고정 0.7613을 주 값으로, 0.7609는 "0601 선택 τ"로 병기). DECK A2에 τ를 적는다 |
| 3 | `docs/EXPERIMENTS.md` P5-fail 산출물 `results/logs/deploy_ort132_cpu_only.json` | 산출물로 인용 | git 상태 `??`(**커밋 안 됨**) | 커밋하거나, 로컬 전용이라고 적는다 |
| 4 | README §1 "커밋 `c2df282` 기준 복사" ↔ EXPERIMENTS P0 "마지막 변경 커밋 c2df282, 복사 시점 HEAD 1f68f91" | 복사 기준 커밋 표현이 다르다 | 근거 파일 없음(원 저장소 밖) | README를 "lane-segmentation/ 마지막 변경 커밋 c2df282(복사 시점 HEAD 1f68f91)"로 맞춘다 |
| 5 | conclusions §0 "재집계 스크립트는 저장소 밖 scratchpad의 `reagg.py`·`folder.py`" | 폴더별 Δ·seed별 CI·범위 수치의 생성 코드가 저장소에 없다 | 이번 검증에서 값은 독립 재계산으로 모두 일치했다 | 스크립트를 `scripts/`에 넣거나, 이 문서의 재계산 절차를 근거로 링크한다 |
| 6 | `scripts/make_splits.py` docstring "test 정답 마스크는 scripts/make_test_masks.py 가 만든다" | 없는 스크립트 이름 | 실제 파일은 `scripts/make_gt_masks.py` | docstring을 고친다(코드 동작에는 영향 없음) |
| 7 | README §7 재현 명령 | `summarize.py`·`deploy.py`·`check_identity.py`·`make_gt_masks.py`·`check_leakage.py`에 인자 설명이 없다 | 다섯 스크립트는 `--help`를 무시하고 바로 실행돼 결과 파일을 다시 쓴다(§0) | "인자 없음, 실행하면 results를 덮어씀" 주의를 추가한다 |
| 8 | README §7 재현 범위 | B0 예시와 decide·summarize·deploy·carla만 있다 | baseline(`run.py … baseline_kaggle.yaml --fixed-tau 0.35`/select 0601), E0, 실패 overlay(`failure_overlays.py`), CARLA 노트북(`make_carla_notebook.py`), 라벨 다운로드(`download_tusimple_labels.ps1`) 명령이 없다 | 표에 나온 결과마다 생성 명령을 한 줄씩 추가한다 |
| 9 | README §7 `python3.12 -m venv .venv` | Git Bash on Windows | Windows 기본 설치에는 보통 `python3.12` 실행 파일이 없다(`py -3.12`). 실행하지 않아 [미확인] | `py -3.12 -m venv .venv`를 병기한다 |

README의 `scripts/run.py {train,select,test} --config … [--seed]`, `decide.py {compose,finalize}`, `run_carla.py`, `make_splits.py`, configs 경로(`configs/phase2/B0.yaml`), "test 결과 파일이 있으면 다시 돌지 않음"(run.py 121행)은 실제 코드와 맞다.

## 4. 근거보다 강한 문장·한 변수 비교가 아닌 원인 서술

| # | 파일·위치 | 문장 | 문제 | 제안 |
|---|---|---|---|---|
| A | DECK D2 | "ONNX 출력은 PyTorch와 작은 수치 오차 안에서 일치했다" | 허용 오차를 미리 정하지 않았다. 최대 로짓 오차가 0.0553(M1 CUDA)이고 부호가 다른 화소가 최대 15개다. deploy.md는 "선택 τ에서의 일치는 재지 않았다"고 적었다 | "로짓 최대 오차 ≤ 0.056, 부호가 다른 화소 ≤ 15/2,949,120. 선택 τ에서의 일치는 미측정"으로 고친다 |
| B | conclusions 핵심 2 | "L1의 결손은 test 0601 폴더에 몰려 있다" | seed 7은 세 폴더 모두 음수(−0.0089/−0.0050/−0.0301)다. "몰려 있다"보다 "세 seed 모두 0601에서 가장 컸다"(§1.3 표현)가 근거에 맞다 | §1.3 표현으로 바꾼다 |
| C | conclusions §2 M1 | "Acc 0.9472, FN 0.0712, F1 0.9242는 B0 seed 42 … 보다 낫다" | n=1 대 n=1이고 TuSimple 지표에는 CI가 없다. test Dice Δ(M1−B0)는 −0.0005 [−0.0023, +0.0012]다. 후처리도 실행마다 다르다 | "높다/낮다(각 단일 실행, CI 없음, 후처리 선택 다름)"로 바꾼다 |
| D | DECK B2, README 1행 | "백본·손실·해상도·TTA 모두 차이 불명", "한 번에 한 항목씩 비교했다" | E1은 구조·사전학습·정규화·패딩을 함께 바꾼 묶음이다(README 표와 §6은 이를 적었지만 DECK B2는 적지 않았다) | DECK B2에 "E1은 묶음 교체"를 추가한다 |
| E | README §2 | "test 0601 장면은 학습 0601과 시간상 가까운 것이 있다" | **근거보다 약하게 서술**했다. 819장 전부가 10 s 이내, 811장이 3 s 이내다. 선택 0531 358장 중 214장은 test와 1.5 s 이내다. test 성능이 같은 주행 안의 성능이라는 한계가 README에서 흐려진다 | 수치를 적고 "새 주행에 대한 일반화가 아님"을 추가한다(conclusions §6.3 표현) |
| F | README §4.4, DECK D1, deploy.md, tusimple_comparison M1 행 | M1을 다른 모델과 나란히 비교 | `M1_s42/done.json` best_epoch 15 = epochs_run 15 = 상한이다. early stopping이 걸리지 않아 학습이 덜 됐을 수 있지만 어디에도 적혀 있지 않다 | "M1은 epoch 상한에서 best(수렴 미확인)"를 한계에 추가한다 |
| G | DECK B3 | "작은 선택 split의 작은 차이는 믿기 어렵다" | 근거는 0531 크기뿐 아니라 seed 변동(B0 0531 범위 0.0109)이다. conclusions §1.3-2의 핵심 근거가 빠졌다 | "seed 변동(0.0109)이 문턱(0.010)과 같은 크기"를 함께 적는다 |

원인 서술 중 conclusions §3(baseline 대 B0), README §4.3, §5(E1−E0), deploy.md(M1 지연 원인 미분석), conclusions §2의 Dice 손실 → FN 경로([추론]과 후처리 혼재를 명시)는 한 변수 비교가 아님 또는 추론임을 적절히 표기했다.

## 5. 「단일 실행」 표기 누락

| 파일·위치 | 대상 | 비고 |
|---|---|---|
| README §4.3 | 기존 Kaggle 체크포인트 test Dice·Acc/FP/FN | baseline은 seed 1개 |
| README §5 | 실패 태깅 대상 B0·L1 | seed 42 체크포인트 1개씩이다. seed도 적혀 있지 않다 |
| README §4.4 표 | 지연 | §6에 "한 번의 세션"이 있지만 표나 절 제목에는 없다(deploy.md 제목에는 있음) |
| DECK B4 | 실패 태그 수 | "AI 판정"만 있고 "seed 42 단일 실행"이 없다 |
| DECK D1·D2 | 지연, 로짓 오차 | "단일 실행/세션 1회"가 없다 |
| EXPERIMENTS P1-4, P1-5/6 | baseline test | 등급 "MEASURED"만 있다 |
| EXPERIMENTS P2-E1/L1/L2/S1/T1 | seed 42 판정 | "단일 실행" 없음(같은 표의 P2-E0·P3에는 있음) |
| EXPERIMENTS P2-fail, P5 | 태깅, 배포 | 위와 같음 |

## 6. 문서끼리의 모순

1. baseline test Dice 0.7613 대 0.7609(§3-2).
2. 복사 기준 커밋 표현(§3-4).
3. 그 밖의 핵심 주장("효과 있음 0개", "best=L1은 절차상 선택", "L1 test Dice 3-seed 평균 최저, FN 높음", "E1 FN 세 seed 모두 낮음", "E0 차이 불명", "CARLA는 일반화 아님")은 README·DECK·conclusions·EXPERIMENTS 사이에 모순이 없다.

## 7. 확인하지 못한 것

- 논문 수치(EXTERNAL): 원문을 열지 않았다. tusimple_comparison의 값과 conclusions §4의 옮긴 값이 서로 같은지만 확인했다.
- RECORDED 값(Kaggle Public 0.75676 / Private 0.75864): `docs/baseline_README.md`·`baseline_experiments.md` 기록과는 같다. 원 화면은 확인하지 못했다.
- EXPERIMENTS P0 "tusimple.py 단위 테스트 7개 통과(Linux)": 근거 로그 없음.
- EXPERIMENTS P3 날짜(2026-12-08): `results/carla/val.json` 수정 시각은 2026-12-09 00:03이다. 학습 시작 시각은 로그에 없어 판단하지 못했다.
- npu_notes의 [출처] 문장(외부 문서 내용): 확인 범위 밖이다.
