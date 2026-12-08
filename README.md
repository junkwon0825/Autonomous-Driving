# Lane Detection Benchmark — 차선 분할 고도화

학부 Kaggle *Lane Segmentation Challenge* 재현 프로젝트를 **표준 벤치마크(TuSimple) 기반 차선 인지 연구**로 확장한다.
성능 숫자 하나가 아니라 **표준 지표 · 원인 분리 실험 · 도메인 일반화 · 배포 가능성**을 증명하는 것이 목표다. 계획: [docs/PLAN.md](docs/PLAN.md)

## 출처 (baseline)

- 원 저장소: `junkwon0825/Autonomous-Driving` 의 `lane-segmentation/`
- 복사 기준 커밋: 해당 폴더 마지막 변경 `c2df282` (복사 시점 저장소 HEAD `1f68f91`), 원 저장소는 수정하지 않음
- baseline 결과(RECORDED): 검증 0601 Dice τ0.5 0.686 / τ0.35 0.715, Kaggle(마감 후) Public 0.75676 · Private 0.75864

## 진행 상태

| Phase | 내용 | 상태 |
|---|---|---|
| 0 | 저장소·구조·baseline 복사 | 완료 (Windows에서 `scripts/run_phase0_check.ps1`로 torch 테스트 확인 필요) |
| 1-1 | Kaggle 데이터 = TuSimple? | **강한 추정** — [docs/dataset_identity.md](docs/dataset_identity.md) |
| 1-2~5 | 공식 라벨·평가기, 후처리 v1, 공식 지표 평가, 논문 비교 | 계획 [docs/phase1_plan.md](docs/phase1_plan.md), 승인 대기 |
| 2–6 | Ablation · CARLA Kaggle 노트북 · CULane · 배포 · 문서 | 예정 |

## 구조

```
src/lane_segmentation/   baseline(data, model, train, evaluate, submission) + tusimple.py(라벨 변환·후처리 v1)
scripts/                 predict_tusimple.py, check_label_overlay.py, *.ps1
configs/  tests/  docs/  results/     data/ · experiments/ 는 git 제외
```

## 원칙

수치는 실행 결과 파일에서만 · MEASURED/RECORDED/EXTERNAL/PLANNED 구분 · 한 번에 한 변수만 바꿔서 효과 주장 · 임계값은 보고용 split에서 고르지 않음 · 실패도 [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md)에 기록
