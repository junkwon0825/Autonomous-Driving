# 실험 기록

> 등급: MEASURED(이번 실행) / RECORDED(기존 기록) / EXTERNAL / PLANNED. 실패·효과 없음도 남긴다.

| 날짜 | ID | 내용 | 결과 | 등급 | 산출물 |
|---|---|---|---|---|---|
| 2026-11-16 | baseline | scratch U-Net 32–512, 288×512, BCE, AdamW, 학습 0313+0531 / 검증 0601, best epoch 3 | val Dice τ0.5 0.686 · τ0.35 0.715 (같은 split에서 선택) · Kaggle Public 0.75676 / Private 0.75864 | RECORDED | `results/baseline_metrics.csv`, `results/baseline_predictions/` |
| 2026-12-08 | P0 | 새 저장소 구성, baseline 코드 복사 (출처 junkwon0825/Autonomous-Driving `lane-segmentation/`, 마지막 변경 커밋 c2df282, 복사 시점 HEAD 1f68f91) | 신규 `tusimple.py` 단위 테스트 7개 통과(Linux, numpy). 기존 `test_core.py`(torch 필요)는 Windows .venv에서 확인 필요 | MEASURED | `tests/` |
| 2026-12-08 | P1-1 | 데이터 동일성: 파일명·폴더·수·해상도 대조 | 「강한 추정」 | MEASURED + EXTERNAL | `docs/dataset_identity.md` |
| 2026-12-08 | P0-note | 원격 Linux VM에서 torch 설치 시도 | 프록시 허용 목록에 PyTorch 인덱스 없음 → 실패. GPU 단계는 Windows에서 실행하기로 함 | MEASURED | — |
