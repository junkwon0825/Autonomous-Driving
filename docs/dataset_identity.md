# 데이터 동일성 확인: Kaggle Lane Segmentation Challenge ↔ TuSimple

> 작성: 2026-12-08 · Phase 1-1 · 등급 표기: MEASURED(이번 실행) / RECORDED(기존 기록) / EXTERNAL(외부 출처) / PLANNED(미실시)

## 판정

**강한 추정 (확정 전)** — Kaggle ZIP의 이미지는 TuSimple Lane Detection Benchmark의 학습·테스트 이미지(각 클립의 라벨 프레임)와 같은 것으로 보인다.
확정하려면 공식 파일을 받아 **이미지 해시 대조**와 **라벨 overlay 대조**를 해야 한다 (아래 「확정 절차」, 다운로드는 사용자 승인 후).

## 1. ZIP 조사 결과 (MEASURED)

| 항목 | 값 |
|---|---|
| 파일 | `lanesegmentationchallenge.zip`, 1,292,489,382 bytes |
| SHA-256 | `22f5aeb5cd174da84ad96592a177a3fbb78db64d1b356f32befa795871eb1441` |
| 항목 수 | 10,035 = 학습 이미지 3,626 + 학습 마스크 3,626 + 테스트 이미지 2,782 + `sample_submission.csv` |
| 해상도 | 학습 이미지·마스크 3,626장 모두 1280×720 (기존 `dataset_report.json`), 테스트 샘플 1280×720 |
| 학습 파일명 | `<폴더>_<클립>.jpg` — `0313-1` 1,355 · `0313-2` 1,503 · `0531` 358 · `0601` 410 |
| 테스트 파일명 | `<폴더>_<클립>_0.jpg` — `0530` 1,248 · `0531` 715 · `0601` 819 |
| 마스크 | JPEG, 값 0–8 / 247–255, `>127` 전경 4.28% (RECORDED) |
| 마스크 선 굵기 | 표본 61장, 행 400–700에서 선 폭 중앙값 25 px (25–75%: 23–28 px), y와 무관하게 거의 일정 → 고정 두께 폴리라인을 그린 마스크로 보임 |
| 마스크 차선 수 | 표본 363장, 행 300–710의 행당 최대 성분 수: 3개 94장 · 4개 247장 · 5개 22장 → 자차 차선만이 아니라 보이는 차선 전체가 라벨됨 |

## 2. TuSimple 공식 구조와 대조

| TuSimple (EXTERNAL) | Kaggle ZIP (MEASURED) | 일치 |
|---|---|---|
| 학습 `clips/0313-1`, `0313-2`, `0531`, `0601` | 학습 파일명 접두어 `0313-1`, `0313-2`, `0531`, `0601` | ✅ |
| 학습 라벨 `label_data_0313/0531/0601.json` | 날짜 그룹 0313(2,858) · 0531(358) · 0601(410), 합 3,626 | ✅ 그룹 구성 |
| 학습 3,626 / 테스트 2,782, 1280×720 | 3,626 / 2,782, 1280×720 | ✅ |
| 테스트 `clips/0530`, `0531`, `0601` + `test_tasks_0627.json` | 테스트 접두어 `0530`, `0531`, `0601` | ✅ |
| 예시 경로 `clips/0313-1/6040/20.jpg` (PaddleSeg 문서) | `0313-1_6040.jpg` 존재 | ✅ |
| 예시 경로 `clips/0530/1492626760788443246_0/20.jpg`, `clips/0530/1492628545240318854_0/20.jpg` (test_label 예시, Huawei 문서) | `0530_1492626760788443246_0.jpg`, `0530_1492628545240318854_0.jpg` 존재 | ✅ |
| 라벨 = 각 클립 20프레임 중 마지막(20.jpg) 1장 | 클립당 1장 | ✅ (어느 프레임인지는 해시로 확인 필요) |

변환 규칙(추정): `clips/<폴더>/<클립>/20.jpg` → `<폴더>_<클립>.jpg`

### 출처 (EXTERNAL, 2026-12-08 검색)
- PaddleSeg LaneSeg 문서: TuSimple `train_set/clips/{0313-1,0313-2,0531,0601}`, `label_data_*.json`, `test_set/clips/{0530,0531,0601}`, `test_tasks_0627.json`, `test_label.json` 구조 — https://openi.pcl.ac.cn/PaddlePaddle/PaddleSeg/src/branch/release/2.7/contrib/LaneSeg
- Huawei ModelArts 문서: test_label.json 예시 `raw_file` — https://support.huaweicloud.com/usermanual-octopus/octopus-07-0022.html
- 학습 3,626 / 테스트 2,782, 1280×720, 차선 ≤ 5 — Agnostic Lane Detection (arXiv:1905.03704), LaneNet (arXiv:1802.05591)
- 공식 저장소: https://github.com/TuSimple/tusimple-benchmark (이번 세션에서는 직접 열지 못함 → Phase 1-2에서 직접 확인)

## 3. 남은 확인 항목 (확정 절차, PLANNED)

1. **이미지 해시 대조**: TuSimple `train_set.zip`의 `clips/*/*/20.jpg`와 Kaggle 학습 이미지 3,626장 MD5 비교. 완전 일치가 아니면(재인코딩 가능성) 다운샘플 후 픽셀 차이 평균으로 비교.
2. **라벨 overlay 대조**: `label_data_*.json`의 폴리라인을 굵기 k px로 그려 Kaggle 마스크와 Dice 비교, k를 바꿔 가며 최대가 되는 굵기 확인 (예상 20–30 px). Dice가 0.95 이상이면 같은 라벨에서 그린 마스크로 판정.
3. **테스트 쪽**: `test_tasks_0627.json` / `test_label.json`의 2,782개 `raw_file`이 Kaggle 테스트 파일명과 1:1 대응하는지.
4. 2·3이 맞으면 `test_label.json`을 같은 굵기로 그려 **로컬 테스트 Dice**를 계산 → 기존 Kaggle 점수(Public 0.75676 / Private 0.75864)와 비교해 평가 파이프라인 검증.

## 4. 이 판정이 프로젝트에 주는 의미

- 같은 이미지라면 TuSimple 공식 지표(Accuracy · FP · FN)로 평가해 논문과 **같은 기준**으로 비교할 수 있다. 단, 리더보드 제출이 아니라 로컬 공식 스크립트 계산으로 표기한다.
- 논문들의 관행 분할(학습 3,268 = 0313+0601 / 검증 358 = 0531)과 기존 프로젝트 분할(검증 0601)이 다르다. Phase 2에서는 **임계값·하이퍼파라미터를 0531에서 고르고, 보고는 TuSimple test 2,782장**으로 하면 「선택·보고 데이터 동일」 한계가 해소된다.
- Kaggle 테스트 마스크(정답)는 비공개였지만 `test_label.json`이 공개되어 있으므로, 같은 굵기로 그리면 테스트 Dice도 로컬에서 재현할 수 있다(확인 필요).
