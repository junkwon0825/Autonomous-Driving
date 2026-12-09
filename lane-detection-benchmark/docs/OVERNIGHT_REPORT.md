# 야간 무인 실행 보고서 (2026-12-08 ~ 12-09)

> 최종판. 수치는 `results/` 파일에서 옮겼고 `docs/verification.md`에서 원본과 대조했다. 등급: MEASURED / RECORDED / EXTERNAL / PLANNED. TuSimple 지표는 로컬 공식 스크립트 계산이며 **리더보드 제출이 아니다.** git push·업로드는 하지 않았다.

## 한눈 요약

| Phase | 상태 | 한 줄 |
|---|---|---|
| 0 마무리 | 완료 | .venv, 테스트, 데이터 준비, 첫 커밋 |
| 1 TuSimple 표준 벤치마크 | 완료 | 데이터 동일성 확정, baseline 공식 지표 |
| 2 원인 분리 | 완료 | **효과 기준을 넘은 변경 없음** → 조합(C1) 미실시 |
| 5 배포 | 완료 | ONNX 일치 오차·지연 측정, NPU 메모(NPU 실행은 안 함) |
| 3 CARLA | 부분 | 학습·평가·노트북 완료. **저자 예시 해법의 실제 Dice는 확인 못 함** |
| 4 CULane | 준비만 | 라벨·목록·비공식 평가 코드. 이미지 없어 평가 안 함 |
| 6 문서 | 완료 | README, 결론, 덱 요약, 실험 기록, 검증 보고. pptx는 수정 안 함 |

**가장 중요한 결론:** 백본 교체·손실·해상도·TTA 어느 것도 사전에 정한 기준(선택 split Dice +0.010)을 넘지 못했다. 선택 split에서 1위였던 BCE+Dice(L1)는 test에서 우위가 재현되지 않았다. 자세한 해석은 `docs/conclusions.md`.

## 핵심 수치

### 데이터·baseline

| 항목 | 값 | 등급 | 파일 |
|---|---|---|---|
| 데이터 동일성 | 확정: 3,626 이름 일치, 굵기 18 px 평균 Dice 0.9668, test 2,782 1:1 | MEASURED | `results/dataset_identity_overlay.json` |
| baseline 로컬 test Dice (사전 고정 τ 0.35) | 0.7613 | MEASURED, 단일 실행 | `results/tusimple/baseline_test_dice_tau035.json` |
| Kaggle 점수 | Private 0.75864 / Public 0.75676 | RECORDED | 기존 기록 |
| baseline TuSimple | Acc 0.9335 / FP 0.1081 / FN 0.1068 / F1 0.8925 | MEASURED, 단일 실행 | `results/tusimple/baseline_test_eval.json` |

### Ablation (seed 3개 평균 ± 표준편차, MEASURED, `results/ablation_groups.json`)

| 설정 | 0531 Dice | test Dice | Acc | FP | FN | F1 |
|---|---:|---:|---:|---:|---:|---:|
| B0 기준 | 0.7674 ± 0.0055 | 0.7846 ± 0.0042 | 0.9438 ± 0.0018 | 0.0852 ± 0.0084 | 0.0729 ± 0.0039 | 0.9209 ± 0.0037 |
| E1 ResNet34 ImageNet | 0.7646 ± 0.0021 | 0.7835 ± 0.0009 | 0.9456 ± 0.0009 | 0.0827 ± 0.0076 | 0.0653 ± 0.0030 | 0.9259 ± 0.0028 |
| L1 BCE+Dice (규칙상 선택) | 0.7722 ± 0.0039 | 0.7800 ± 0.0061 | 0.9386 ± 0.0013 | 0.0860 ± 0.0056 | 0.0916 ± 0.0043 | 0.9112 ± 0.0041 |
| T1 좌우 반전 TTA | 0.7687 ± 0.0047 | 0.7860 ± 0.0043 | 0.9384 ± 0.0037 | 0.0925 ± 0.0056 | 0.0865 ± 0.0118 | 0.9105 ± 0.0080 |

L2·S1·M1·E0는 단일 실행이다(`results/ablation.md`, `results/e0_sel0531.json`). "가장 좋은 설정"은 정하지 않는다. 규칙상 이름은 L1이지만 우위의 근거가 아니다.

### 속도 (forward만, batch 1, 288×512, RTX 4060 Laptop, MEASURED, 1회 세션, `results/deploy.md`)

| 모델 | PyTorch FP32 ms | FP16 autocast ms | ONNX Runtime CUDA ms |
|---|---:|---:|---:|
| B0 | 7.87 | 5.47 | 7.37 |
| E1 | 7.75 | 8.53 | 6.08 |
| M1 | 9.14 | 12.16 | 5.12 |

### CARLA (MEASURED, 단일 실행)

val DiceMulti 0.9238, 차선 두 클래스 평균 0.8865. 주행 한 번의 데이터이고 val 129장 중 101장이 학습 프레임 5프레임 이내라 **일반화 성능이 아니다.** 강의 자료의 "0.9 이상"은 목표치(EXTERNAL)이며 저자의 실행 결과가 아니다.

## 결정과 근거

- 평가 설계를 결과를 보기 전에 커밋(`docs/preregistration.md`, 변경은 문서 끝 「변경 기록」). test 개봉 전에 별도 점검(`docs/pre_unseal_check.md`)을 받고 지적 두 가지를 고친 뒤 열었다.
- 후처리 선택 지표는 F1(공식 Acc는 여분 차선 벌점이 약함).
- 효과 있는 요소가 없어 C1을 만들지 않았다.
- E0(사전학습 분리)는 test를 연 뒤라 선택 split에서만 비교했다.
- CARLA 선택 split은 저자 val이 아니라 train 뒤쪽 연속 구간에서 떼었다.
- 데이터 이미지가 든 실패 overlay(`results/failures/blind/`)는 커밋하지 않았다.

## 실패·특이사항

- 패키지 설치가 CUDA torch를 PyPI 2.15.0으로 교체 → cu128 2.11.0 재설치, 버전 고정.
- onnxruntime-gpu 1.32.0은 CUDA 13용이라 CPU로 대체 실행됨 → 1.23.2로 재측정.
- **T1 seed 7·2026을 처음에 빠뜨렸다.** 결론 작성 중 발견해 test 개봉 후에 규칙대로 실행했다(설정·선택 변경 없음).
- **검증 에이전트가 `--help`로 스크립트를 부른 것이 실제 실행이 됐다**(summarize, deploy, check_identity, make_gt_masks, check_leakage). 커밋된 결과 파일은 바뀌지 않았고, git 제외 파일인 B0·E1 ONNX가 다시 만들어졌다. 선택 split 마스크는 비교할 해시가 없어 바이트 대조는 못 했다.
- `test_tasks_0627.json` 404 → `test_label.json` 사용.
- `rm -rf experiments/_smoke`가 권한에서 거부됨 → 삭제하지 않음(git 제외 폴더).
- 선택 split 0531의 7장이 test와 바이트 동일 → 7장 제외 값도 계산(결론 영향 거의 없음).
- 후처리 값 일부가 격자 끝에서 선택됨. test를 본 뒤라 격자를 넓히지 않았다.
- M1은 best epoch가 상한 15라 수렴 전일 수 있다.
- 실패 유형 태깅은 AI 판정 1회, 사람 검토 없음.

## 사용자 필요

1. `git push` (모든 커밋은 로컬에만 있다).
2. CARLA 노트북 Kaggle 공개 여부 결정. 공개 전에 경로를 Kaggle 입력 경로로 바꾸고 라이선스(CC-BY-SA-4.0) 표기를 확인.
3. CULane 테스트 아카이브 3개 수동 다운로드(`docs/culane_plan.md`).
4. 실패 태그 72장 사람 검토(`results/failures/blind/`, `tags.csv`).
5. 기존 20장 덱에 `docs/DECK_SUMMARY.md` 반영.

## 다음 할 일 3가지

1. 기존 test 예측을 날짜 폴더·차선 단위로 다시 집계해 L1의 0601 결손과 FN 증가를 분해(CPU, 사후 분석으로 표시).
2. 사전 등록 후 seed를 늘려(E0 포함) seed 변동 크기를 추정.
3. 실패 태그 사람 검토.

## 커밋

로컬 `main`. 이 보고서를 넣기 직전 커밋: `a975232`. 최종 해시는 `git log -1`로 확인한다.
