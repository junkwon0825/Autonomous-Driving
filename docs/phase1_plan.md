# Phase 1 계획 — TuSimple 표준 벤치마크화

> 작성 2026-12-08 · 상태: **승인 대기** · 선행: Phase 0 완료, Phase 1-1 판정 「강한 추정」 ([dataset_identity.md](dataset_identity.md))

## 0. 핵심 결정

| 결정 | 내용 | 이유 |
|---|---|---|
| 이미지 재다운로드 안 함 | Kaggle ZIP 이미지를 그대로 사용, **라벨·평가기만** 받음 | 파일명·구성·수 일치, 전체 TuSimple은 수 GB~20 GB대 |
| 평가 지표 | 공식 `lane.py`의 Accuracy · FP · FN (+ F1 = 2·TP/(2·TP+FP+FN), 차선 단위) | 논문과 같은 기준. 지표 재구현 안 함 |
| 보고 데이터 | **TuSimple test 2,782장** (`test_label.json`) | 임계값·후처리 선택에 쓰지 않은 데이터 |
| 선택 데이터 | 임계값·후처리 파라미터는 **0531(358장)** 에서 선택 | 논문 관행 분할(학습 3,268 / 검증 358)과도 맞음 |
| 표기 | "로컬에서 공식 스크립트로 계산" — 리더보드 제출 아님 | 과장 방지 |

## 1. 다운로드 목록 (사용자 승인 필요)

| # | 파일 | 용도 | 출처 후보 | 크기 | 라이선스 |
|---|---|---|---|---|---|
| 1 | `label_data_0313.json`, `label_data_0531.json`, `label_data_0601.json` | 동일성 확정(overlay), 학습 라벨 | ① 공식: github.com/TuSimple/tusimple-benchmark/issues/3 의 train_set 링크 ② HF 미러 `huggingface.co/datasets/dhbloo/TuSimple` (0531 = 427 kB 확인) | 합계 수 MB (추정) | 저장소 Apache-2.0 (ecosyste.ms 메타데이터 기준, 원문 LICENSE 직접 확인 필요) |
| 2 | `test_tasks_0627.json`, `test_label.json` | 테스트 h_samples, 공식 평가 정답 | 위와 동일 | 수 MB (추정) | 동일 |
| 3 | `evaluate/lane.py` | 공식 평가기 | github.com/TuSimple/tusimple-benchmark | < 10 kB | 동일 |
| (선택) 4 | `train_set.zip` | 이미지 해시로 100% 확정 | 공식 issues/3 링크 | 약 10 GB (2차 출처 기재) | 동일 |

- 우선 1–3만 받는다 (총 수십 MB 이하 예상). 4는 overlay 대조가 애매할 때만.
- HF 미러를 쓰면 공식 파일과 줄 수·`raw_file` 집합을 대조해 미러 무결성을 기록한다.
- `lane.py`는 Python 2 시절 코드일 수 있음 → `third_party/tusimple/`에 **원본 그대로** 두고, Python 3 호환 수정이 필요하면 diff를 `docs/EXPERIMENTS.md`에 남긴다(지표 로직은 수정 금지).

## 2. 작업 순서와 검증 기준

| 단계 | 내용 | 산출물 | 통과 기준 | 실행 위치 | 예상 시간 |
|---|---|---|---|---|---|
| 1-2a | 파일 확보·해시 기록 | `data/tusimple/*.json`, `third_party/tusimple/lane.py`, `docs/downloads.md` | 줄 수: 학습 3,626, 테스트 2,782 | 어디서나 | 10분 |
| 1-2b | 동일성 확정: `scripts/check_label_overlay.py` (굵기 16–28) | `results/dataset_identity_overlay.json` | 학습 3,626 이름이 모두 Kaggle 마스크와 매칭 + 최적 굵기 평균 Dice ≥ 0.95 → 「확정」 | CPU | 20분 |
| 1-2c | 테스트 대응: `test_tasks_0627.json` raw_file ↔ Kaggle 테스트 2,782 | 같은 json에 기록 | 1:1 대응 | CPU | 5분 |
| 1-2d | (보너스) `test_label.json`을 최적 굵기로 그려 baseline의 **로컬 테스트 Dice** 계산 | `results/local_test_dice.json` | Kaggle Private 0.75864와 근접하면 평가 파이프라인 검증 (차이는 그대로 보고) | GPU | 15분 |
| 1-3 | 후처리 v1 (`src/lane_segmentation/tusimple.py`, 구현·단위 테스트 7개 통과) | — | 0531에서 공식 Acc 기준으로 threshold·gate·min_points 소규모 그리드 선택 | GPU 1회 추론 + CPU | 1시간 |
| 1-4 | 공식 평가: baseline(scratch U-Net, 기존 체크포인트) | `results/tusimple/baseline_test_pred.json`, `results/tusimple/baseline_test_eval.json` | 2,782줄, lane.py 정상 종료 | GPU | 20분 |
| 1-5 | 비교표: 논문 수치는 원문 표를 직접 열어 확인한 것만 | `results/tusimple_comparison.md` | 각 행에 출처 링크 | — | 30분 |

**주의 (체크포인트 오염):** 기존 체크포인트는 0313+0531로 학습, 0601로 early stopping 했다. 그래서 0531에서 후처리를 고르면 학습 데이터 위에서 고르는 셈이다. 1-4의 baseline 행은 「0601에서 선택」으로 두고, Phase 2부터는 **학습 0313+0601 / 선택 0531 / 보고 test**로 다시 학습해 깨끗하게 맞춘다.

## 3. 후처리 v1 설계 (구현됨, 실데이터 미검증)

1. 확률맵을 원본 1280×720으로 업샘플 → 임계값 τ로 이진화
2. 각 h_sample 행(±2행 띠)에서 폭 ≥ 4 px인 run의 중심 x 추출
3. 아래(가까운 곳)→위로 진행하며 최근 점들의 1차 외삽 위치에 가장 가까운 중심을 트랙에 연결 (게이트 40 px, 놓친 행 수에 비례해 확대, 6행 연속 놓치면 종료)
4. 점 5개 미만 트랙 제거, 가장 긴 5개 유지, x = f(y) 2차 다항식 피팅, 관측 범위 안에서만 출력 (밖은 −2)
5. 알려진 약점: 합류부(Y자)·교차 차선, 바랜 차선으로 끊긴 트랙 분리 → v2(인스턴스 출력) 검토 근거로 기록

## 4. 리스크

| 리스크 | 대응 |
|---|---|
| Kaggle 마스크가 TuSimple 라벨과 다른 방식으로 그려짐 | overlay Dice로 판정, 불일치면 「불일치」로 기록하고 TuSimple 평가는 참고치로만 |
| 공식 lane.py의 런타임 패널티(이미지당 시간 상한) | `run_time`은 실측 기록, 패널티 적용 여부를 결과에 명시 |
| 이진 분할 → 인스턴스 변환 손실로 Acc가 낮게 나옴 | 그 자체가 결과. Dice 대비 Acc 차이를 「분할 품질 vs 차선 인지 품질」 분석으로 활용 |
| 이 클라우드 세션은 GPU 없음 | GPU 단계는 노트북 Windows(.venv, MSI Katana 17 · RTX 4060 Laptop)에서 실행 — 명령은 `scripts/run_phase1.ps1`로 제공 |

## 5. Phase 1 종료 시 보고 항목

동일성 판정(확정/불일치) · overlay Dice · 로컬 테스트 Dice vs Kaggle · baseline TuSimple Acc/FP/FN/F1 · 실패/특이사항 → 결과 보고 후 멈춤 (Phase 2 승인 대기)
