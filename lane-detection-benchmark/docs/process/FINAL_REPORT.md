# 마무리 실행 보고 (2026-12-10, 브랜치 `final/wrapup`)

> 지시서: [FINAL_PROMPT.md](FINAL_PROMPT.md). 새 학습은 하지 않았다. main 머지·PR 생성은 하지 않았다.

## 완료 / 실패

| 항목 | 상태 |
|---|---|
| V1 예측 경로 재현 | 완료, 「일치」 |
| V2 F1 구현 교차 확인 | 완료, 「일치」 (시간 제한 1시간 안) |
| D1 수치 자동 대조 | 완료, 189개 항목(파일 대조 185, 문서만 4) PASS |
| D2 과정 기록·README·결론 | 완료 |
| D3 pytest·커밋 대상 점검 | 완료 |
| 실패한 항목 | 없음 |

## V1·V2 판정과 수치 (MEASURED, 단일 실행)

기준은 실행 전에 결과 파일에 적고 커밋했다(`bc3456f`).

**V1** — CULane 예측 코드의 전처리·`infer`·LUT를 TuSimple test 2,782장에 적용 (B0 seed 42).

| 지표 | 재현값 | 기존값 | 차이 | 기준 |
|---|---:|---:|---:|---:|
| Accuracy | 0.941736 | 0.941740 | −0.000004 | 0.001 |
| FP | 0.089079 | 0.088989 | +0.000090 | 0.002 |
| FN | 0.075665 | 0.075665 | 0 | 0.002 |

- 배치 16(CULane 실행과 같음)에서는 차선 좌표가 기존 예측과 같은 이미지가 2,274장이었다. 배치 1로 하면 2,782장 모두 같았다.
- 검사에 들어가지 않은 것: 위쪽 패딩과 잘라내기, CULane 좌표 역변환, h_samples 260..710 고정.

**V2** — B0 seed 42 P 예측 34,680장을 우리 구현과 CLRNet 구현으로 채점.

- 전체 F1 0.1696 / 0.1703, 범주별·전체 |ΔF1| 최대 0.0013 (기준 0.005). crossroad FP는 874로 같다.
- 좌표 GT가 비고 마스크에 차선이 있는 31장(shadow 28, dazzle_light 3): 두 구현 모두 GT 0개로 보고 예측 9개를 FP로 센다.
- 공식 C++ 도구는 하지 않았다.

## 작업 중 발견해 고친 것

- **H2 간격 표기 오류:** 0.0063으로 적혀 있었다. 반올림한 값끼리 뺀 것이었다. 결과 파일 값은 0.0062다. 문서를 고치고 `culane_results.md`에 정정 줄을 남겼다. 판정은 같다. 과거 보고서 [PHASE4_REPORT.md](PHASE4_REPORT.md)는 당시 기록이라 0.0063 그대로다.
- **독립 검증(verifier) 지적:** 대조기가 같은 줄 안의 값 맞바꿈을 놓쳤다. 표 밖 위치는 라벨과 값을 함께 확인하게 고치고 테스트를 추가했다. V1의 검사 범위 문구, README의 실행 주의 목록, JOURNEY의 표현 두 곳도 고쳤다.

## 지시서 안에서 내린 판단

1. V2의 crossroad 기준은 지시서에 없어 「FP 개수의 상대 차 0.005 이하」로 실행 전에 정했다.
2. V1에 배치 1 진단을, V2에 31장 집계를 추가하고 각각 다시 실행했다. 판정 기준과 판정은 바뀌지 않았다.
3. `lane-segmentation/README.md`에는 같은 내용의 안내 줄이 이미 있어, 줄을 더하지 않고 그 줄을 「고도화 버전」 문구로 바꿨다.
4. 루트 README의 단락은 「Current Implementation」의 §5(Perception)로 넣었다.
5. JOURNEY 「작업 방식」은 지시서 문구보다 구체적으로 적었다. 세부 판정 기준 초안과 검증도 에이전트가 했다는 기록이 저장소에 있기 때문이다. **표현은 확인해 주기 바란다.**
6. `preregistration.md`는 옮긴 파일의 경로 한 곳만 고치고 그렇게 표시했다. `process/` 안의 과거 문서 본문은 바꾸지 않았다.
7. 좌표 변환 눈 확인(normal 6장)은 지시서에 적힌 사실로 옮겼다. 저장소에 산출물이 없어 이번 작업에서 검증하지 않았다.
   - 후속(2026-12-10, 병합 전 대화 세션): 실행 주체를 「사용자」에서 「대화 세션의 Claude」로 바로잡고, 재현 스크립트 `scripts/diag_culane/visual_overlay.py`와 수치 `results/verification/culane_visual_check.json`을 추가했다.
8. pip 설치는 하지 않았다. 내려받은 것은 CLRNet의 `culane_metric.py`와 `LICENSE`(커밋 `7269e9d`, Apache-2.0)다.

## 문서 변경 목록

- 새 문서: `docs/JOURNEY.md`, `docs/EVIDENCE.md`, `docs/process/README.md`, 이 보고서
- 갱신: `README.md`, `docs/conclusions.md`(CULane·V1·V2 절), `docs/DECK_SUMMARY.md`, `docs/EXPERIMENTS.md`, `docs/culane_results.md`(정정), 루트 `README.md`, `lane-segmentation/README.md`
- 이동: `OVERNIGHT_PROMPT.md`, `OVERNIGHT_REPORT.md`, `PHASE4_PROMPT.md`, `PHASE4_REPORT.md` → `docs/process/`, `_progress.md` → `docs/process/progress_log.md`
- 코드·결과: `scripts/verify_e2e_tusimple.py`, `verify_culane_metric.py`, `verify_claims.py`, `tests/test_claims.py`, `results/claims.json`, `results/verification/`, `third_party/culane_metric/`

## 확인 방법

```bash
python -m pytest -q
python scripts/verify_claims.py
```

## 남은 일 (사용자 몫)

1. 실패 태그 72장 사람 검토 (`results/failures/tags.csv`, overlay는 로컬 `results/failures/blind/`).
2. CARLA Kaggle 노트북 공개 여부 결정.
3. `final/wrapup`을 main에 합칠지 결정 (PR은 만들지 않았다).

## 마지막 커밋

이 보고서 직전의 작업 커밋은 `3f5b0fe`다. 이 보고서를 넣은 커밋은 `git log -1`로 확인한다.
