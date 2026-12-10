# 덱 보강 요약 (기존 20장 덱에 추가할 섹션)

> pptx는 수정하지 않았다. 슬라이드마다 제목 · 핵심 문장 · 표/그림 경로 · 수치(등급). TuSimple 지표는 로컬 공식 스크립트 계산이며 리더보드 제출이 아니다.
> 2026-12-10 최종 수치. `python scripts/verify_claims.py`로 결과 파일과 대조한다.

## 섹션 A. 표준 벤치마크

### A1. 대회 데이터는 TuSimple이었다
파일 이름이 모두 일치하고, 공식 라벨로 대회 마스크를 거의 재현했다. 그래서 공식 지표로 다시 평가할 수 있게 됐다.
- 경로: `docs/dataset_identity.md`, `results/dataset_identity_overlay.json`
- 수치: 학습 3,626장 일치, 굵기 18 px 평균 Dice 0.9668, test 2,782장 1:1 (MEASURED)

### A2. 기존 모델의 공식 지표
Kaggle Dice만 있던 모델을 TuSimple Accuracy/FP/FN으로 평가했다. 논문 수치는 조건이 달라 참고용이다.
- 경로: `results/tusimple_comparison.md`
- 수치: Acc 0.9335 / FP 0.1081 / FN 0.1068, test Dice 0.7613 (사전 고정 τ 0.35; 선택 τ 0.30에서는 0.7609) (MEASURED, 단일 실행). Kaggle Private 0.75864 (RECORDED). 논문 Acc 93.02–96.64% (EXTERNAL)

## 섹션 B. 원인 분리

### B1. 결과를 보기 전에 판정 규칙을 고정했다
선택 split 0531에서 +0.010 이상이고 CI 하한이 0보다 클 때만 효과로 인정했다. test는 실행당 한 번 열었다.
- 경로: `docs/preregistration.md`, `docs/pre_unseal_check.md`
- 수치: 학습 3,268 / 선택 358 / 보고 2,782 (MEASURED)

### B2. 어떤 단일 변경도 기준을 넘지 못했다
모델 묶음 교체(E1)·손실·해상도·TTA 모두 "차이 불명"이었다. 조합 실험은 하지 않았다.
- 경로: `results/ablation.md`, `results/figures/ablation_test.png`
- 수치(0531 Δ, 단일 실행, MEASURED): E1 −0.0011, L1 +0.0075, L2 +0.0072, S1 −0.0034, T1 −0.0046

### B3. 선택 split의 1등이 test의 1등이 아니었다
0531에서 가장 높던 BCE+Dice는 test seed 3개 평균 Dice가 B0·E1보다 낮고 FN이 높았다. B0의 seed 범위(0531 Dice 0.0109)가 효과 문턱(0.010)과 같은 크기라, 작은 차이는 믿기 어렵다.
- 경로: `results/ablation_groups.json`, `results/figures/val_dice_curves.png`
- 수치(seed 3개, MEASURED): test Dice B0 0.7846 ± 0.0042, E1 0.7835 ± 0.0009, L1 0.7800 ± 0.0061. FN B0 0.0729, L1 0.0916

### B4. 어디서 실패하는가
먼 차선, 라벨 표기 차이, 가림, 바랜 노면이 반복해서 나타났다. AI 시각 판정이라 사람 확인이 필요하다.
- 경로: `results/failures/summary.md`, overlay `results/failures/blind/`(git 제외, 로컬)
- 수치(B0 하위 36장, 복수 태그): 먼 차선 26, 라벨 차이 24, 바랜 노면 20, 가림 20 (MEASURED, 단일 실행, AI 판정)

## 섹션 C. 일반화

### C1. CARLA: 높은 점수, 약한 근거
3클래스 U-Net의 val 점수는 높지만, 데이터가 주행 한 번이고 val 프레임이 학습 프레임 사이에 섞여 있다. 일반화 증거로 쓰지 않는다.
- 경로: `notebooks/carla_lane.ipynb`, `results/carla/val.json`, `split.json`
- 수치: DiceMulti 0.9238, 차선 평균 0.8865, val 101/129장이 학습 프레임 5프레임 이내 (MEASURED, 단일 실행)

### C2. CULane zero-shot: 다른 도로에서는 대부분 놓친다
TuSimple로만 학습한 모델을 CULane에 그대로 적용하면 두 모델 모두 Recall이 매우 낮고 야간은 거의 검출하지 못한다. TuSimple에서 FN이 낮았던 E1이 여기서는 B0보다 낮았다(seed 3개, 간격은 좁다).
- 경로: `results/culane/summary.md`, `docs/culane_results.md`, `docs/culane_preregistration.md`
- 수치(MEASURED, seed 3개, 비공식 F1): 전체 F1 B0 0.1547 ± 0.0333, E1 0.0886 ± 0.0252. normal B0 0.3016, E1 0.1869. night B0 0.0023, E1 0.0016. test 34,680장

## 섹션 D. 배포

### D1. 정확도와 속도
세 모델의 test Dice는 비슷하고 지연은 런타임에 따라 순서가 바뀌었다. 파라미터 수만으로 속도를 말할 수 없다.
- 경로: `results/deploy.md`
- 수치(forward만, RTX 4060 Laptop, MEASURED, 단일 실행): ONNX Runtime B0 7.37 ms, E1 6.08 ms, M1 5.12 ms / PyTorch FP32 B0 7.87, E1 7.75, M1 9.14 ms

### D2. ONNX 변환 확인과 NPU 검토
ONNX와 PyTorch 출력의 오차를 쟀다(허용 기준은 미리 정하지 않음, 선택 τ에서의 마스크 일치는 재지 않음). NPU 실행은 하지 않았고 확인할 항목만 정리했다.
- 경로: `results/deploy.md`, `docs/npu_notes.md`
- 수치(CUDA, 20장): 로짓 최대 절대오차 B0 0.0073, E1 0.0235, M1 0.0553, 부호가 다른 화소 3 / 11 / 11개 (MEASURED, 단일 실행)

## 섹션 E. 검증과 한계

### E1. 낮은 CULane 점수를 믿기 전에 두 가지를 확인했다
예측 코드를 TuSimple에 그대로 적용해 기존 점수가 나오는지 보고, F1을 다른 공개 구현으로도 계산했다. 둘 다 미리 적은 기준 안이었다. CULane 전용 패딩·좌표 역변환은 첫 번째 확인에 들어가지 않고, 두 번째는 공식 C++ 도구와의 대조가 아니다.
- 경로: `results/verification/tusimple_e2e.json`, `results/verification/culane_metric_crosscheck.md`
- 수치(MEASURED, 단일 실행): V1 차이 |ΔAcc| 0.000004, |ΔFP| 0.00009, |ΔFN| 0.00000 → 「일치」. V2 범주별·전체 |ΔF1| 최대 0.0013 → 「일치」

### E2. 무엇을 말할 수 없는가
효과를 확인한 단일 변경은 없고, CULane F1은 비공식 값이다. test 0601은 학습 주행과 인접하고, CARLA 검증 프레임도 인접하다. 실패 태그는 AI 판정이며, CULane 미세조정은 하지 않았고, seed는 3개다.
- 경로: `README.md` 한계 절, `docs/conclusions.md`
- 과정 전체: `docs/JOURNEY.md`, 수치별 근거: `docs/EVIDENCE.md`

