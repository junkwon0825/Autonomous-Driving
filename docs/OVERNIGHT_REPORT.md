# 야간 무인 실행 보고서 (2026-12-08)

> 진행 중. 마지막 갱신: Phase 1 완료 시점. 수치는 모두 `results/` 파일에서 옮겼다. 등급: MEASURED / RECORDED / EXTERNAL / PLANNED.

## 한눈 요약

| Phase | 상태 |
|---|---|
| 0 마무리 | 완료 (.venv, pytest, 데이터 준비, 첫 커밋) |
| 1 TuSimple 표준 벤치마크 | 완료 |
| 2 원인 분리 | 진행 중 |
| 5 배포 | 대기 |
| 3 CARLA | 대기 |
| 4 CULane 준비 | 대기 (라벨·리스트 복사까지 함) |
| 6 문서 | 대기 |

## 핵심 수치 (Phase 1, MEASURED)

| 항목 | 값 | 파일 |
|---|---|---|
| 데이터 동일성 | 확정: 3,626 이름 일치, 굵기 18 px 평균 Dice 0.9668, test 2,782 1:1 | `results/dataset_identity_overlay.json` |
| baseline 로컬 test Dice (τ 0.35) | 0.7613 | `results/tusimple/baseline_test_dice_tau035.json` |
| Kaggle 점수 (RECORDED) | Private 0.75864 / Public 0.75676 | 기존 기록 |
| baseline TuSimple test (단일 실행) | Acc 0.9335 / FP 0.1081 / FN 0.1068 / F1 0.8925(파생) | `results/tusimple/baseline_test_eval.json` |
| run_time | 평균 46.8 ms, p95 51.4 ms, 200 ms 초과 0 | 같은 파일 |

로컬 Dice와 Kaggle 점수 차이는 +0.003(Private), +0.005(Public)이다. 원인 후보(확인하지 않음): 정답 마스크 생성 방식 차이(우리 래스터 vs Kaggle 마스크, 학습셋 overlay Dice 0.967), Kaggle public/private 분할 미상.

## 결정과 근거
- 평가 설계는 결과를 보기 전에 `docs/preregistration.md`로 커밋했다(커밋 91c3e2e). 후처리 선택 지표는 F1(공식 Acc는 여분 차선에 벌점이 약해서)로 정해, `phase1_plan.md`의 「Acc 기준」을 대체했다.
- Python은 `C:\Users\Admin\.local\bin\python3.12.exe`(uv 배포판)로 `.venv`를 만들었다. conda는 건드리지 않았다.
- 사전학습 가중치는 저장소 안 `data/cache/hf/`에 받도록 `HF_HOME`을 지정했다.

## 실패·특이사항
- 패키지 추가 설치가 CUDA torch를 CPU판 2.15.0으로 교체 → cu128 2.11.0 재설치, `requirements.txt`에 버전 고정.
- `test_tasks_0627.json` 404 → `test_label.json` 사용.
- `rm -rf experiments/_smoke`가 든 명령이 권한에서 거부됨 → 삭제하지 않음(git 제외 폴더, 남아 있어도 무방).
- 선택 split 0531의 7장이 TuSimple test와 바이트 동일 → 전체 2,782장과 7장 제외 2,775장을 함께 보고.
- baseline 후처리의 gate·min_points·band가 격자 끝에서 선택됨.

## 사용자 필요
- git push, Kaggle 노트북 공개·제출 (하지 않음)
