# 고도화 과정 기록: 학부 과제에서 표준 벤치마크 연구로

> 날짜와 커밋 해시는 `git log`에서 가져왔다. 수치별 근거는 [EVIDENCE.md](EVIDENCE.md).
> 등급: MEASURED(이 저장소에서 실행) · RECORDED(기존 기록) · EXTERNAL(외부 문헌) · PLANNED(안 함). 표시가 없는 결과는 MEASURED다.

## 1. 출발점

학부 자동차 AI 수업 뒤 Kaggle *Lane Segmentation Challenge*에 참가했다. 당시 Public 점수는 0.69166이고 원본 코드는 남아 있지 않다(RECORDED).

PyTorch U-Net으로 다시 구현했다(`lane-segmentation/`, 2026-11-13 `69c7d31` ~ 2026-11-16 `c2df282`). 마감 후 제출 점수는 Public 0.75676 / Private 0.75864였다(RECORDED).

이때 남아 있던 한계 5개([PLAN.md](PLAN.md) §1):

| # | 한계 | 이후 한 일 | 남은 것 |
|---|---|---|---|
| ① | 점수 상승 원인을 분리하지 못함 | 한 항목씩 바꾼 비교 (Phase 2) | 기준을 넘은 변경 없음 |
| ② | 검증 그룹 1개 | 학습·선택·보고 분리, seed 3개 | 선택 split은 여전히 하루치 |
| ③ | 임계값 선택과 보고에 같은 데이터 사용 | 0531에서 고르고 TuSimple test로 보고 | test 일부가 학습·선택 주행과 인접 |
| ④ | 표준 지표·논문과 비교 불가 | TuSimple 공식 지표 (Phase 1) | 논문과 조건이 달라 참고 비교만 |
| ⑤ | 실패 유형 정량 분류 없음 | 하위 36장 태깅 | AI 판정, 사람 검토 전 |

## 2. Phase별 기록

Phase 0~3·5의 작업은 별도 저장소에서 한 뒤 이력을 보존해 이 저장소로 옮겼다([PR #2](https://github.com/junkwon0825/Autonomous-Driving/pull/2), `12f3e0c`, 2026-12-09).

### Phase 0·1 — 이 데이터는 무엇인가 (2026-12-08)

- **질문:** Kaggle 데이터가 TuSimple인가? 그렇다면 기존 모델의 공식 지표는?
- **한 일:** 파일 이름 대조, 공식 라벨을 선으로 그려 대회 마스크와 겹침 측정, 후처리 v1, 공식 평가 스크립트 실행.
- **미리 정한 규칙:** [preregistration.md](preregistration.md) §2(동일성 판정), 학습·평가 전에 커밋(`91c3e2e`).
- **결과:** 동일성 확정. 3,626장 이름 일치, 18 px에서 평균 Dice 0.9668, test 2,782장 1:1. 기존 모델 test Acc 0.9335 / FP 0.1081 / FN 0.1068(단일 실행).
- **실패·특이사항:** `test_tasks_0627.json`을 받지 못해(404) `test_label.json`을 썼다. 누수 점검에서 선택 split 0531의 7장이 test와 바이트 동일했다.
- **근거:** [dataset_identity.md](dataset_identity.md), `results/tusimple/`, 커밋 `5a0378a` `c543766` `ac9c25d` `3cc1ce4` `28c65dc`, PR #2.

### Phase 2 — 무엇이 성능을 바꾸는가 (2026-12-08 ~ 12-09)

- **질문:** 인코더, 손실, 입력 크기, TTA 중 어느 것이 효과가 있는가?
- **한 일:** B0 대비 한 항목씩 5개 비교, 선택 설정과 기준은 seed 3개 반복.
- **미리 정한 규칙:** 0531 mean Dice가 +0.010 이상이고 부트스트랩 95% CI 하한 > 0이면 「효과 있음」. test는 실행당 1회, 선택 파일을 커밋한 뒤에만.
- **결과:** 다섯 변경 모두 「차이 불명」. 조합 실험(C1)은 조건 미충족으로 하지 않았다. seed 3개 평균 test Dice는 B0 0.7846, E1 0.7835, L1 0.7800.
- **실패·뒤집힌 예상:** 0531 1등 L1이 test에서 우위를 보이지 못했다(§3). T1 seed 7·2026을 처음에 빠뜨려 test 개봉 후에 규칙대로 실행했다. 사전학습 분리 비교(E0)는 개봉 후라 0531에서만 했다.
- **근거:** `results/ablation.md`, `results/phase2_decisions.json`, [pre_unseal_check.md](pre_unseal_check.md), 커밋 `dc63c8a` `836790d` `7c50388` `2fb9b78` `db36799` `10061e8` `36ab6de` `a975232`, PR #2.

### Phase 3 — CARLA 데이터 (2026-12-08 ~ 12-09)

- **질문:** 같은 구조가 CARLA 3클래스 차선 데이터에서 동작하는가? Kaggle 노트북으로 정리할 수 있는가?
- **한 일:** 학습·평가 1회, 노트북 2종 작성(저장소용, Kaggle용 자기완결형).
- **미리 정한 규칙:** val 129장은 한 번만 평가.
- **결과:** val DiceMulti 0.9238, 차선 평균 0.8865(단일 실행).
- **실패·한계:** val 129장 중 101장이 학습 프레임 5프레임 이내라 일반화 증거가 아니다. 저자 예시 해법의 실제 Dice는 확인하지 못했다. Kaggle에서 실행·공개하지 않았다(PLANNED).
- **근거:** `results/carla/`, `notebooks/`, 커밋 `2fb9b78` `f1af472` (PR #2), `78c5e9e` ([PR #3](https://github.com/junkwon0825/Autonomous-Driving/pull/3), `8539fca`).

### Phase 5 — 배포 관점 (2026-12-08 ~ 12-09)

- **질문:** 정확도와 속도의 관계는? ONNX로 옮길 수 있는가?
- **한 일:** ONNX 변환, PyTorch·ONNX Runtime 지연 측정, 출력 오차 확인, NPU 검토 메모.
- **미리 정한 규칙:** 측정 방식(warmup 50, 200회, forward만). ONNX 오차의 허용 기준은 정하지 않았다.
- **결과:** ONNX Runtime B0 7.37 ms, E1 6.08 ms, M1 5.12 ms(RTX 4060 Laptop, 단일 세션). 런타임에 따라 속도 순서가 바뀌었다.
- **실패·특이사항:** onnxruntime-gpu 1.32.0이 CPU로 대체 실행돼 1.23.2로 다시 쟀다. NPU 실행은 하지 않았다.
- **근거:** `results/deploy.md`, [npu_notes.md](npu_notes.md), 커밋 `4287fa5` `2fb9b78`, PR #2.

### 사후 분석 — 왜 순위가 뒤집혔나 (2026-12-09)

- **질문:** L1의 우위는 test의 어디에서 사라졌나?
- **한 일:** 이미 나온 test 예측을 날짜 폴더별로 다시 집계. 새 학습·선택 없음.
- **미리 정한 규칙:** 사후 분석으로 표시하고 판정을 바꾸지 않는다.
- **결과:** L1의 Dice 우위는 test 0531 폴더에서만 보였고(+0.0053), 0601에서는 −0.0192였다. FN은 모든 폴더에서 늘었다. 원인은 가설 단계다.
- **근거:** [posthoc_by_folder.md](posthoc_by_folder.md), 커밋 `aac9fe6`, PR #3.

### Phase 4 — 다른 도로에서도 동작하는가: CULane (2026-12-09 ~ 12-10)

- **질문:** TuSimple로만 학습한 B0·E1이 CULane에서 추가 학습 없이 얼마나 동작하는가?
- **한 일:** test 34,680장 예측, 범주별 F1(비공식 재구현), seed 3개.
- **미리 정한 규칙:** [culane_preregistration.md](culane_preregistration.md)를 결과 전에 커밋(`1815a9a`). E1의 seed 3개가 모두 B0보다 낮으면 「E1이 낮음」.
- **결과:** 전체 F1 B0 0.1547 ± 0.0333, E1 0.0886 ± 0.0252 → 「E1이 낮음」(간격 0.0062). night F1 평균은 두 모델 모두 0.003 미만.
- **실패·특이사항:** 재부팅과 Git Bash 오류로 중단됐고, 완전성과 해시를 확인한 예측은 다시 쓰고 나머지를 실행했다. 31장은 좌표 GT가 비어 있는데 마스크에는 차선이 있었다. CULane 미세조정은 하지 않았다(PLANNED).
- **근거:** [culane_results.md](culane_results.md), `results/culane/`, 커밋 `1815a9a` `d4f7714` `60c5aa5` `038b42a`, [PR #4](https://github.com/junkwon0825/Autonomous-Driving/pull/4)(`17ca97c`).

### 마무리 — 검증 보강과 기록 (2026-12-10, 브랜치 `final/wrapup`)

- **질문:** CULane의 낮은 점수가 예측 코드나 채점 코드의 문제는 아닌가? 문서 수치가 결과 파일과 맞는가?
- **한 일:** V1(예측 경로를 TuSimple에 적용), V2(다른 F1 구현과 비교), 수치 자동 대조, 문서 정리. 새 학습 없음.
- **미리 정한 규칙:** V1 |ΔAcc| ≤ 0.001, |ΔFP|·|ΔFN| ≤ 0.002. V2 |ΔF1| ≤ 0.005. 실행 전에 결과 파일에 적고 커밋(`bc3456f`).
- **결과:** V1 「일치」, V2 「일치」(최대 |ΔF1| 0.0013).
- **근거:** `results/verification/`, 커밋 `c98c63c` `bc3456f` `137257f` `7e80bd9`. 실행 보고: [process/FINAL_REPORT.md](process/FINAL_REPORT.md).

## 3. 예상과 달랐던 것

1. **선택 split 1등이 seed 3개 비교에서 test Dice가 가장 낮았다.** 0531에서 가장 높던 L1은 seed 3개 평균 test Dice가 네 설정(B0·E1·L1·T1) 중 가장 낮았다. B0의 seed 간 0531 Dice 범위(0.0109)가 효과 문턱(0.010)과 같은 크기였다.
2. **다섯 변경 중 기준을 넘은 것이 0개였다.** 백본, 손실, 해상도, TTA 모두 「차이 불명」이었다. 「효과가 없다」가 증명된 것은 아니다.
3. **사전학습 인코더를 쓴 E1이 일반화에 도움이 되지 않았다.** TuSimple에서 차선 FN이 낮았던 E1이 CULane에서는 B0보다 낮았다. E1은 구조·정규화도 함께 바꾼 비교라 사전학습이 원인이라고 말할 수 없다.
4. **CULane 전체 F1이 0.15 안팎(B0)에 그쳤다.** 미리 적은 어려운 범주(night, shadow, no_line, dazzle_light)가 실제로 가장 낮았지만, 쉬운 normal도 0.30 수준이었다.

## 4. 검증을 어떻게 했나

| 방법 | 내용 | 근거 |
|---|---|---|
| 사전 등록 | 분할·지표·판정 문턱을 학습 전에 커밋. CULane도 결과 전에 커밋 | `91c3e2e`, `1815a9a` |
| test 1회 개봉 | 선택 파일이 커밋돼야 test가 실행됨. 결과가 있으면 다시 돌지 않음 | `scripts/run.py` |
| 개봉 전 점검 | 누수·판정 코드·예상 밖 결과를 별도 에이전트가 점검, 지적 반영 후 개봉 | [pre_unseal_check.md](pre_unseal_check.md), `836790d` |
| 독립 검증 | 작업에 참여하지 않은 에이전트가 문서 수치를 원본 파일에서 다시 계산 | [verification.md](verification.md) |
| 좌표 변환 겹쳐 보기 | CULane normal 범주 6장에 GT·예측 차선을 겹쳐 그리고 가로 거리를 잼(2026-12-10, 대화 세션의 Claude가 실행). GT와 짝이 맞는 예측 차선은 3–20 px, 큰 거리(82–121 px)는 보닛 오검출. 이미지는 라이선스 때문에 커밋하지 않고 수치만 남김 | `scripts/diag_culane/visual_overlay.py`, `results/verification/culane_visual_check.json` |
| V1 | CULane 예측 경로를 TuSimple에 적용해 기존 수치 재현. CULane 전용 패딩·좌표 역변환·h_samples는 범위 밖 | `results/verification/tusimple_e2e.json` |
| V2 | CULane F1을 CLRNet 구현과 대조. 공식 C++ 도구는 아님 | `results/verification/culane_metric_crosscheck.md` |
| 수치 대조 | `python scripts/verify_claims.py` (pytest에 연결) | `results/claims.json` |

검증 중 사고도 있었다. 검증 에이전트가 `--help`로 부른 스크립트가 실제로 실행됐다. 커밋된 결과 파일은 바뀌지 않았다([verification.md](verification.md) §0).

## 5. 작업 방식

- 본인: 목표와 계획([PLAN.md](PLAN.md)), 실행 지시서([process/](process/))의 작업 규칙, 승인(다운로드·push·병합·공개).
- AI 코딩 에이전트(Claude Code): 코드 작성과 실행, 문서 초안. 세부 판정 기준의 초안([preregistration.md](preregistration.md))과 개봉 전 점검, 수치 검증도 역할을 나눈 에이전트가 했다. 위임 내역은 [process/progress_log.md](process/progress_log.md)에 있다.
- 따라서 「독립 검증」은 작성에 참여하지 않은 에이전트의 검증이지 외부 사람의 검토가 아니다. 사람 검토가 필요한 항목(실패 태그 72장)은 남아 있다.

발표 자료: [deck/lane_segmentation_deck.pdf](deck/lane_segmentation_deck.pdf) (2026-12-10 최종본, PR #6).
