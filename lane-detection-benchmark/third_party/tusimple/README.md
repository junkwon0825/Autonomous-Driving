# TuSimple 공식 평가기

- `lane.py`: https://github.com/TuSimple/tusimple-benchmark `evaluate/lane.py` 원본 그대로 (SHA-256 `330b78724f621adbe8efdccbf4c920fe38a5f99074cab342e61103ccf479fcd9`, 2026-12-08 다운로드)
- `LICENSE`: 같은 저장소의 Apache License 2.0
- `lane_py3.py`: Python 3 실행용. 바뀐 것은 `lane_py3.diff`의 4곳(ujson→json, print 함수, 예외 메시지)뿐이며 지표 로직은 그대로
- 규칙 메모(코드에서 확인): 점 임계값 20px/cos(차선 기울기), 차선 매칭 0.85, 이미지당 `run_time` > 200ms 또는 예측 차선 수 > GT+2 이면 그 이미지는 Acc 0·FN 1, GT 차선이 5개면 가장 낮은 1개를 빼고 4개 기준
- 사용: `python third_party/tusimple/lane_py3.py <pred.json> <test_label.json>` (scikit-learn 필요)
- 자체 확인(MEASURED): 합성 GT 4차선을 24px로 그린 마스크 → 후처리 v1 → 평가 = Acc 1.0 / FP 0 / FN 0
