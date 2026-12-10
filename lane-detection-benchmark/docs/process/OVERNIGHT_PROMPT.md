# 야간 무인 실행 지시서 — Lane Detection Benchmark (Phase 0 마무리 → 6)

> 작성 2026-12-08 · 실행자: 이 노트북(Windows, MSI Katana 17, RTX 4060 Laptop 8GB)의 Claude Code
> 사용자는 자리에 없다. 질문하지 말고, 아래 규칙 안에서 스스로 판단하고, 판단한 내용을 기록하며 끝까지 진행한다.

## 0. 먼저 읽을 것
1. `docs/PLAN.md` (원 계획서, 작업 규칙 §5) — 단 「각 Phase마다 승인 후 진행」 규칙은 **오늘 밤에 한해 아래 §2의 사전 승인으로 대체**한다.
2. `docs/dataset_identity.md`, `docs/phase1_plan.md`, `docs/EXPERIMENTS.md`, `third_party/tusimple/README.md`
3. 하드웨어 정정: 계획서의 「RTX 3060 12GB」는 틀렸다. 실제는 **RTX 4060 Laptop 8GB**. 모든 기록에 실제 값 사용.

## 1. 현재 상태 (2026-12-08 17:50 기준)
- 저장소: `C:\projects\lane-detection-benchmark` — `git init`만 됨, **커밋 0개**. `.git` 안의 임시파일 `tBsCw5G`는 지워도 됨.
- baseline 원본(읽기 전용, 절대 수정 금지): `C:\projects\Autonomous-Driving\lane-segmentation`
  - 데이터 ZIP `data\lanesegmentationchallenge.zip` (SHA-256 22f5aeb5…1441), 풀린 폴더 `data\raw\lanesegmentationchallenge\`
  - baseline 체크포인트 `experiments\kaggle-unet-bce\best.pt` (학습 0313+0531 / 검증 0601, epoch 3)
  - CULane 라벨만 있음: `data\raw\downloads\laneseg_label_w16.tar.gz`, `list.tar.gz` (이미지 없음)
- 새 저장소에 이미 있는 것: baseline 코드(`src/lane_segmentation/`), `tusimple.py`(파일명 매핑·라벨 래스터화·후처리 v1), `tests/test_tusimple.py`(7개 통과), `scripts/predict_tusimple.py`, `scripts/check_label_overlay.py`, `scripts/download_tusimple_labels.ps1`, 공식 평가기 `third_party/tusimple/lane_py3.py`(원본 lane.py + py3 최소 수정, 합성 데이터로 Acc 1.0 확인)
- Phase 1-1 판정: **강한 추정**(Kaggle 데이터 = TuSimple). 확정은 라벨 overlay로.
- 디스크 여유 약 100 GB.

## 2. 오늘 밤 사전 승인 / 금지
**승인됨 (묻지 말고 진행):**
- 저장소 안의 파일 생성·수정·삭제, 로컬 git 커밋(Phase마다 1회 이상)
- `.venv` 생성과 pip 설치 (requirements.txt + segmentation-models-pytorch, timm, onnx, onnxruntime-gpu 또는 onnxruntime, matplotlib, pandas, opencv-python, shapely, scipy, kaggle, nbformat 등 필요한 것)
- 다운로드: TuSimple 라벨 JSON(`scripts/download_tusimple_labels.ps1`, 수 MB), 사전학습 가중치(ImageNet, smp/timm가 받는 것), Kaggle 데이터셋 `thomasfermi/lane-detection-for-carla-driving-simulator`(단 `C:\Users\Admin\.kaggle\access_token`(새 KGAT 토큰 방식) 또는 `kaggle.json`이 있을 때만, 5 GB 이하일 때만. 토큰 내용은 읽어서 출력·기록·커밋하지 말 것. 최신 `kaggle` 패키지를 설치해야 access_token을 읽는다)
- baseline 저장소에서 **복사**(데이터 ZIP·체크포인트·CULane 라벨 tar)

**금지 (하지 말고 보고서에 「사용자 필요」로 남김):**
- git push, GitHub/Kaggle/외부 업로드, Kaggle 노트북 공개·대회 제출
- 저장소 밖 파일 수정·삭제 (baseline 저장소 포함), WSL·Docker·conda·시스템 설정 변경, 전원/절전 설정 변경
- 5 GB 초과 다운로드, CULane 이미지 다운로드(구글 드라이브 수동), 로그인·자격증명 입력
- 수치 지어내기. 외부 논문 수치는 원문(논문 PDF 표 또는 저자 저장소)을 직접 열어 확인한 것만, 링크와 함께.

## 3. 작업 규칙 (PLAN §5 요약 + 무인 실행 규칙)
- 등급 표기: MEASURED / RECORDED / EXTERNAL / PLANNED. 모든 수치는 `results/` 아래 json/csv/log 파일에서 온다.
- 한 번에 한 변수만 바꾼 비교에서만 효과를 주장. 단일 seed면 「단일 실행」 명시.
- 임계값·후처리·하이퍼파라미터는 **선택용 split(0531)** 에서만 고른다. 보고는 TuSimple test 2,782.
- 재현성: 실행마다 config, 명령, seed, git 커밋 해시, `pip freeze`(1회), 데이터 해시를 `experiments/<run>/`에 저장.
- 실패·효과 없음도 `docs/EXPERIMENTS.md`에 기록.
- **긴 작업은 백그라운드 프로세스 + 로그 파일**로 실행하고 몇 분마다 로그를 확인한다(도구 타임아웃 때문). GPU 작업은 한 번에 하나.
- 같은 오류로 30분 이상 막히면 원인·시도를 기록하고 다음 항목으로 넘어간다. 전체를 멈추지 않는다.
- VRAM 8GB: OOM이면 batch를 줄이고 기록(비교 대상끼리는 같은 batch 유지).
- 각 Phase 끝에 `docs/OVERNIGHT_REPORT.md`를 갱신하고 커밋(중간에 끊겨도 진행 상황이 남도록).

## 4. 실행 순서 (우선순위 순, 시간이 모자라면 아래쪽을 줄인다)

### Phase 0 마무리 (필수, ~20분)
1. `.venv` 생성 → `pip install -r requirements.txt` → `pip install -e .` → `torch.cuda.is_available()`와 GPU 이름 기록
2. `pytest -q` (기존 test_core + test_tusimple) 통과 확인
3. baseline ZIP을 `data\`로 복사 → `python -m lane_segmentation.prepare_data ...`(README 명령) → 산출 manifest 확인
4. baseline 체크포인트를 `experiments\baseline_kaggle\best.pt`로 복사
5. 첫 커밋: `chore: bootstrap from Autonomous-Driving/lane-segmentation (c2df282)`

### Phase 1 — TuSimple 표준 벤치마크화 (필수, ~1.5시간)
1. `scripts/download_tusimple_labels.ps1` 실행 → 줄 수 확인(0313: 2,858 / 0531: 358 / 0601: 410 / test_label: 2,782 기대). HF 실패 시 다른 공개 미러를 찾되 줄 수·raw_file 대조로 무결성 확인, 출처 기록. `test_tasks_0627.json`이 없으면 `test_label.json`의 raw_file·h_samples 사용.
2. **동일성 확정:** `scripts/check_label_overlay.py`를 학습 3,626장 전체에 굵기 12–32(2px 간격)로 실행 → 최적 굵기·평균 Dice·하위 5% 기록. 기준: 이름 3,626개 전부 매칭 + 최적 굵기 평균 Dice ≥ 0.95 → 「확정」, 아니면 근거와 함께 「불일치/부분 일치」. `docs/dataset_identity.md` 갱신. 테스트 2,782 raw_file ↔ Kaggle 테스트 파일명 1:1 대응도 확인.
3. **테스트 정답 마스크:** test_label을 최적 굵기로 래스터화해 `data/tusimple/test_masks/`에 저장 → 이제 TuSimple test에서도 Dice 계산 가능.
4. **baseline 로컬 테스트 Dice:** baseline 체크포인트, τ=0.35(기존 선택값)로 2,782장 이미지별 평균 Dice → Kaggle Private 0.75864 / Public 0.75676(RECORDED)과 나란히 기록. 차이가 크면 원인 후보(굵기 차이, Kaggle의 public/private 분할 미상)를 적는다. (평가 파이프라인 검증 목적)
5. **후처리 v1 튜닝:** baseline 모델은 0531로 학습했으므로 baseline용 튜닝은 0601에서(τ, gate, min_points, band 소규모 그리드). 확률맵은 `--save-prob-dir`로 캐시해 재사용.
6. **공식 지표:** `scripts/predict_tusimple.py` → `third_party/tusimple/lane_py3.py`로 Accuracy·FP·FN. F1은 `precision=1-FP, recall=1-FN`으로 계산하고 정의를 명시(공식 출력 아님). run_time(ms)도 기록하고 200ms 규칙 적용 여부 명시.
7. 결과: `results/tusimple/baseline_*.json`, `results/tusimple_comparison.md`(논문 수치는 §2 규칙대로 확인된 것만. 확인 못 하면 칸을 비우고 「미확인」).

### Phase 2 — 원인 분리 실험 (필수, ~5–6시간)
- **분할 고정:** 학습 0313+0601 (3,268) / 선택 0531 (358) / 보고 TuSimple test (2,782). manifest를 새로 만든다(`scripts/make_splits.py`). 논문 관행 분할과 같음을 문서에 적기.
- **고정 조건:** seed 42, epoch 상한 15, early stopping patience 4(선택 split의 val loss 기준), AdamW lr 1e-3 wd 1e-4, batch 2(전 실행 동일), 입력 288×512(크기 축만 예외). 실행마다 학습 시간 기록.
- **실행 (B0 대비 한 변수만):**
  | ID | 변경 |
  |---|---|
  | B0 | scratch U-Net, BCE, 288×512 (새 분할로 재학습한 기준) |
  | E1 | 인코더 → ResNet34-UNet (smp, ImageNet 사전학습) |
  | L1 | 손실 → BCE+Dice |
  | L2 | 손실 → Focal+Dice |
  | S1 | 입력 → 360×640 |
  | T1 | B0 체크포인트 + horizontal flip TTA (추론만) |
- 모든 실행: τ와 후처리는 0531에서 선택 → test에서 **Dice(이미지별 평균) + TuSimple Acc/FP/FN/F1** 보고.
- 그다음 효과가 있었던 요소의 조합 C1(조합임을 명시, 원인 주장 금지).
- **반복:** B0·E1·C1(또는 상위 3개)을 seed 7, 2026으로 추가 → 평균 ± 표준편차. 시간이 모자라면 seed 반복부터 줄이고 줄였다고 기록.
- **실패 유형 정량화:** 0531에서 B0와 최고 설정의 하위 10%(36장 내외) overlay를 직접 보고 태깅(먼 차선 / 바랜 노면 / 가림 / 라벨 차이 / 기타, 복수 가능) → 건수 표. 「AI 시각 판정, 사람 검토 필요」로 표기.
- 결과: `results/ablation.csv`, `results/ablation.md`, 그림(`results/figures/`).

### Phase 5 — 배포 관점 (권장, ~40분) ※ Phase 3·4보다 먼저
- B0, E1, 경량 모델 1개(smp Unet + mobilenet_v2 등, 같은 분할·예산으로 1회 학습 — 시간이 없으면 지표 없이 속도만)
- ONNX export(opset 17) + onnxruntime 출력 일치 확인(최대 오차 기록)
- RTX 4060 Laptop batch 1, 288×512: PyTorch FP32 / FP16(autocast) / ONNX Runtime — warmup 50, 측정 200회, CUDA synchronize, 평균·p95 ms, FPS, 파라미터 수, 파일 크기
- 정확도–속도 표 `results/deploy.csv`/`.md`
- `docs/npu_notes.md`: NPU 컴파일 친화성(업샘플 방식, ConvTranspose vs bilinear, BatchNorm 융합, 지원 연산) 관점 정리 — 사실은 출처와 함께, 추정은 추정으로.

### Phase 3 — CARLA 차선 데이터셋 (조건부, ~1시간)
- `C:\Users\Admin\.kaggle\access_token`과 `kaggle.json`이 모두 **없거나** `kaggle datasets list`가 인증 오류면: 다운로드하지 말고 노트북 뼈대 `notebooks/carla_lane.ipynb`와 실행 안내만 만들고 PLANNED로 표기.
- 있으면: 데이터셋 다운로드(≤5 GB) → 데이터셋 페이지에서 제작자 예시 해법의 Dice를 확인(출처 기록) → Phase 2 최고 설정으로 학습·평가 → 노트북 정리(설명 중심, 재현 가능). **공개는 하지 않는다.**

### Phase 4 — CULane 일반화 (조건부, 준비만)
- CULane 이미지가 없으므로 오늘은 **준비만**: baseline 저장소의 `list.tar.gz`·`laneseg_label_w16.tar.gz`를 `data/culane/`에 복사·해제, 9개 범주 리스트 확인, 평가 스크립트(공식 C++ 도구 대신 Python 재구현 시 「비공식 재구현」 명시) 작성 및 합성 데이터 단위 테스트, 필요한 이미지 파일 목록·용량·다운로드 방법을 `docs/culane_plan.md`에.
- 만약 `data/culane/` 아래 테스트 이미지가 이미 있으면 zero-shot 범주별 평가까지 진행.

### Phase 6 — 문서 (필수, ~40분)
- `README.md`: 문제 · 데이터 동일성 · 방법 · 결과표 · 실패 분석 · 한계 · 재현 명령 (측정된 것만)
- `docs/EXPERIMENTS.md` 갱신, `results/` 표·그림 정리
- `docs/DECK_SUMMARY.md`: 기존 덱(차선분할_프로젝트, 20장: 개요·배경·목표·파이프라인·데이터·모델·평가·결과·실패·결론)에 추가할 새 섹션 「표준 벤치마크」「원인 분리」「일반화」「배포」별로 — 슬라이드당 제목(짧은 단어), 핵심 문장 1–2개, 표/그림 경로, 수치와 등급. **pptx는 수정하지 않는다**(다음 세션에서 사람과 함께 완성).

## 5. 마지막에 남길 것: `docs/OVERNIGHT_REPORT.md`
- 한눈 요약(Phase별 완료 / 부분 / 건너뜀 / 실패)
- 핵심 수치 표(등급 포함): 동일성 판정, baseline 로컬 test Dice vs Kaggle, baseline·최고 설정 TuSimple Acc/FP/FN/F1, ablation 평균±표준편차, 속도
- 결정과 근거, 실패와 원인, 남은 「사용자 필요」 항목(예: push, Kaggle 공개, CULane 이미지, kaggle.json)
- 다음 작업 3개
- 마지막 로컬 커밋 해시
