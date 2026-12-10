# 실험 기록

> 등급: MEASURED(이번 실행) / RECORDED(기존 기록) / EXTERNAL / PLANNED. 실패·효과 없음도 남긴다.

| 날짜 | ID | 내용 | 결과 | 등급 | 산출물 |
|---|---|---|---|---|---|
| 2026-11-16 | baseline | scratch U-Net 32–512, 288×512, BCE, AdamW, 학습 0313+0531 / 검증 0601, best epoch 3 | val Dice τ0.5 0.686 · τ0.35 0.715 (같은 split에서 선택) · Kaggle Public 0.75676 / Private 0.75864 | RECORDED | `results/baseline_metrics.csv`, `results/baseline_predictions/` |
| 2026-12-08 | P0 | 새 저장소 구성, baseline 코드 복사 (출처 junkwon0825/Autonomous-Driving `lane-segmentation/`, 마지막 변경 커밋 c2df282, 복사 시점 HEAD 1f68f91) | 신규 `tusimple.py` 단위 테스트 7개 통과(Linux, numpy). 기존 `test_core.py`(torch 필요)는 Windows .venv에서 확인 필요 | MEASURED | `tests/` |
| 2026-12-08 | P1-1 | 데이터 동일성: 파일명·폴더·수·해상도 대조 | 「강한 추정」 | MEASURED + EXTERNAL | `docs/dataset_identity.md` |
| 2026-12-08 | P0-note | 원격 Linux VM에서 torch 설치 시도 | 프록시 허용 목록에 PyTorch 인덱스 없음 → 실패. GPU 단계는 Windows에서 실행하기로 함 | MEASURED | — |
| 2026-12-08 | P0-win | Windows .venv (Python 3.12.14, torch 2.11.0+cu128, RTX 4060 Laptop 8GB), pytest | 25 passed. 추가 패키지 설치가 torch를 PyPI 2.15.0으로 바꿔 cu128 2.11.0으로 재설치함 | MEASURED | `results/pip_freeze.txt`, `results/logs/env_check.txt` |
| 2026-12-08 | P1-2 | 라벨 overlay 3,626장, 굵기 12–32 | 확정: k=18, 평균 Dice 0.9668, 테스트 2,782 1:1 | MEASURED | `results/dataset_identity_overlay.json` |
| 2026-12-08 | P1-4 | baseline 로컬 test Dice (τ 0.35 사전 고정, k=18 GT) | 0.7613 (Kaggle Private 0.75864 / Public 0.75676, RECORDED) | MEASURED, 단일 실행(seed 42 또는 1회) | `results/tusimple/baseline_test_dice_tau035.json` |
| 2026-12-08 | P1-5/6 | baseline 후처리 108조합(0601, F1 기준) → test 공식 평가 | Acc 0.9335 · FP 0.1081 · FN 0.1068 · F1 0.8925 · Dice 0.7609(τ 0.30). 후처리 3개 값이 격자 끝에서 선택(한계) | MEASURED, 단일 실행(seed 42 또는 1회) | `results/tusimple/baseline_*.json` |
| 2026-12-08 | note | `test_tasks_0627.json` 다운로드 404 | `test_label.json`으로 대체 | MEASURED | `data/tusimple/download_log.txt` |
| 2026-12-08 | P2-B0 | 기준(seed 42·7·2026) | 0531 Dice 0.7674 / test Dice 0.7846, Acc 0.9438 (3 seed 평균) | MEASURED | `results/ablation.md` |
| 2026-12-08 | P2-E1/L1/L2/S1/T1 | B0 대비 한 항목씩 | **사전 등록 효과 기준(+0.010)을 넘은 것 없음** → C1 미실시. 규칙상 선택은 L1 | MEASURED, 단일 실행(seed 42 또는 1회) | `results/phase2_composition.json`, `phase2_decisions.json` |
| 2026-12-08 | P2-seed | B0·E1·L1 seed 3개 | test Dice B0 0.7846, E1 0.7835, L1 0.7800 (0531에서 가장 높던 L1이 test에서는 가장 낮음) | MEASURED | `results/ablation_groups.json` |
| 2026-12-09 | P2-E0 | resnet34 scratch (test 개봉 후 실행, 0531만) | E1−E0 +0.0019, E0−B0 −0.0030, 둘 다 차이 불명 | MEASURED, 단일 실행 | `results/e0_sel0531.json` |
| 2026-12-09 | P2-fail | 0531 하위 36장 × B0·L1 블라인드 태깅 | 먼 차선·라벨 차이·가림·바랜 노면이 모두 자주 나타남 | MEASURED, AI 시각 판정(사람 검토 필요), 단일 실행(seed 42 또는 1회) | `results/failures/summary.md` |
| 2026-12-09 | P5-fail | onnxruntime-gpu 1.32.0 | CUDA 13 빌드라 CPU로 대체 실행됨 → 1.23.2로 낮춰 재측정 | MEASURED | `results/deploy_ort132_cpu_only.json` |
| 2026-12-09 | P5 | ONNX opset 17 + 지연 | `results/deploy.md` 참조 | MEASURED, 단일 실행(seed 42 또는 1회) | `results/deploy.json` |
| 2026-12-08 | P3 | CARLA 3클래스 U-Net, CE+Dice (seed 42) | val DiceMulti 0.9238, 차선 평균 0.8865. val 129장 중 101장이 학습 프레임 5프레임 이내 | MEASURED, 단일 실행 | `results/carla/` |
| 2026-12-08 | P4 | CULane 라벨·리스트·비공식 평가 코드 준비 | 이미지 없음 → 평가 안 함 | PLANNED | `docs/culane_plan.md` |
| 2026-12-09 | P2-T1-seed | 누락했던 T1 seed 7·2026 (test 개봉 후, 규칙대로) | test Dice 3 seed 0.7860 ± 0.0043, FN 0.0865 ± 0.0118. 판정 변화 없음 | MEASURED | `results/runs/T1_s*` |
| 2026-12-09 | POST-HOC | 기존 test 예측을 날짜 폴더(0530/0531/0601)별 재집계 | L1의 Dice 우위는 test 0531 폴더에서만(+0.0053), 0601에서는 −0.0192, FN은 전 폴더에서 증가. E1은 전 폴더 FN 감소. 판정 변화 없음 | MEASURED, 사후 분석 | `results/posthoc_by_folder.md`, `docs/posthoc_by_folder.md` |
| 2026-12-09 | P3-kaggle | Kaggle 업로드용 자기완결형 CARLA 노트북(영문, 저장소 코드 의존 없음) | 합성 데이터로 CPU 끝까지 실행 확인(파라미터 7,763,107, 기존 모델과 동일 구조). 실제 Kaggle 실행·공개는 아직 | MEASURED(실행 확인만) | `notebooks/carla_lane_kaggle.ipynb` |
| 2026-12-10 | P4-CULane | TuSimple 학습 B0·E1(seed 3개)을 CULane test 34,680장에 zero-shot 평가 (사전 등록 `docs/culane_preregistration.md`, 비공식 F1) | 전체 F1 B0 0.1547 ± 0.0333, E1 0.0886 ± 0.0252 → H2 「E1이 낮음」(간격 0.0063). night F1 약 0.002. 점검 범위에서 파이프라인 버그 미발견 | MEASURED | `results/culane/summary.md`, `docs/culane_results.md` |
| 2026-12-10 | V1 | CULane 예측 경로(전처리·infer·LUT)를 TuSimple test 2,782장에 적용 (B0 s42, 판정 기준 `bc3456f`에 먼저 커밋) | 「일치」: \|ΔAcc\| 0.000004, \|ΔFP\| 0.00009, \|ΔFN\| 0.00000. 배치 16에서 차선 좌표가 같은 이미지 2,274장, 배치 1에서는 2,782장 전부 | MEASURED, 단일 실행 | `results/verification/tusimple_e2e.json` |
| 2026-12-10 | V2 | B0 s42 P 예측을 CLRNet `culane_metric.py`(Apache-2.0)로도 채점 | 「일치」: \|ΔF1\| 최대 0.0013 (이미지 112장에서 TP/FP/FN이 다름). 좌표 GT가 비고 마스크에 차선이 있는 31장은 두 구현이 같게 처리. 공식 C++ 도구는 안 함 | MEASURED, 단일 실행 | `results/verification/culane_metric_crosscheck.md` |
