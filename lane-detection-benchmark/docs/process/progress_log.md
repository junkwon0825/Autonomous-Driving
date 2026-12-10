# 진행 기록 (야간 무인 실행, 2026-12-08 시작)

- 18:00 [main] Phase 0 시작: .venv(Python 3.12.14, uv 배포판) 생성, baseline ZIP·체크포인트 복사
- 18:07 [deep-reasoner] 사전 등록 기준(docs/preregistration.md) 작성 위임
- 18:30 [main] Phase 0 완료(pytest 30 passed). 동일성 확정(k=18, Dice 0.9668), 분할·누수 점검, 평가 코드 작성
- 18:43 [main] Phase 1 완료(baseline Acc 0.9335). 논문 수치 원문 확인은 [web-fetch]에 위임. Phase 2 seed 42 큐 백그라운드 시작
- 18:46 [web-fetch] CULane 공식 페이지·CARLA 예시 해법 원문 확인 위임. [main] CULane 평가 코드·계획, CARLA 다운로드(2.0GB, CC-BY-SA-4.0), deploy.py 작성
- 21:05 [main] Phase 2 seed 42 학습·0531 선택 완료. 효과 있는 요소 없음→C1 없음, best=L1. [deep-reasoner] test 개봉 전 점검(E1이 B0와 같은 원인 포함) 위임
- 21:30 [main] 개봉 전 점검 반영·커밋. seed 42 test 7건 + seed 7·2026 반복 큐 시작
- 00:20 [runner] 실패 사례 72장 블라인드 태깅 위임. [main] E0(사전 등록 §9 선택 실험)는 test 개봉 후라 0531 비교만 실행
- 00:30 [deep-reasoner] 결과 해석·최종 결론(docs/conclusions.md) 위임
- 00:50 [verifier] README·DECK_SUMMARY·conclusions·비교표 수치 독립 검증 위임
- 01:10 [main] 검증 지적 반영. 참고: verifier의 --help 실행으로 일부 스크립트가 실제 실행됨(결과 파일은 HEAD와 동일)
- 2026-12-09 [main] Phase 4 시작: 정션·pip install -e·pytest 39 통과, CULane test 압축 해제 시작. predict_culane.py·culane_predict.py·좌표 단위 테스트 작성(위임 없음: 소규모 직접 작업)
- 2026-12-09 [main] 데이터 점검 통과(누락 0, 마스크 1:1), 스모크 64장 OK. 큐(run_culane_queue.sh) 백그라운드 시작
- 2026-12-10 [main] 재부팅 후 재개: E1_s7_P 34,680개 완전성·해시 확인 → 재사용해 채점·집계, E1_s2026_P 실행, summarize_culane.py로 summary.md 생성
- 2026-12-10 [deep-reasoner] 낮은 F1의 버그 여부 점검 + H1·H2 판정·docs/culane_results.md 작성 위임
- 2026-12-10 [verifier] 커밋·push 전 CULane 수치·판정·문서 과장·커밋 대상 독립 검증 위임
- 2026-12-10 [main] 마무리 작업 시작(final/wrapup): pytest 43 passed, V1·V2 판정 기준을 실행 전에 results/verification/에 기록(지시서에 정해진 기준이라 위임 없음)
- 2026-12-10 [main] V1 실행(배치 16 판정 + 배치 1 진단): 「일치」(위임 없음: 직접 실행)
