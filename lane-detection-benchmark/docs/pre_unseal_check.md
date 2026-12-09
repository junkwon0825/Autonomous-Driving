# Phase 2 test 개봉 직전 점검 (seed 42)

> 작성 2026-12-08, deep-reasoner(판단 담당). test 이미지로 추론·평가하지 않았다. GPU 사용은 0531 이미지 몇 장 forward뿐이고 학습은 하지 않았다. 코드·설정·results는 수정하지 않았다.
> 표기: [확인] 파일·코드·직접 계산으로 확인 / [추론] 확인한 사실에서 이끈 판단 / [미확인] 확인하지 않음.
> 점검 시점 HEAD: `dc63c8a`. 작업 트리: `docs/preregistration.md`·`_progress.md` 수정됨, `results/phase2_composition.json`·`results/phase2_decisions.json` 미추적. 임시 스크립트는 저장소 밖 scratchpad(`recompute.py`, `e1check.py`, `cachecheck.py`)에 있다.

## 판정: **개봉 전 수정 필요**

필수 (이것만 하면 개봉 가능):
1. **`results/phase2_composition.json`, `results/phase2_decisions.json`, `docs/preregistration.md`(변경 기록 3줄)를 커밋**한다. 지금은 셋 다 커밋되지 않았다 [확인: `git status`, `run.committed()` 결과 False]. 사전 등록 §6.1-1·§6.1-4 조건이다. `run.py test`는 decisions 커밋 여부만 검사하고 composition과 사전 등록 문서는 검사하지 않는다 [확인]. 그래서 이 둘은 사람이 직접 챙겨야 한다.
2. **`scripts/summarize.py`의 test Δ CI 부트스트랩 반복 수를 `n=2000`에서 사전 등록 값 10,000으로 맞춘다**(61행 `paired_bootstrap(..., n=2000)`). §5.2는 「test에서도 같은 Δ와 CI」를 내라고 하고, §6.3은 개봉 후 부트스트랩 설정 변경을 금지한다. 개봉 뒤에 고치면 그 자체가 §6.3 위반이므로 지금 고쳐서 커밋해야 한다. 보고 경로 문제이며 선택이나 판정에는 영향이 없다.

권고 (필수는 아님, 개봉 전에 하는 것이 좋음):
3. `run.py test --fixed-tau`는 Phase 2 config에서도 동작한다 [확인: 코드]. 이 경로는 selection 커밋 검사를 건너뛰고, τ마다 다른 파일(`test_tau{τ}.json`)을 쓰므로 「실행당 1회」 보장을 우회할 수 있다. baseline 전용(`requires_decisions: false` config에서만 허용)으로 막는 것이 좋다. 지금까지 이 경로로 Phase 2 실행을 돌린 흔적은 없다 [확인: `results/runs/*_s42/`에 test 파일 없음, `prob_cache/*_s42/`에 `sel`만 있음].
4. `data/splits/test.csv`의 SHA-256(`9e8cb35f…daa9d`, 2,782행, raw_file 고유 2,782 [확인])과 `data/tusimple/test_masks/` 다이제스트를 커밋되는 파일에 기록한다. 현재 커밋된 기록은 `results/gt_masks.json`의 장수(2,782)·전경 비율·k=18뿐이다. `data/`는 git 제외 대상이다 [확인: `.gitignore:6`].

---

## 1. decide.py가 §5 규칙을 정확히 구현했는가: **예** (현재 결과 기준)

[확인] `sel_per_image.csv`로 Δ와 짝지은 부트스트랩(358장, 10,000회, `default_rng(0)`, 백분위 2.5/97.5)을 따로 다시 계산했고, `phase2_composition.json`과 소수 6자리까지 같았다. 같은 rng에서 [10000, 358] 인덱스를 한 번에 뽑는 방식으로도 CI가 같았다.

| 실행 | 0531 mean Dice | Δ vs B0 | 95% CI | 판정 | 이미지별 우세/열세 |
|---|---:|---:|---|---|---|
| E1 | 0.767102 | −0.001125 | [−0.006303, +0.004019] | 차이 불명 | 167/191 |
| L1 | 0.775702 | +0.007475 | [+0.003549, +0.011451] | 차이 불명 (Δ<0.010) | 208/150 |
| L2 | 0.775440 | +0.007213 | [+0.002731, +0.011873] | 차이 불명 (Δ<0.010) | 204/154 |
| S1 | 0.764827 | −0.003400 | [−0.007242, +0.000324] | 차이 불명 | 169/189 |
| T1 | 0.763619 | −0.004608 | [−0.008760, −0.000641] | 차이 불명 (|Δ|<0.010) | 179/179 |

- [확인] 「효과 있음」 0개 → 요소 0개 → C1 미실시(§5.3-4). 코드도 `run_C1=false`, `elements=[]`. 판정이 경계에 걸린 경우는 없다. 가장 가까운 L1도 Δ가 0.0025 모자란다.
- [확인] 6개 실행의 0531 mean Dice를 캐시 확률맵 PNG와 래스터 GT(`sel0531_masks`), 각자의 τ로 다시 계산했고 selection.json 값과 6자리까지 같았다(358장 모두 캐시 있음).
- [확인] 최고 설정(§5.4): 최댓값은 L1(0.77570)이고 L2(0.77544)와의 차이 0.00026 < 0.001이라 동점 규칙이 적용된다. 파라미터 수(7,763,041)가 같고 둘 다 TTA가 없어 규칙으로는 끝까지 동점이다. 코드는 후보 목록 순서로 L1을 고른다. 사전 등록은 그다음 동점 처리를 정하지 않았다. [추론] 주 기준(Dice 최대)으로 읽어도 L1이므로 결과는 같다. 규칙의 빈틈으로만 기록한다.
- [확인] 반복 대상(§5.5): C1이 없으므로 L1·L2·S1 중 0531 Dice 최대인 L1(L1>L2>S1) → `[B0, E1, L1]`, seeds `[7, 2026]`. 규칙과 일치한다.
- [확인] M1(Phase 5)은 §5.4 후보에 없고 decide.py에서도 빠져 있다. 올바르다.
- [추론, 현재 결과에 영향 없음] decide.py `compose`의 T1 처리는 학습 요소 1개 + T1일 때 C1(체크포인트 재사용 + TTA)을 만든다. 이는 §5.3-4(요소 2개 미만이면 미실시, T1도 요소로 셈)를 한 가지로 해석한 것이다. 이번에는 해당하지 않는다.

## 2. 예상과 다른 결과의 원인

### 2.1 E1(ImageNet ResNet34) ≈ B0: **버그 아님, 설정의 결과로 판단**
- [확인] 사전학습 가중치는 로드됐다.
  - 현재 코드로 `build_model("resnet34")`를 하면 인코더 180개 텐서가 `data/cache/hf/.../smp-hub--resnet34.imagenet/model.safetensors`와 정확히 같다(최대 차이 0.0). 가중치 파일은 18:40에 받았고 E1 학습은 19:03에 시작했다 [확인: 파일 시각, `queue_phase2.log`].
  - 학습된 E1 `best.pt`의 인코더 conv 가중치와 ImageNet 가중치의 코사인 유사도는 conv1 0.957, layer1 0.69, layer2 0.61, layer3 0.45, layer4 0.30이다(36개 conv 중앙값 0.449). 무작위 초기화와의 유사도는 약 0.00~0.01이다. → 학습 시작점이 ImageNet이었다.
- [확인] 정규화는 맞다. 체크포인트 config `model: resnet34` → `Net.normalize=True`, mean/std는 ImageNet 고정값이고, 입력은 [0,1] 스케일 뒤에 정규화된다. B0는 `normalize=False`. 학습(`to_batch` → `Net.forward`)과 추론(`probability_u8` → `Net.forward`)이 같은 경로를 쓴다. 0531 1장을 다시 추론한 결과가 캐시 PNG와 바이트 단위로 같다. 288×512는 32의 배수라 패딩이 없다.
- [확인] BatchNorm: 0531 6장에서 eval 모드(running stats)와 train 모드(배치 통계)의 로짓 상관은 0.965로 크게 어긋나지 않는다. B0도 BN이 있는 U-Net이고 같은 batch 2를 쓴다. 따라서 batch 2의 BN은 E1에만 불리한 조건이 아니다 [추론].
- [확인] 인코더가 ImageNet 값에서 많이 이동했다. 상대 변화 ‖W−W₀‖/‖W₀‖는 layer1 1.47, layer2 1.95, layer3 2.24, layer4 3.27이다. [추론] 사전 등록된 상수 lr 1e-3(AdamW, 전 층 같은 lr, 동결 없음)은 사전학습 미세조정에서 흔히 쓰는 값보다 크다. 그래서 사전학습 특징의 상당 부분이 덮어써진 것으로 보인다. 이는 사전 등록 설정(§0, §9.1)의 결과이고 배선 버그가 아니다.
- [확인] 같은 BCE·같은 0531에서 최저 val loss는 E1 0.04472(epoch 6), B0 0.04561(epoch 7)로 E1이 약간 낮다. 이미지별 Dice 차이는 CI가 0을 포함한다. [추론] 원인 후보: (a) 위의 높은 lr, (b) 0531 GT(래스터, k=18)와 학습 타깃(Kaggle 마스크)의 불일치가 만드는 상한(동일성 D*=0.9668)과 라벨 관례 오류가 두 모델의 Dice를 같은 수준에 묶음, (c) 단일 seed 변동. 어느 것인지는 이번 점검으로 분리하지 못했다 [미확인]. §9.1에 따라 「사전학습 효과 없음」이 아니라 「이 묶음·이 예산에서 B0와 차이 불명」으로만 쓴다. E0(§9.2-1)가 있어야 초기화 효과를 분리할 수 있다.

### 2.2 S1(360×640): **버그 증거 없음**
- [확인] Δ −0.0034, CI [−0.0072, +0.0003]이므로 규칙상 「악화」가 아니라 「차이 불명」이다. selection은 config의 `image_size [360,640]`으로 추론했고 캐시 기반 Dice 재계산도 일치한다. 학습 데이터 캐시 `*_360x640_*.npy`가 쓰였다.
- [추론] 360은 16으로 나누어떨어지지 않아(360→180→90→45→22) scratch U-Net은 디코더에서 `_match_size` bilinear 보정을 거친다. 사전 등록 §5.3-6이 그대로 쓰기로 한 동작이다. 같은 epoch 예산·lr에서 해상도 증가 이득이 없었던 것은 설정의 결과로 본다. [미확인] 360×640 forward를 따로 다시 실행해 캐시와 대조하지는 않았다(캐시 Dice 재계산까지만 함).

### 2.3 T1(flip TTA): **구현 정상, 설정의 결과**
- [확인] 구현: `0.5*(z(x) + flip_w(z(flip_w(x))))`, NCHW에서 `dims=[3]`(폭)이고, 로짓을 입력 해상도에서 평균한 뒤 업샘플과 sigmoid를 거친다. §3.2-2와 같다. 0531 1장 재계산이 T1 캐시와 바이트 단위로 같다. 되돌린 flip 로짓과 원 로짓의 상관은 0.92이고, 되돌리지 않으면 0.36이다. 방향이 맞다는 뜻이다.
- [확인] B0, 0531 12장, τ 0.4에서 원 입력 Dice 0.750, flip 입력만 쓰면 0.645, TTA 평균 0.727이었다.
- [추론] 학습에 증강이 없었고(§0), TuSimple 장면은 좌우 대칭이 아니다(우측 통행, 차선 종류의 좌우 배치). 그래서 flip 입력이 분포 밖이 되고, 그 약한 예측을 평균하면 결과가 나빠진다. 버그가 아니라 「증강 없이 TTA」라는 설정의 결과다. 12장은 소표본이라 방향 확인용으로만 쓴다.

## 3. 누수·test 경로·1회 보장·§6.3 고정

- [확인] 선택 단계는 test를 쓰지 않는다. `cmd_select`는 `read_manifest("sel")`과 `label_data_0531.json`만 읽는다. 학습용 `cached_arrays`는 `split=="test"`이면 예외를 낸다. train/sel manifest 해시가 done.json 기록과 같다(`2d62…3355`, `0667…26f2`). Phase 2 `prob_cache`에는 `sel`만 있고 `results/runs/*_s42/`에 test 산출물이 없다.
- [확인] `run.py test`는 τ_dice와 후처리 4개(threshold·gate·min_points·band)를 **커밋된 selection.json에서 그대로** 읽는다. 나머지 상수(min_run 4, max_gap_rows 6, max_lanes 5, poly_degree 2)는 커밋된 `tusimple.py`의 `PostprocessConfig` 기본값이다. 이진화는 `binarize`(u8/255 ≥ τ)이고 bool 마스크로 `mask_to_lanes`에 넘긴다. Dice는 원본 해상도, test_masks(GT), 같은 `dice_from_counts`로 계산한다. 체크포인트 SHA가 selection 기록과 다르면 중단하고, selection·decisions가 커밋되지 않았으면 중단한다. 워밍업 10장, `synchronize` 후 이미지 열기부터 후처리 끝까지를 측정한다(§4.3 범위와 일치). `committed()`가 Windows 경로에서 정상 동작한다(커밋된 selection → True, 미커밋 decisions → False).
- [확인] 1회 보장: `test.json`이 있으면 다시 돌지 않는다. 우회로는 `--fixed-tau`(권고 3)다. [추론] 실행 도중 예외로 끝나 `test.json`이 생기지 않으면 다시 돌릴 수 있다. 그런 일이 생기면 기록해야 한다.
- [확인] T1 test는 `configs/phase2/T1.yaml`의 `tta: true`와 B0 체크포인트를 쓰고, selection 기록 `tta: true`와 SHA가 일치한다. [추론] 코드는 config의 tta·image_size가 selection 시점과 같은지 대조하지 않는다. configs/phase2는 커밋돼 있고 수정되지 않았으므로 현재 위험은 낮다.
- §6.3 항목별 고정 상태:

| 항목 | 상태 |
|---|---|
| 체크포인트·epoch | [확인] selection.json(커밋)에 SHA·epoch 기록, test에서 SHA 대조. `best.pt` 자체는 git 제외 |
| 학습 config·seed | [확인] `configs/phase2/*.yaml`, `results/runs/*/config.yaml` 커밋, 미수정 |
| τ_dice·후처리 4종·이진화 규칙·고정 상수 | [확인] selection.json·evaluation.py·tusimple.py 커밋 |
| Dice 정의·GT 출처·k* | [확인] 코드 커밋, k=18은 `results/gt_masks.json` 커밋. [미확인] test_masks 내용 해시 미기록(권고 4) |
| F1·200ms·run_time 범위·워밍업 | [확인] evaluation.py·run.py 커밋 |
| 효과 문턱·부트스트랩 | [확인] decide.py 커밋. **summarize.py test CI가 n=2000으로 사전 등록과 다름(필수 2)** |
| C1 구성·최고 설정·반복 대상 | **미커밋(필수 1)** |
| 이미지 제외(7장) | [확인] `results/leakage_check.json` 커밋, `L4_test_images_identical_to_sel` 7장 |
| 비교표 실행 목록 | [확인] summarize.py가 모든 `*_s*` 실행을 수집(판정과 무관하게 포함) |

- [확인] 학습 코드 동일성: B0는 커밋 `3cc1ce4`, 나머지는 `4287fa5`에서 학습됐다. 두 커밋 사이 `src/`·`configs/` 차이는 없다(decide.py 등 스크립트 추가뿐). 비교 가능하다.
- 참고 [확인]: 작업 트리에 미추적 `scripts/run_carla.py`, `src/lane_segmentation/carla.py`가 있다. test.json의 `git.dirty_code`에 기록된다. 평가 경로와는 무관하다.

## 4. 후처리 선택의 격자 경계 (사실만)

격자: threshold {0.3,0.4,0.5,0.6}, gate {30,40,60}, min_points {3,5,8}, band {1,2,3}. τ_dice는 모두 내부값이다(0.25~0.40).

| 실행 | 선택 (thr, gate, min_pts, band) | 경계에 걸린 파라미터 | F1 1위 / 2위 / 기본값 |
|---|---|---|---|
| B0 | 0.3, 30, 8, 1 | thr 최소, gate 최소, min_pts 최대, band 최소 | 0.8820 / 0.8797 / 0.8468 |
| E1 | 0.3, 60, 8, 3 | thr 최소, gate 최대, min_pts 최대, band 최대 | 0.8871 / 0.8866 / 0.8392 |
| L1 | 0.3, 40, 8, 1 | thr 최소, min_pts 최대, band 최소 | 0.8856 / 0.8849 / 0.8679 |
| L2 | 0.3, 60, 8, 2 | thr 최소, gate 최대, min_pts 최대 | 0.8853 / 0.8849 / 0.8744 |
| S1 | 0.3, 60, 8, 2 | thr 최소, gate 최대, min_pts 최대 | 0.8617 / 0.8608 / 0.8226 |
| T1 | 0.3, 30, 8, 1 | thr 최소, gate 최소, min_pts 최대, band 최소 | 0.8612 / 0.8582 / 0.7973 |
| (M1, 참고) | 0.4, 40, 8, 1 | min_pts 최대, band 최소 | — |

- [확인] Phase 2 학습 실행 6개 모두 threshold 최소(0.3)와 min_points 최대(8)에서 선택됐다. 사전 등록은 후처리 격자 확장 규칙을 두지 않았다(§3.4의 τ_dice 「경계 선택」 기록 규칙만 있음). 따라서 규칙상 할 일은 없고 사실로만 기록한다. 개봉 후에 이를 근거로 격자를 바꾸는 것은 §6.3 위반이다.

## 미확인으로 남은 것
- E1 ≈ B0의 원인을 lr·라벨 상한·seed 변동 중 어디에 돌릴지(E0나 다른 lr 실험 없이는 분리 불가).
- S1의 360×640 forward를 따로 다시 실행해 캐시와 대조하지 않았다.
- test_masks 내용 해시, `test_label.json` ↔ test.csv 대응의 이번 시점 재확인(Phase 1 문서에 따름, 이번에 다시 보지 않음).
