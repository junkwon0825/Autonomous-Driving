# Claude Code 실행 지시서 — 마무리 (검증 보강 · 과정 기록 · 증빙 정리)

> 2026-12-10 · 실행자: 노트북(Windows, RTX 4060 Laptop 8GB)의 Claude Code
> 실행 위치: `C:\projects\Autonomous-Driving\lane-detection-benchmark`, 브랜치 `final/wrapup` (main 17ca97c 기준, 이 파일이 첫 커밋)
> 사용자는 자리에 없을 수 있다. 질문하지 말고 규칙 안에서 판단하고, 판단을 기록하며 끝까지 진행한다.

## 목적
Phase 0~5는 끝났다(PR #2·#3·#4). 이번 작업으로 프로젝트를 닫는다.
1. **검증 보강:** CULane 결과의 마지막 의문 두 개를 닫는다. ① 예측 파이프라인 자체가 정상인가 ② 우리 F1 구현이 독립 구현과 같은 값을 내는가.
2. **과정 기록:** 학부 과제 → 표준 벤치마크 연구로 바뀐 과정을, 외부인이 GitHub만 보고 따라갈 수 있게 남긴다.
3. **증빙:** README·덱에 나오는 모든 수치가 어느 결과 파일·명령에서 나왔는지 표로 연결하고, 스크립트로 자동 대조한다.

## 0. 먼저 읽을 것
`README.md`, `docs/PLAN.md`, `docs/conclusions.md`, `docs/culane_preregistration.md`, `docs/culane_results.md`, `docs/PHASE4_REPORT.md`, `docs/DECK_SUMMARY.md`, `_progress.md`, `git log --oneline` 전체.

## 1. 환경
- `git fetch origin && git checkout final/wrapup` (작업 트리가 깨끗한지 먼저 확인. `data`·`experiments` 정션은 추적하지 않는 것이 정상)
- 가상환경 `C:\projects\lane-detection-benchmark\.venv` (torch 2.11.0+cu128) → `pytest -q` 통과 확인
- 데이터·체크포인트·CULane 예측: 정션 `data\`, `experiments\` (실체는 `C:\projects\lane-detection-benchmark\`)

## 2. 승인 / 금지
**승인:** 이 저장소 폴더 안 파일 생성·수정·`git mv`, `.venv`에 pip 설치, GitHub에서 **단일 소스 파일** 다운로드(라이선스 확인 후), `final/wrapup`에 커밋하고 **이 브랜치만** `git push origin final/wrapup`.
**금지:** main 직접 커밋·push·merge, PR 생성, 태그 push, 저장소 밖 파일 수정·삭제(다운로드 폴더 tar.gz 포함), CULane 이미지·마스크·오버레이 커밋(재배포 금지), Kaggle 업로드·공개, Kaggle 토큰 읽기·출력, 수치 지어내기, 새 학습(재학습 금지 — 이번 작업은 기존 체크포인트만 사용), 1 GB 이상 다운로드.

## 3. 순서

### V1. 파이프라인 end-to-end 재현 (~30분)
질문: `predict_culane.py`가 쓰는 추론·LUT·후처리 경로가 TuSimple에서 쓴 것과 같은가?
- `predict_culane.py`/`culane_predict.py`의 추론·후처리 함수를 **그대로** 사용해 TuSimple test 2,782장(1280×720, 16:9라 패딩 없음)을 B0_s42로 예측 → TuSimple JSON → `third_party/tusimple` 공식 lane.py로 채점.
- 기준값: 기존 `results/`의 B0 seed 42 test Accuracy 0.9417 / FP 0.0890 / FN 0.0757 (기록 파일에서 다시 읽어 비교).
- 판정(실행 전에 이 기준을 결과 파일에 먼저 적는다): |ΔAcc| ≤ 0.001, |ΔFP|·|ΔFN| ≤ 0.002 → 「일치」. 아니면 원인을 찾아 기록(수치를 맞추려고 코드를 결과 보고 고치지 않는다. 고쳤다면 무엇을 왜 고쳤는지 남긴다).
- 출력: `results/verification/tusimple_e2e.json`, 스크립트 `scripts/verify_e2e_tusimple.py`.

### V2. F1 구현 교차 확인 (~1시간, 1시간 넘으면 중단하고 기록)
질문: 우리 `evaluate_culane.py`의 F1이 독립 구현과 같은가?
- 널리 쓰이는 공개 Python 구현 1개를 고른다(예: CLRNet `clrnet/utils/culane_metric.py`, Apache-2.0 — 공식 C++ 도구와 같은 방식: 590×1640 캔버스, 굵기 30 선, IoU 0.5, 헝가리안 매칭). 라이선스를 확인하고 `third_party/culane_metric/`에 출처 URL·커밋·라이선스와 함께 둔다.
- B0_s42_P 예측으로 범주 9개(crossroad는 FP) + 전체 F1을 두 구현으로 계산해 나란히 비교.
- 판정 기준(먼저 적는다): 범주별 |ΔF1| ≤ 0.005 → 「일치」. 차이가 크면 어느 단계(보간, 선 굵기, 매칭, 빈 파일 처리)에서 갈리는지 찾는다.
- 앞서 보고된 「`.lines.txt`가 비었는데 마스크에는 차선이 있는 31장」이 두 구현에서 어떻게 처리되는지 함께 적는다.
- 공식 C++ 도구는 이번에 하지 않는다(빌드 환경 없음). 한계로 남긴다.
- 출력: `results/verification/culane_metric_crosscheck.json`·`.md`, 스크립트 `scripts/verify_culane_metric.py`.

### D1. 수치 자동 대조 (~40분)
- `scripts/verify_claims.py`: README·`docs/DECK_SUMMARY.md`에 나오는 **모든 핵심 수치**를 결과 파일에서 다시 읽어 문서 값과 비교하고 PASS/FAIL을 출력. 수치 목록은 `results/claims.json`에 (항목, 문서 위치, 값, 등급, 결과 파일, 키 경로) 형태로 둔다.
- 최소 포함: 데이터 동일성(3,626 · 0.9668 · 2,782), 기존 모델 Acc/FP/FN, ablation 표 전체, seed 반복 평균±표준편차, 사후 폴더 분석, CARLA DiceMulti, CULane 전체·범주별 F1과 H1·H2, 배포 지연·크기, V1·V2 결과.
- RECORDED(Kaggle 0.75676 등)·EXTERNAL(논문 수치)은 「파일 대조 불가 — 출처」로 표시만 한다.
- `tests/test_claims.py`로 pytest에 연결. FAIL이 나오면 **문서를 결과 파일에 맞게** 고친다(결과 파일을 고치지 않는다).

### D2. 과정 기록 (~1시간)
1. **정리:** 실행 지시서·보고서를 `docs/process/`로 `git mv` — `OVERNIGHT_PROMPT.md`, `OVERNIGHT_REPORT.md`, `PHASE4_PROMPT.md`, `PHASE4_REPORT.md`. 저장소 전체에서 링크를 grep해 고친다. `_progress.md`도 `docs/process/progress_log.md`로 옮긴다.
2. **`docs/JOURNEY.md` (고도화 과정 기록, 이 작업의 핵심 문서):**
   - 출발점(학부 Kaggle, 원본 코드 소실, RECORDED 점수)과 남아 있던 한계 5개(PLAN §1)
   - Phase별로: 질문 → 한 일 → 미리 정한 판정 규칙 → 결과(등급 표시) → 실패·뒤집힌 예상 → 근거 파일 · 커밋 · PR 번호(#2 #3 #4, 이번 브랜치)
   - 「예상과 달랐던 것」 섹션: 선택 1등 L1이 test 최하위, 0/5 통과, 사전학습 인코더가 일반화에 도움 안 됨, CULane F1 0.15
   - 「검증을 어떻게 했나」: 사전 등록, test 1회 개봉, 개봉 전 점검, 독립 검증, 좌표 변환 시각 확인(정상 범주 6장, 2026-12-10 대화에서 확인 — 이미지는 커밋하지 않음), V1·V2
   - 「작업 방식」: 계획·판정 규칙·승인·검증은 본인, 실행은 AI 코딩 에이전트(Claude Code)와 분담. 과장 없이 사실만.
   - 날짜·커밋 해시는 `git log`에서 가져온다. 기억으로 쓰지 않는다.
3. **`docs/EVIDENCE.md`:** 「주장 | 값 | 등급 | 결과 파일 | 만든 스크립트·명령 | 검증」 표. `results/claims.json`에서 생성해도 된다. 첫 줄에 `python scripts/verify_claims.py`로 한 번에 확인하는 법.
4. **`README.md` 최종판** (길이 250줄 이내):
   - 한 줄 요약 → 핵심 결과 표 4개(TuSimple 공식 지표 · ablation · CULane zero-shot · 배포) → 검증(V1·V2·claims) → 한계 → 재현 명령(Phase별 실제 명령, 데이터 준비 포함) → 저장소 지도 → JOURNEY·EVIDENCE 링크.
   - 한계에 반드시: 비공식 F1(공식 C++ 미사용), test 0601이 학습 주행과 인접, CARLA 검증 프레임 인접, 실패 태그는 AI 판정(사람 검토 전), CULane 미세조정 안 함, seed 3개.
5. `docs/conclusions.md`에 CULane·검증 절 추가, `docs/DECK_SUMMARY.md` 최종 수치로 갱신, `docs/EXPERIMENTS.md`에 V1·V2 줄 추가.
6. 저장소 루트(`..\README.md`): 인지(Perception) 부분에 `lane-detection-benchmark/` 한 단락 + 링크만 추가. `..\lane-segmentation\README.md` 맨 위에 「고도화 버전: ../lane-detection-benchmark」 안내 한 줄. 다른 내용·코드는 건드리지 않는다.

### D3. 마무리 (~20분)
- `pytest -q` 전부 통과, `python scripts/verify_claims.py` 전부 PASS.
- `git status`로 커밋 대상에 이미지·체크포인트·CULane 파생물이 없는지 확인(`git diff --stat origin/main`).
- `docs/process/FINAL_REPORT.md`: 완료/실패, V1·V2 판정과 수치(등급), 문서 변경 목록, 남은 일(사용자 몫: 실패 태그 72장 검토, Kaggle 노트북 공개 여부), 마지막 커밋 해시.
- 단계마다 커밋, 마지막에 `git push origin final/wrapup`. PR·머지는 하지 않는다.

## 4. 규칙
- 수치는 결과 파일에서만. MEASURED / RECORDED / EXTERNAL / PLANNED 구분. 단일 실행이면 명시.
- 판정 기준은 결과를 보기 전에 파일에 먼저 적는다.
- 같은 오류로 30분 이상 막히면 기록하고 다음 항목으로.
- 문서는 한국어, 짧은 문장, 과장 금지(「최초」「완벽」「SOTA」 금지).
