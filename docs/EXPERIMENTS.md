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
| 2026-12-08 | P1-4 | baseline 로컬 test Dice (τ 0.35 사전 고정, k=18 GT) | 0.7613 (Kaggle Private 0.75864 / Public 0.75676, RECORDED) | MEASURED | `results/tusimple/baseline_test_dice_tau035.json` |
| 2026-12-08 | P1-5/6 | baseline 후처리 108조합(0601, F1 기준) → test 공식 평가 | Acc 0.9335 · FP 0.1081 · FN 0.1068 · F1 0.8925 · Dice 0.7609(τ 0.30). 후처리 3개 값이 격자 끝에서 선택(한계) | MEASURED | `results/tusimple/baseline_*.json` |
| 2026-12-08 | note | `test_tasks_0627.json` 다운로드 404 | `test_label.json`으로 대체 | MEASURED | `data/tusimple/download_log.txt` |
