# CLRNet CULane 평가 코드 (외부 단일 파일, 수정하지 않음)

- 출처: https://github.com/Turoad/CLRNet/blob/7269e9d1c1c650343b6c7febb8e764be538b1aed/clrnet/utils/culane_metric.py
- 커밋: `7269e9d1c1c650343b6c7febb8e764be538b1aed` (2022-07-03, 이 파일의 마지막 변경)
- 라이선스: Apache-2.0 (`LICENSE`는 같은 커밋의 저장소 루트 파일)
- 내려받은 날: 2026-12-10
- 용도: `scripts/verify_culane_metric.py`에서 우리 비공식 F1 재구현과 교차 확인. 공식 CULane C++ 도구가 아니다.
- 이 파일이 import하는 `p_tqdm`, `shapely`, `tqdm`은 `official=True` 경로에서 쓰이지 않는다. 검증 스크립트는 없을 때 빈 모듈로 대체한다.
