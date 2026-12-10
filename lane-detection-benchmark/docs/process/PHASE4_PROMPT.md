# Claude Code 실행 지시서 — Phase 4 CULane zero-shot 평가

> 2026-12-09 · 실행자: 노트북(Windows, MSI Katana 17, RTX 4060 Laptop 8GB)의 Claude Code
> 실행 위치: `C:\projects\Autonomous-Driving\lane-detection-benchmark` (GitHub 기준 저장소), 브랜치 `phase4/culane`
> 사용자는 자리에 없을 수 있다. 질문하지 말고 아래 규칙 안에서 판단하고, 판단을 기록하며 끝까지 진행한다.

## 0. 먼저 읽을 것
1. `docs/culane_preregistration.md` — **이 문서가 판정 규칙이다. 결과를 본 뒤 바꾸지 않는다.** 바꿔야 하면 문서 끝 「변경 기록」에 이유와 시점(결과 확인 전/후)을 남긴다.
2. `docs/culane_plan.md`, `src/lane_segmentation/culane.py`, `src/lane_segmentation/tusimple.py`, `scripts/evaluate_culane.py`
3. `docs/posthoc_by_folder.md` (왜 차선 단위 지표를 주 지표로 삼는지)

## 1. 환경 (이미 있는 것)
- 데이터·체크포인트는 **이전 독립 저장소**에 있다: `C:\projects\lane-detection-benchmark\data`, `C:\projects\lane-detection-benchmark\experiments`
- 다운로드 완료 파일(`C:\Users\Admin\Downloads`): `driver_37_30frame.tar.gz`(1,117,216,977 B), `driver_100_30frame.tar.gz`(5,099,277,019 B), `driver_193_90frame.tar.gz`(4,507,915,856 B), `laneseg_label_w16_test.zip`(135,783,037 B)
- CULane 목록·학습 라벨은 이미 `C:\projects\lane-detection-benchmark\data\culane\list\` 등에 풀려 있다.
- 가상환경: `C:\projects\lane-detection-benchmark\.venv` (torch 2.11.0+cu128, 버전 고정)

## 2. 승인 / 금지
**승인:** 이 저장소 폴더 안 파일 생성·수정, 디렉터리 정션 생성, 다운로드 폴더의 위 4개 파일 압축 해제(원본 보존), `.venv`에 필요한 pip 설치, `phase4/culane` 브랜치에 커밋하고 **이 브랜치만** `git push origin phase4/culane`.
**금지:** main에 직접 커밋·push·merge, 다른 폴더 파일 수정·삭제(다운로드 폴더의 tar.gz 포함), CULane 이미지·마스크·예측 overlay 커밋(라이선스: 재배포 금지), 수치 지어내기, 추가 다운로드(5 GB 이상 금지, CULane train/val 금지).

## 3. 순서

### 3-1. 준비 (~30분)
1. `git status` 확인 후 `git checkout phase4/culane` (원격에 있음, 사전 등록 문서가 첫 커밋).
2. 정션: 저장소 폴더에서 `cmd /c mklink /J data C:\projects\lane-detection-benchmark\data`, `cmd /c mklink /J experiments C:\projects\lane-detection-benchmark\experiments` → `git status`에 `data`·`experiments`가 보이면 `.gitignore`에 슬래시 없는 `data`, `experiments` 줄을 추가한다(정션은 git에서 디렉터리가 아니라 링크로 보일 수 있음).
3. `.venv` 활성화 → `pip install -e .` (이 폴더 기준으로 다시 연결) → `pytest -q` 통과 확인.
4. 압축 해제(Windows 내장 tar): `tar -xzf <tar.gz> -C data\culane` 3개, `tar -xf laneseg_label_w16_test.zip -C data\culane` (또는 Expand-Archive). 풀린 경로가 `list/test.txt`의 상대 경로(`/driver_37_30frame/...jpg`)와 맞는지 확인.
5. 검증: test.txt 34,680개 이미지와 `.lines.txt`가 모두 있는지, 범주 목록 9개 합계가 34,680인지, w16 마스크가 test 이미지와 1:1인지 → `results/culane/data_check.json`. 빠진 파일이 있으면 개수와 예시를 적고 그대로 진행(사전 등록 §7).

### 3-2. 예측 코드 (~40분)
- `scripts/predict_culane.py` 작성: 사전 등록 §4의 P(주)와 S(민감도)를 옵션으로. 입력 체크포인트·`selection.json`의 `postprocess`·`tau_dice`를 그대로 사용. 출력은 `<pred_root>/driver_xxx/<clip>.MP4/<frame>.lines.txt` (점은 "x y" 쌍, 공백 구분) + 이미지별 Dice CSV + 처리 시간.
- 좌표 변환 단위 테스트를 `tests/`에 추가(합성 차선: CULane 좌표 → P 변환 → 후처리 → 역변환 후 오차가 작아야 함). 테스트가 통과한 뒤에만 실제 평가.
- 예측 파일은 `experiments/culane_pred/<run>_<P|S>/`(git 제외)에 둔다.

### 3-3. 실행 (~4시간, GPU 한 번에 하나, 백그라운드 + 로그 확인)
- 순서: B0_s42(P) → E1_s42(P) → B0_s42(S) → B0_s7, B0_s2026, E1_s7, E1_s2026 (P).
- 실행마다 `scripts/evaluate_culane.py` + Dice 집계 → `results/culane/<run>_<P|S>.json`.
- 끊기면 기존 예측 재사용(사전 등록 §7).

### 3-4. 정리 (~40분)
- `results/culane/summary.md`: 범주별 F1·Dice (모델별 seed 3개 평균 ± 표준편차), 전체 F1, Crossroad FP, S vs P(B0_s42), 처리 시간.
- `docs/culane_results.md`: 사전 등록 H1·H2 판정을 규칙 그대로, 해석은 가설로 구분. 대표 실패 범주를 말로 설명(이미지는 커밋하지 않음).
- `docs/EXPERIMENTS.md` 한 줄 추가, `README.md` 진행 표의 Phase 4 갱신, `docs/DECK_SUMMARY.md`의 「C2. CULane」을 측정값으로 갱신.
- 마지막에 `docs/PHASE4_REPORT.md`: 완료/실패, 핵심 수치(등급 포함), 특이사항, 다음 일 3개, 마지막 커밋 해시.
- 커밋은 단계마다, 마지막에 `git push origin phase4/culane`. PR 생성·머지는 하지 않는다.

## 4. 규칙 (요약)
- 수치는 결과 파일에서만. 단일 실행이면 명시. MEASURED / EXTERNAL / PLANNED 구분.
- 같은 오류로 30분 이상 막히면 기록하고 다음 항목으로.
- 같은 이미지를 두 번 이상 다른 설정으로 보고 「좋은 쪽」을 고르지 않는다. 주 분석은 P 하나다.
