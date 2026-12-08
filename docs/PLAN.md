# Lane Segmentation 고도화 작업 지시서

> 사용법: 새 작업 폴더에서 Claude Code를 열고, **맨 아래 「첫 프롬프트」만 붙여 넣으면** 됩니다. 이 파일 전체는 작업 폴더의 `docs/PLAN.md`로 저장해 두고 Claude Code가 매 단계 기준으로 삼게 합니다.
> 작성일: 2026-12-08

---

## 1. 배경: 지금까지 한 것

| 항목 | 내용 |
|---|---|
| 출발점 | 학부 자동차 AI 수업 → Kaggle *Lane Segmentation Challenge* 참가 · 과거 Public **0.69166** (원본 코드 소실) |
| 재구현 | PyTorch U-Net (채널 32-64-128-256-512, 처음부터 학습), 입력 288×512, BCE, AdamW, early stopping |
| 검증 분할 | 날짜 그룹 holdout: 0313 2,858장 / 0531 358장 / **0601 410장 = validation** (seed 42) |
| Validation | τ=0.5에서 이미지별 평균 Dice 0.686 (P 0.824 / R 0.584), τ=0.35에서 0.715 |
| Kaggle (마감 후) | Public **0.75676** / Private 0.75864 |
| 실패 분석 | 하위 10%(41장) 평균 Dice 0.533, 0.5 미만 9장 · 관찰된 실패: 인접·먼 차선 놓침, 바랜 노면, 가림 |
| 남은 한계 | ① 점수 상승 원인을 분리하지 못함 ② 검증 그룹 1개 ③ 임계값 선택과 보고에 같은 데이터 사용 ④ 표준 지표·논문과 비교 불가 ⑤ 실패 유형 정량 분류 없음 |
| 기존 코드 | `C:\work\portfolio-decks\Autonomous-Driving\lane-segmentation` (GitHub: junkwon0825/Autonomous-Driving) |

## 2. 조사 결과 (2026-12-08)

1. **지금 참가 가능한 차선 분할 Kaggle 대회는 없음.** 차선 분야는 대회보다 공개 벤치마크(TuSimple, CULane, LLAMAS, CurveLanes) 중심.
2. **사용한 Kaggle 데이터 = TuSimple 벤치마크일 가능성이 매우 높음 (추론, 확인 필요).**
   - TuSimple: 미국 고속도로, 1280×720, 학습 3,626 / 테스트 2,782 클립(클립당 20프레임, 마지막 프레임만 라벨).
   - 우리 데이터: 학습 3,626 / 테스트 2,782, 1280×720, 날짜 그룹 0313·0531·0601 → TuSimple 학습 라벨 파일(label_data_0313/0531/0601) 구성과 일치.
   - **의미:** TuSimple 공식 지표(Accuracy · FP · FN)로 평가하면 논문들과 같은 기준으로 비교 가능.
3. **TuSimple 공개 비교 기준 예시** (출처 확인된 값만 사용): SCNN 96.53%, ENet-SAD 96.64% (TuSimple test Accuracy, 저자 저장소 기재). 덱에 넣을 때는 원 논문/저장소를 직접 열어 재확인.
4. **CULane:** 대규모(학습 88,880 / 검증 9,675 / 테스트 34,680), 테스트를 9개 범주(normal, crowded, night, no line, shadow, arrow, dazzle light, curve, crossroad)로 나눔 → 우리 실패 유형을 범주별로 정량화하기에 적합.
5. **Kaggle 「Lane Detection for Carla Driving Simulator」 데이터셋 (thomasfermi):** 제작자가 자기 예시 해법보다 Dice가 높은 노트북을 환영한다고 명시 → 공개 노트북으로 Kaggle 활동 기록 + CARLA 프로젝트 연결.

## 3. 목표

> 학교 과제 재현 프로젝트를 **표준 벤치마크 기반의 차선 인지 연구 프로젝트**로 고도화한다.
> 성능 숫자 하나가 아니라 **표준 지표 · 원인 분리 실험 · 도메인 일반화 · 배포 가능성**까지 증명한다.

## 4. 단계별 계획

### Phase 0 — 작업 환경
- 새 폴더 예: `C:\work\lane-seg-advanced` (새 Git 저장소, 이름 예: `lane-detection-benchmark`)
- 기존 `lane-segmentation` 코드를 **baseline으로 복사**하고, 출처 커밋을 README에 기록
- Python 3.12 · PyTorch CUDA · RTX 3060 12GB · `.venv`는 이 폴더 전용
- 데이터·체크포인트·대용량 결과물은 `.gitignore` (커밋 금지)
- 폴더 구조: `src/` `configs/` `scripts/` `tests/` `data/`(git 제외) `experiments/`(git 제외) `results/` `docs/`

### Phase 1 — TuSimple 표준 벤치마크화 ★ 최우선
1. **데이터 동일성 확인:** Kaggle ZIP 파일명·폴더 구조를 TuSimple 공식 구조(`clips/0313-1/...`, `label_data_*.json`, `test_tasks_0627.json`)와 대조 → `docs/dataset_identity.md`에 근거와 함께 확정/부정 기록
2. **공식 라벨·평가기 확보:** TuSimple 학습 라벨 JSON, 테스트 라벨(test_label.json, 공개됨), 공식 평가 스크립트(tusimple-benchmark `lane.py`). 다운로드는 사용자 승인 후, 라이선스 확인
3. **분할 → 차선 인스턴스 변환 (후처리):**
   - v1: 이진 마스크 → 행(h_samples)별 연결 성분 → 차선 클러스터링 → 다항식 피팅 → h_samples 위치의 x 좌표 출력
   - v2(선택): 다중 클래스/인스턴스 출력(LaneNet식 임베딩 또는 최대 차선 수 채널)으로 모델 확장
4. **공식 지표로 평가:** TuSimple test 2,782장에서 Accuracy · FP · FN (+F1). 같은 모델의 Kaggle Dice와 나란히 기록
5. **비교표:** 논문 공개 결과(출처 링크 필수)와 비교. "로컬에서 공식 스크립트로 계산"임을 명시 (리더보드 제출 아님)

### Phase 2 — 원인 분리 실험 (Ablation)
- 고정: 날짜 그룹 split, 입력 크기, seed, 학습 예산(epoch 상한·시간)
- 비교 축 (한 번에 하나만 변경):
  | 축 | 후보 |
  |---|---|
  | 인코더 | scratch U-Net(기존) vs ResNet34-UNet (ImageNet 사전학습, segmentation_models_pytorch) |
  | 손실 | BCE vs BCE+Dice vs Focal+Dice |
  | 입력 크기 | 288×512 vs 360×640 |
  | TTA | 없음 vs horizontal flip |
  | 임계값 | τ를 **별도 split**(예: 0531)에서 고르고 0601에서 보고 → 선택 편향 제거 |
- 상위 2–3개 설정은 seed 3개로 반복 → 평균 ± 표준편차
- 결과: Kaggle Dice + TuSimple Accuracy/FP/FN 둘 다 기록
- 실패 유형 정량화: 하위 10% 이미지를 태깅(먼 차선 / 바랜 노면 / 가림 / 라벨 차이 / 기타) → 개선 전후 건수 비교

### Phase 3 — Kaggle 공개 참여 (CARLA 차선 데이터셋)
- thomasfermi 「Lane Detection for Carla Driving Simulator」 데이터로 학습 · 제작자 예시 해법 Dice와 비교
- Kaggle Notebook으로 정리 (재현 가능, 설명 중심). **공개(publish)는 사용자가 직접**
- CARLA·NPU 프로젝트의 Lane U-Net(3×3 stride-2 구조)과 연결 설명

### Phase 4 — 도메인 일반화 (CULane)
- CULane은 사용자가 직접 다운로드 (대용량) · 우선 테스트셋 + 학습 일부만
- TuSimple 학습 모델 → CULane 9개 범주 zero-shot 평가 (공식 CULane F1 평가 도구 사용)
- 성능 하락이 큰 범주(night, shadow, no line 예상 — 실측으로 확인)에 대해 CULane 일부로 미세조정 → 전후 비교
- RTX 3060 학습 시간 예산을 먼저 측정하고 계획 조정

### Phase 5 — 배포 관점
- ONNX export · RTX 3060 batch 1 지연/FPS · 모델 크기 · 파라미터 수
- 정확도–속도 표 (scratch U-Net vs ResNet34-UNet vs 경량 모델)
- NPU 컴파일 친화 구조(업샘플·풀링 제약)와의 관계 정리 → CARLA 프로젝트로 연결

### Phase 6 — 문서·발표 반영
- README (문제 · 데이터 동일성 · 방법 · 결과표 · 실패 분석 · 한계 · 재현 명령)
- `results/` 표·그림, `docs/EXPERIMENTS.md`
- 포트폴리오 덱(차선분할_프로젝트.pptx) 업데이트용 요약: 새 섹션 「표준 벤치마크」「원인 분리」「일반화」「배포」

## 5. 작업 규칙 (모든 단계 공통)

1. **수치 임의 생성 금지.** 모든 숫자는 실행 결과 파일(json/csv/log)에서. 외부 논문 수치는 출처를 직접 열어 확인한 것만.
2. **등급 구분:** MEASURED(이번 실행) / RECORDED(기존 기록) / EXTERNAL(논문·외부) / PLANNED(미실시).
3. **원인 단정 금지:** 한 번에 하나의 변수만 바꾼 비교에서만 효과를 주장. 반복 없는 단일 실행이면 명시.
4. **평가 데이터 오염 금지:** 임계값·하이퍼파라미터는 테스트/보고용 split으로 고르지 않음.
5. **재현성:** seed, config, 실행 명령, 환경(pip freeze), 데이터 해시 기록.
6. **사용자 승인 필요:** 대용량 다운로드, Kaggle 노트북 공개·제출, git push, 외부 업로드, 파일 삭제.
7. **실패도 기록:** 효과 없던 실험, 컴파일/학습 실패를 `docs/EXPERIMENTS.md`에 남김.
8. 각 Phase 시작 시 계획 보고 → 승인 → 실행 → 결과 보고 후 멈춤.

## 6. 최종 산출물

- GitHub 저장소 (README · 코드 · 테스트 · 결과표 · 그림)
- TuSimple 공식 지표 결과 + 논문 비교표
- Ablation 결과표 (평균 ± 표준편차)
- CULane 범주별 일반화 결과
- Kaggle 공개 노트북 (사용자 공개)
- 배포 지표 표 (지연 · FPS · 크기)
- 포트폴리오 덱 업데이트용 요약 (`docs/DECK_SUMMARY.md`)

---

## 첫 프롬프트 (새 폴더의 Claude Code에 붙여 넣기)

```text
이 폴더에서 차선 분할 프로젝트 고도화를 시작한다. 계획서는 docs/PLAN.md다(내가 넣어 둔다). 반드시 먼저 읽고 그 규칙을 따른다.

목표: 학부 Kaggle 차선 분할 재현 프로젝트를 TuSimple 표준 벤치마크 기반 연구 프로젝트로 고도화한다.
기존 코드: C:\work\portfolio-decks\Autonomous-Driving\lane-segmentation (읽기 전용으로 참조, 그 저장소는 수정하지 않는다)
데이터: data\lanesegmentationchallenge.zip (내가 이 폴더에 넣는다)
환경: Windows · RTX 3060 12GB · Python 3.12

지금 할 일 = Phase 0 + Phase 1의 1번(데이터 동일성 확인)까지만.
1. Phase 0: 새 Git 저장소 초기화, 폴더 구조 생성, .gitignore(data/, experiments/, *.pt, *.zip), 전용 .venv 생성,
   기존 lane-segmentation 코드를 baseline으로 복사하고 README에 출처(저장소·커밋)를 기록한다.
   기존 단위 테스트가 새 위치에서 통과하는지 확인한다.
2. Phase 1-1: ZIP의 파일명·폴더 구조·이미지 수·해상도를 조사해 TuSimple 공식 구조(clips/0313-1 등, label_data_0313/0531/0601.json, test_tasks_0627.json)와 대조한다.
   웹 검색이 가능하면 TuSimple 공식 저장소/문서에서 구조를 확인하고, 불가능하면 확인할 항목만 정리한다.
   결과를 docs/dataset_identity.md에 근거와 함께 기록한다: 확정 / 강한 추정 / 불일치 중 하나로 판정.
3. Phase 1의 나머지(공식 라벨·평가 스크립트 확보, 후처리 v1, 공식 지표 평가)에 대한 구체 계획을 docs/phase1_plan.md로 작성한다.
   필요한 다운로드 목록(URL, 용량, 라이선스)과 예상 소요 시간을 포함한다.

금지: 다운로드 실행, git push, 외부 업로드, 기존 저장소 수정. 위 3개를 끝내면 결과를 보고하고 멈춘다.
```
