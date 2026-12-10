# 증빙 표

한 번에 확인: `python scripts/verify_claims.py` (저장소의 결과 파일만 읽는다. GPU·데이터 불필요)

이 파일은 `results/claims.json`에서 `python scripts/verify_claims.py --write-evidence`로 만든다. 직접 고치지 않는다.

등급: MEASURED(이 저장소에서 실행) · RECORDED(기존 기록) · EXTERNAL(논문 등 외부) · PLANNED(미실시).
「파일 대조」는 결과 파일의 값을 다시 읽어 비교했다는 뜻이다. RECORDED·EXTERNAL은 파일 대조 불가이며 출처만 적는다.
자동 대조 범위는 README.md와 docs/DECK_SUMMARY.md다. JOURNEY·conclusions·EXPERIMENTS의 수치는 들어가지 않는다.

## 데이터 동일성과 분할

- 만든 스크립트·명령: `scripts/check_identity.py`, `scripts/make_splits.py`, `scripts/check_leakage.py`
- 검증: [verification.md](verification.md) 독립 재계산 (2026-12-09)

| 주장 | 값 | 등급 | 결과 파일 (키) |
|---|---:|---|---|
| TuSimple 라벨과 이름이 일치한 학습 장수 | 3,626 | MEASURED | `results/dataset_identity_overlay.json` `train.label_records` |
| 굵기 18 px 라벨과 대회 마스크의 평균 Dice | 0.9668 | MEASURED | `results/dataset_identity_overlay.json` `dice_by_thickness.18.mean` |
| TuSimple test와 1:1 대응한 장수 | 2,782 | MEASURED | `results/dataset_identity_overlay.json` `test.unique_names` |
| 학습 split 장수 | 3,268 | MEASURED | `results/leakage_check.json` `checks.L1_counts.value.train` |
| 선택 split 장수 | 358 | MEASURED | `results/leakage_check.json` `checks.L1_counts.value.sel` |
| 보고 split 장수 | 2,782 | MEASURED | `results/leakage_check.json` `checks.L1_counts.value.test` |
| test 0601 장수 (모두 학습 주행과 10초 이내) | 819 | MEASURED | `results/leakage_check.json` `checks.L6_gap_test0601_to_train0601.value.within_10s` |

## TuSimple 공식 지표

- 만든 스크립트·명령: `scripts/run.py train/select/test --config configs/phase2/*.yaml`, `scripts/summarize.py`; 기존 모델은 `configs/phase2/baseline_kaggle.yaml`
- 검증: [verification.md](verification.md): `test_pred.json` 재채점. V1이 B0 seed 42를 다른 경로로 재현

| 주장 | 값 | 등급 | 결과 파일 (키) |
|---|---:|---|---|
| 기존 체크포인트 test Acc (단일) | 0.9335 | MEASURED | `results/tusimple/baseline_test_eval.json` `tusimple.accuracy` |
| 기존 체크포인트 test FP (단일) | 0.1081 | MEASURED | `results/tusimple/baseline_test_eval.json` `tusimple.fp` |
| 기존 체크포인트 test FN (단일) | 0.1068 | MEASURED | `results/tusimple/baseline_test_eval.json` `tusimple.fn` |
| 기존 체크포인트 test Dice (τ 0.30) | 0.7609 | MEASURED | `results/tusimple/baseline_test_eval.json` `dice.mean_dice` |
| 기존 체크포인트 test Dice (사전 고정 τ 0.35) | 0.7613 | MEASURED | `results/tusimple/baseline_test_dice_tau035.json` `dice.mean_dice` |
| B0 test Acc 평균 (seed 3개) | 0.9438 | MEASURED | `results/ablation_groups.json` `B0.test_acc.mean` |
| B0 test Acc 표준편차 (seed 3개) | 0.0018 | MEASURED | `results/ablation_groups.json` `B0.test_acc.std` |
| B0 test FP 평균 (seed 3개) | 0.0852 | MEASURED | `results/ablation_groups.json` `B0.test_fp.mean` |
| B0 test FP 표준편차 (seed 3개) | 0.0084 | MEASURED | `results/ablation_groups.json` `B0.test_fp.std` |
| B0 test FN 평균 (seed 3개) | 0.0729 | MEASURED | `results/ablation_groups.json` `B0.test_fn.mean` |
| B0 test FN 표준편차 (seed 3개) | 0.0039 | MEASURED | `results/ablation_groups.json` `B0.test_fn.std` |
| B0 test Dice 평균 (seed 3개) | 0.7846 | MEASURED | `results/ablation_groups.json` `B0.test_dice.mean` |
| B0 test Dice 표준편차 (seed 3개) | 0.0042 | MEASURED | `results/ablation_groups.json` `B0.test_dice.std` |
| E1 test Acc 평균 (seed 3개) | 0.9456 | MEASURED | `results/ablation_groups.json` `E1.test_acc.mean` |
| E1 test Acc 표준편차 (seed 3개) | 0.0009 | MEASURED | `results/ablation_groups.json` `E1.test_acc.std` |
| E1 test FP 평균 (seed 3개) | 0.0827 | MEASURED | `results/ablation_groups.json` `E1.test_fp.mean` |
| E1 test FP 표준편차 (seed 3개) | 0.0076 | MEASURED | `results/ablation_groups.json` `E1.test_fp.std` |
| E1 test FN 평균 (seed 3개) | 0.0653 | MEASURED | `results/ablation_groups.json` `E1.test_fn.mean` |
| E1 test FN 표준편차 (seed 3개) | 0.0030 | MEASURED | `results/ablation_groups.json` `E1.test_fn.std` |
| E1 test Dice 평균 (seed 3개) | 0.7835 | MEASURED | `results/ablation_groups.json` `E1.test_dice.mean` |
| E1 test Dice 표준편차 (seed 3개) | 0.0009 | MEASURED | `results/ablation_groups.json` `E1.test_dice.std` |
| L1 test Acc 평균 (seed 3개) | 0.9386 | MEASURED | `results/ablation_groups.json` `L1.test_acc.mean` |
| L1 test Acc 표준편차 (seed 3개) | 0.0013 | MEASURED | `results/ablation_groups.json` `L1.test_acc.std` |
| L1 test FP 평균 (seed 3개) | 0.0860 | MEASURED | `results/ablation_groups.json` `L1.test_fp.mean` |
| L1 test FP 표준편차 (seed 3개) | 0.0056 | MEASURED | `results/ablation_groups.json` `L1.test_fp.std` |
| L1 test FN 평균 (seed 3개) | 0.0916 | MEASURED | `results/ablation_groups.json` `L1.test_fn.mean` |
| L1 test FN 표준편차 (seed 3개) | 0.0043 | MEASURED | `results/ablation_groups.json` `L1.test_fn.std` |
| L1 test Dice 평균 (seed 3개) | 0.7800 | MEASURED | `results/ablation_groups.json` `L1.test_dice.mean` |
| L1 test Dice 표준편차 (seed 3개) | 0.0061 | MEASURED | `results/ablation_groups.json` `L1.test_dice.std` |
| T1 test Acc 평균 (seed 3개) | 0.9384 | MEASURED | `results/ablation_groups.json` `T1.test_acc.mean` |
| T1 test Acc 표준편차 (seed 3개) | 0.0037 | MEASURED | `results/ablation_groups.json` `T1.test_acc.std` |
| T1 test FP 평균 (seed 3개) | 0.0925 | MEASURED | `results/ablation_groups.json` `T1.test_fp.mean` |
| T1 test FP 표준편차 (seed 3개) | 0.0056 | MEASURED | `results/ablation_groups.json` `T1.test_fp.std` |
| T1 test FN 평균 (seed 3개) | 0.0865 | MEASURED | `results/ablation_groups.json` `T1.test_fn.mean` |
| T1 test FN 표준편차 (seed 3개) | 0.0118 | MEASURED | `results/ablation_groups.json` `T1.test_fn.std` |
| T1 test Dice 평균 (seed 3개) | 0.7860 | MEASURED | `results/ablation_groups.json` `T1.test_dice.mean` |
| T1 test Dice 표준편차 (seed 3개) | 0.0043 | MEASURED | `results/ablation_groups.json` `T1.test_dice.std` |
| M1 test Acc (단일) | 0.9472 | MEASURED | `results/ablation.csv` `run=M1,seed=42 → test_acc` |
| M1 test FP (단일) | 0.0803 | MEASURED | `results/ablation.csv` `run=M1,seed=42 → test_fp` |
| M1 test FN (단일) | 0.0712 | MEASURED | `results/ablation.csv` `run=M1,seed=42 → test_fn` |
| M1 test Dice (단일) | 0.7861 | MEASURED | `results/ablation.csv` `run=M1,seed=42 → test_dice` |

## 원인 분리 실험

- 만든 스크립트·명령: `scripts/run.py`, `scripts/decide.py compose/finalize`, `scripts/summarize.py`, `scripts/posthoc_by_folder.py`
- 검증: [pre_unseal_check.md](pre_unseal_check.md)·[verification.md](verification.md): 부트스트랩 CI 재계산

| 주장 | 값 | 등급 | 결과 파일 (키) |
|---|---:|---|---|
| B0 test Dice (seed 42) | 0.7866 | MEASURED | `results/ablation.csv` `run=B0,seed=42 → test_dice` |
| B0 Acc (seed 42) | 0.9417 | MEASURED | `results/ablation.csv` `run=B0,seed=42 → test_acc` |
| B0 FP (seed 42) | 0.0890 | MEASURED | `results/ablation.csv` `run=B0,seed=42 → test_fp` |
| B0 FN (seed 42) | 0.0757 | MEASURED | `results/ablation.csv` `run=B0,seed=42 → test_fn` |
| E1 test Dice (seed 42) | 0.7843 | MEASURED | `results/ablation.csv` `run=E1,seed=42 → test_dice` |
| E1 Acc (seed 42) | 0.9453 | MEASURED | `results/ablation.csv` `run=E1,seed=42 → test_acc` |
| E1 FP (seed 42) | 0.0828 | MEASURED | `results/ablation.csv` `run=E1,seed=42 → test_fp` |
| E1 FN (seed 42) | 0.0671 | MEASURED | `results/ablation.csv` `run=E1,seed=42 → test_fn` |
| E1 0531 Δ Dice vs B0 | -0.0011 | MEASURED | `results/phase2_composition.json` `effects.E1.delta_vs_B0` |
| E1 사전 등록 판정 | 차이 불명 | MEASURED | `results/phase2_composition.json` `effects.E1.verdict` |
| L1 test Dice (seed 42) | 0.7851 | MEASURED | `results/ablation.csv` `run=L1,seed=42 → test_dice` |
| L1 Acc (seed 42) | 0.9371 | MEASURED | `results/ablation.csv` `run=L1,seed=42 → test_acc` |
| L1 FP (seed 42) | 0.0838 | MEASURED | `results/ablation.csv` `run=L1,seed=42 → test_fp` |
| L1 FN (seed 42) | 0.0954 | MEASURED | `results/ablation.csv` `run=L1,seed=42 → test_fn` |
| L1 0531 Δ Dice vs B0 | +0.0075 | MEASURED | `results/phase2_composition.json` `effects.L1.delta_vs_B0` |
| L1 사전 등록 판정 | 차이 불명 | MEASURED | `results/phase2_composition.json` `effects.L1.verdict` |
| L2 test Dice (seed 42) | 0.7745 | MEASURED | `results/ablation.csv` `run=L2,seed=42 → test_dice` |
| L2 Acc (seed 42) | 0.9356 | MEASURED | `results/ablation.csv` `run=L2,seed=42 → test_acc` |
| L2 FP (seed 42) | 0.0878 | MEASURED | `results/ablation.csv` `run=L2,seed=42 → test_fp` |
| L2 FN (seed 42) | 0.0977 | MEASURED | `results/ablation.csv` `run=L2,seed=42 → test_fn` |
| L2 0531 Δ Dice vs B0 | +0.0072 | MEASURED | `results/phase2_composition.json` `effects.L2.delta_vs_B0` |
| L2 사전 등록 판정 | 차이 불명 | MEASURED | `results/phase2_composition.json` `effects.L2.verdict` |
| S1 test Dice (seed 42) | 0.7845 | MEASURED | `results/ablation.csv` `run=S1,seed=42 → test_dice` |
| S1 Acc (seed 42) | 0.9439 | MEASURED | `results/ablation.csv` `run=S1,seed=42 → test_acc` |
| S1 FP (seed 42) | 0.0966 | MEASURED | `results/ablation.csv` `run=S1,seed=42 → test_fp` |
| S1 FN (seed 42) | 0.0743 | MEASURED | `results/ablation.csv` `run=S1,seed=42 → test_fn` |
| S1 0531 Δ Dice vs B0 | -0.0034 | MEASURED | `results/phase2_composition.json` `effects.S1.delta_vs_B0` |
| S1 사전 등록 판정 | 차이 불명 | MEASURED | `results/phase2_composition.json` `effects.S1.verdict` |
| T1 test Dice (seed 42) | 0.7822 | MEASURED | `results/ablation.csv` `run=T1,seed=42 → test_dice` |
| T1 Acc (seed 42) | 0.9349 | MEASURED | `results/ablation.csv` `run=T1,seed=42 → test_acc` |
| T1 FP (seed 42) | 0.0990 | MEASURED | `results/ablation.csv` `run=T1,seed=42 → test_fp` |
| T1 FN (seed 42) | 0.0954 | MEASURED | `results/ablation.csv` `run=T1,seed=42 → test_fn` |
| T1 0531 Δ Dice vs B0 | -0.0046 | MEASURED | `results/phase2_composition.json` `effects.T1.delta_vs_B0` |
| T1 사전 등록 판정 | 차이 불명 | MEASURED | `results/phase2_composition.json` `effects.T1.verdict` |
| B0 seed 간 0531 Dice 범위 | 0.0109 | MEASURED | sub: `results/ablation_groups.json` `B0.sel_dice.values`<br>`results/ablation_groups.json` `B0.sel_dice.values` |
| L1−B0 test Dice, 0531 폴더 (사후 분석) | +0.0053 | MEASURED (사후 분석) | sub: `results/posthoc_by_folder.json` `groups.L1.0531.dice.mean`<br>`results/posthoc_by_folder.json` `groups.B0.0531.dice.mean` |
| L1−B0 test Dice, 0601 폴더 (사후 분석) | -0.0192 | MEASURED (사후 분석) | sub: `results/posthoc_by_folder.json` `groups.L1.0601.dice.mean`<br>`results/posthoc_by_folder.json` `groups.B0.0601.dice.mean` |

## CULane zero-shot

- 만든 스크립트·명령: `scripts/predict_culane.py`, `evaluate_culane.py`, `aggregate_culane.py`, `summarize_culane.py`
- 검증: V1·V2, [culane_results.md](culane_results.md) §5. 비공식 F1

| 주장 | 값 | 등급 | 결과 파일 (키) |
|---|---:|---|---|
| CULane test 장수 | 34,680 | MEASURED | `results/culane/data_check.json` `test_images` |
| B0 CULane 전체 F1 평균 | 0.1547 | MEASURED | `results/culane/summary.json` `overall.B0.f1.mean` |
| B0 normal F1 평균 | 0.3016 | MEASURED | `results/culane/summary.json` `categories.normal.B0.f1.mean` |
| B0 arrow F1 평균 | 0.2006 | MEASURED | `results/culane/summary.json` `categories.arrow.B0.f1.mean` |
| B0 curve F1 평균 | 0.1990 | MEASURED | `results/culane/summary.json` `categories.curve.B0.f1.mean` |
| B0 crowded F1 평균 | 0.1033 | MEASURED | `results/culane/summary.json` `categories.crowded.B0.f1.mean` |
| B0 dazzle_light F1 평균 | 0.0846 | MEASURED | `results/culane/summary.json` `categories.dazzle_light.B0.f1.mean` |
| B0 no_line F1 평균 | 0.0615 | MEASURED | `results/culane/summary.json` `categories.no_line.B0.f1.mean` |
| B0 shadow F1 평균 | 0.0337 | MEASURED | `results/culane/summary.json` `categories.shadow.B0.f1.mean` |
| B0 night F1 평균 | 0.0023 | MEASURED | `results/culane/summary.json` `categories.night.B0.f1.mean` |
| B0 CULane 전체 F1 표준편차 | 0.0333 | MEASURED | `results/culane/summary.json` `overall.B0.f1.std` |
| B0 normal F1 표준편차 | 0.0532 | MEASURED | `results/culane/summary.json` `categories.normal.B0.f1.std` |
| B0 arrow F1 표준편차 | 0.0562 | MEASURED | `results/culane/summary.json` `categories.arrow.B0.f1.std` |
| B0 curve F1 표준편차 | 0.0366 | MEASURED | `results/culane/summary.json` `categories.curve.B0.f1.std` |
| B0 crowded F1 표준편차 | 0.0303 | MEASURED | `results/culane/summary.json` `categories.crowded.B0.f1.std` |
| B0 dazzle_light F1 표준편차 | 0.0286 | MEASURED | `results/culane/summary.json` `categories.dazzle_light.B0.f1.std` |
| B0 no_line F1 표준편차 | 0.0234 | MEASURED | `results/culane/summary.json` `categories.no_line.B0.f1.std` |
| B0 shadow F1 표준편차 | 0.0129 | MEASURED | `results/culane/summary.json` `categories.shadow.B0.f1.std` |
| B0 night F1 표준편차 | 0.0014 | MEASURED | `results/culane/summary.json` `categories.night.B0.f1.std` |
| B0 CULane 전체 Recall | 0.1035 | MEASURED | `results/culane/summary.json` `overall.B0.recall.mean` |
| B0 CULane 전체 Precision | 0.3295 | MEASURED | `results/culane/summary.json` `overall.B0.precision.mean` |
| B0 crossroad FP 개수 평균 | 1184 | MEASURED | `results/culane/summary.json` `categories.crossroad.B0.fp.mean` |
| E1 CULane 전체 F1 평균 | 0.0886 | MEASURED | `results/culane/summary.json` `overall.E1.f1.mean` |
| E1 normal F1 평균 | 0.1869 | MEASURED | `results/culane/summary.json` `categories.normal.E1.f1.mean` |
| E1 arrow F1 평균 | 0.1055 | MEASURED | `results/culane/summary.json` `categories.arrow.E1.f1.mean` |
| E1 curve F1 평균 | 0.1087 | MEASURED | `results/culane/summary.json` `categories.curve.E1.f1.mean` |
| E1 crowded F1 평균 | 0.0548 | MEASURED | `results/culane/summary.json` `categories.crowded.E1.f1.mean` |
| E1 dazzle_light F1 평균 | 0.0285 | MEASURED | `results/culane/summary.json` `categories.dazzle_light.E1.f1.mean` |
| E1 no_line F1 평균 | 0.0291 | MEASURED | `results/culane/summary.json` `categories.no_line.E1.f1.mean` |
| E1 shadow F1 평균 | 0.0230 | MEASURED | `results/culane/summary.json` `categories.shadow.E1.f1.mean` |
| E1 night F1 평균 | 0.0016 | MEASURED | `results/culane/summary.json` `categories.night.E1.f1.mean` |
| E1 CULane 전체 F1 표준편차 | 0.0252 | MEASURED | `results/culane/summary.json` `overall.E1.f1.std` |
| E1 normal F1 표준편차 | 0.0410 | MEASURED | `results/culane/summary.json` `categories.normal.E1.f1.std` |
| E1 arrow F1 표준편차 | 0.0352 | MEASURED | `results/culane/summary.json` `categories.arrow.E1.f1.std` |
| E1 curve F1 표준편차 | 0.0375 | MEASURED | `results/culane/summary.json` `categories.curve.E1.f1.std` |
| E1 crowded F1 표준편차 | 0.0231 | MEASURED | `results/culane/summary.json` `categories.crowded.E1.f1.std` |
| E1 dazzle_light F1 표준편차 | 0.0235 | MEASURED | `results/culane/summary.json` `categories.dazzle_light.E1.f1.std` |
| E1 no_line F1 표준편차 | 0.0132 | MEASURED | `results/culane/summary.json` `categories.no_line.E1.f1.std` |
| E1 shadow F1 표준편차 | 0.0116 | MEASURED | `results/culane/summary.json` `categories.shadow.E1.f1.std` |
| E1 night F1 표준편차 | 0.0008 | MEASURED | `results/culane/summary.json` `categories.night.E1.f1.std` |
| E1 CULane 전체 Recall | 0.0575 | MEASURED | `results/culane/summary.json` `overall.E1.recall.mean` |
| E1 CULane 전체 Precision | 0.1945 | MEASURED | `results/culane/summary.json` `overall.E1.precision.mean` |
| E1 crossroad FP 개수 평균 | 1899 | MEASURED | `results/culane/summary.json` `categories.crossroad.E1.fp.mean` |
| normal 장수 | 9,621 | MEASURED | `results/culane/summary.json` `categories.normal.images` |
| arrow 장수 | 890 | MEASURED | `results/culane/summary.json` `categories.arrow.images` |
| curve 장수 | 422 | MEASURED | `results/culane/summary.json` `categories.curve.images` |
| crowded 장수 | 8,113 | MEASURED | `results/culane/summary.json` `categories.crowded.images` |
| dazzle_light 장수 | 486 | MEASURED | `results/culane/summary.json` `categories.dazzle_light.images` |
| no_line 장수 | 4,067 | MEASURED | `results/culane/summary.json` `categories.no_line.images` |
| shadow 장수 | 930 | MEASURED | `results/culane/summary.json` `categories.shadow.images` |
| night 장수 | 7,029 | MEASURED | `results/culane/summary.json` `categories.night.images` |
| crossroad 장수 | 3,122 | MEASURED | `results/culane/summary.json` `categories.crossroad.images` |
| H2 판정 (E1 vs B0) | E1이 낮음 | MEASURED | `results/culane/summary.json` `h2` |
| H2 간격: B0 최저 − E1 최고 | 0.0062 | MEASURED | sub: `results/culane/summary.json` `overall.B0.f1.seeds`<br>`results/culane/summary.json` `overall.E1.f1.seeds` |
| H1: B0 최하위 4개 중 예상 범주와 겹치는 수 | 4 | MEASURED | len: `results/culane/summary.json` `h1.B0.overlap` |
| H1: E1 최하위 4개 중 예상 범주와 겹치는 수 | 4 | MEASURED | len: `results/culane/summary.json` `h1.E1.overlap` |

## 배포

- 만든 스크립트·명령: `scripts/deploy.py`
- 검증: [verification.md](verification.md) 파일 대조. 지연은 다시 재지 않음

| 주장 | 값 | 등급 | 결과 파일 (키) |
|---|---:|---|---|
| B0 파라미터 | 7,763,041 | MEASURED, 단일 실행 | `results/deploy.json` `models.B0_s42.parameters` |
| B0 ONNX MB | 31.1 | MEASURED, 단일 실행 | `results/deploy.json` `models.B0_s42.onnx_mb` |
| B0 PyTorch FP32 ms | 7.87 | MEASURED, 단일 실행 | `results/deploy.json` `models.B0_s42.pytorch_fp32.host.mean_ms` |
| B0 FP16 ms | 5.47 | MEASURED, 단일 실행 | `results/deploy.json` `models.B0_s42.pytorch_fp16_autocast.host.mean_ms` |
| B0 ONNX Runtime ms | 7.37 | MEASURED, 단일 실행 | `results/deploy.json` `models.B0_s42.ort_CUDAExecutionProvider.host.mean_ms` |
| B0 test Dice (seed 42) | 0.7866 | MEASURED, 단일 실행 | `results/ablation.csv` `run=B0,seed=42 → test_dice` |
| B0 ONNX(CUDA) 로짓 최대 절대오차 | 0.0073 | MEASURED, 단일 실행 | `results/deploy.json` `models.B0_s42.ort_CUDAExecutionProvider.max_abs_logit_diff` |
| B0 부호가 다른 화소 수 | 3 | MEASURED, 단일 실행 | `results/deploy.json` `models.B0_s42.ort_CUDAExecutionProvider.pixels_with_different_sign` |
| E1 파라미터 | 24,436,369 | MEASURED, 단일 실행 | `results/deploy.json` `models.E1_s42.parameters` |
| E1 ONNX MB | 97.7 | MEASURED, 단일 실행 | `results/deploy.json` `models.E1_s42.onnx_mb` |
| E1 PyTorch FP32 ms | 7.75 | MEASURED, 단일 실행 | `results/deploy.json` `models.E1_s42.pytorch_fp32.host.mean_ms` |
| E1 FP16 ms | 8.53 | MEASURED, 단일 실행 | `results/deploy.json` `models.E1_s42.pytorch_fp16_autocast.host.mean_ms` |
| E1 ONNX Runtime ms | 6.08 | MEASURED, 단일 실행 | `results/deploy.json` `models.E1_s42.ort_CUDAExecutionProvider.host.mean_ms` |
| E1 test Dice (seed 42) | 0.7843 | MEASURED, 단일 실행 | `results/ablation.csv` `run=E1,seed=42 → test_dice` |
| E1 ONNX(CUDA) 로짓 최대 절대오차 | 0.0235 | MEASURED, 단일 실행 | `results/deploy.json` `models.E1_s42.ort_CUDAExecutionProvider.max_abs_logit_diff` |
| E1 부호가 다른 화소 수 | 11 | MEASURED, 단일 실행 | `results/deploy.json` `models.E1_s42.ort_CUDAExecutionProvider.pixels_with_different_sign` |
| M1 파라미터 | 6,628,945 | MEASURED, 단일 실행 | `results/deploy.json` `models.M1_s42.parameters` |
| M1 ONNX MB | 26.5 | MEASURED, 단일 실행 | `results/deploy.json` `models.M1_s42.onnx_mb` |
| M1 PyTorch FP32 ms | 9.14 | MEASURED, 단일 실행 | `results/deploy.json` `models.M1_s42.pytorch_fp32.host.mean_ms` |
| M1 FP16 ms | 12.16 | MEASURED, 단일 실행 | `results/deploy.json` `models.M1_s42.pytorch_fp16_autocast.host.mean_ms` |
| M1 ONNX Runtime ms | 5.12 | MEASURED, 단일 실행 | `results/deploy.json` `models.M1_s42.ort_CUDAExecutionProvider.host.mean_ms` |
| M1 test Dice (seed 42) | 0.7861 | MEASURED, 단일 실행 | `results/ablation.csv` `run=M1,seed=42 → test_dice` |
| M1 ONNX(CUDA) 로짓 최대 절대오차 | 0.0553 | MEASURED, 단일 실행 | `results/deploy.json` `models.M1_s42.ort_CUDAExecutionProvider.max_abs_logit_diff` |
| M1 부호가 다른 화소 수 | 11 | MEASURED, 단일 실행 | `results/deploy.json` `models.M1_s42.ort_CUDAExecutionProvider.pixels_with_different_sign` |

## CARLA·실패 태그

- 만든 스크립트·명령: `scripts/run_carla.py`, `scripts/failure_overlays.py make/count`
- 검증: [verification.md](verification.md): 태그 수 재집계. 태그 내용은 사람 검토 전

| 주장 | 값 | 등급 | 결과 파일 (키) |
|---|---:|---|---|
| CARLA val DiceMulti | 0.9238 | MEASURED, 단일 실행 | `results/carla/val.json` `val.dice_multi` |
| CARLA 차선 두 클래스 평균 Dice | 0.8865 | MEASURED, 단일 실행 | `results/carla/val.json` `val.dice_lane_mean` |
| CARLA val 장수 | 129 | MEASURED, 단일 실행 | `results/carla/split.json` `val` |
| val 중 학습 프레임 5프레임 이내 | 101 | MEASURED, 단일 실행 | `results/carla/split.json` `val_nearest_fit_frame_gap.within_5_frames` |
| B0 하위 36장 태그 「먼 차선」 | 26 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.B0_s42.tags.먼 차선` |
| L1 하위 36장 태그 「먼 차선」 | 24 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.L1_s42.tags.먼 차선` |
| B0 하위 36장 태그 「바랜 노면」 | 20 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.B0_s42.tags.바랜 노면` |
| L1 하위 36장 태그 「바랜 노면」 | 20 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.L1_s42.tags.바랜 노면` |
| B0 하위 36장 태그 「가림」 | 20 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.B0_s42.tags.가림` |
| L1 하위 36장 태그 「가림」 | 21 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.L1_s42.tags.가림` |
| B0 하위 36장 태그 「라벨 차이」 | 24 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.B0_s42.tags.라벨 차이` |
| L1 하위 36장 태그 「라벨 차이」 | 22 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.L1_s42.tags.라벨 차이` |
| B0 하위 36장 태그 「기타」 | 2 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.B0_s42.tags.기타` |
| L1 하위 36장 태그 「기타」 | 4 | MEASURED, AI 판정(사람 검토 전) | `results/failures/summary.json` `runs.L1_s42.tags.기타` |

## 마무리 검증 V1·V2

- 만든 스크립트·명령: `scripts/verify_e2e_tusimple.py`, `scripts/verify_culane_metric.py`
- 검증: 판정 기준을 실행 전에 커밋 (`bc3456f`)

| 주장 | 값 | 등급 | 결과 파일 (키) |
|---|---:|---|---|
| V1 |ΔAcc| | 0.000004 | MEASURED, 단일 실행 | abs: `results/verification/tusimple_e2e.json` `result.delta.accuracy` |
| V1 |ΔFP| | 0.00009 | MEASURED, 단일 실행 | abs: `results/verification/tusimple_e2e.json` `result.delta.fp` |
| V1 |ΔFN| | 0.00000 | MEASURED, 단일 실행 | abs: `results/verification/tusimple_e2e.json` `result.delta.fn` |
| V1 판정 | 일치 | MEASURED | `results/verification/tusimple_e2e.json` `result.verdict` |
| V2 |ΔF1| 최대 | 0.0013 | MEASURED, 단일 실행 | `results/verification/culane_metric_crosscheck.json` `result.max_abs_delta_f1` |
| V2 판정 | 일치 | MEASURED | `results/verification/culane_metric_crosscheck.json` `result.verdict` |

## 파일로 대조할 수 없는 값

- 만든 스크립트·명령: 해당 없음
- 검증: 문서에 값이 있는지만 확인

| 주장 | 값 | 등급 | 결과 파일 (키) |
|---|---:|---|---|
| Kaggle Public (마감 후) | 0.75676 | RECORDED | 파일 대조 불가 — Kaggle 제출 화면 기록 (`../lane-segmentation/README.md`) |
| Kaggle Private (마감 후) | 0.75864 | RECORDED | 파일 대조 불가 — Kaggle 제출 화면 기록 (`../lane-segmentation/README.md`) |
| 논문 TuSimple Acc 범위 하한 % (ENet) | 93.02 | EXTERNAL | 파일 대조 불가 — `results/tusimple_comparison.md`에 적은 원문 위치 (SAD 논문 Table 2) |
| 논문 TuSimple Acc 범위 상한 % (ENet-SAD) | 96.64 | EXTERNAL | 파일 대조 불가 — `results/tusimple_comparison.md`에 적은 원문 위치 (SAD 논문 Table 2) |
