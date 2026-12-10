# Phase 4 — CULane 일반화: 준비 상태와 남은 일

> **2026-12-10 갱신:** 평가를 실행했다. 결과는 `docs/culane_results.md`. 아래는 실행 전(2026-12-08) 기록이다.

> 2026-12-08. **평가는 실행하지 않았다(PLANNED).** CULane 이미지가 없고, 구글 드라이브 수동 다운로드라 야간 실행에서 받지 않았다.

## 1. 준비된 것
- `data/culane/` (git 제외): baseline 저장소에서 복사한 `list.tar.gz`, `laneseg_label_w16.tar.gz`와 해제본, `sha256.txt`
- 목록 확인 (MEASURED, `results/culane_lists.json`)
- 평가 코드: `src/lane_segmentation/culane.py`, `scripts/evaluate_culane.py`, 합성 데이터 단위 테스트 `tests/test_culane.py` (5개)
  - **비공식 Python 재구현**이다. 공식 C++ 도구는 점을 스플라인으로 보간해 그리지만 여기서는 선분으로 잇는다. 논문 수치와 직접 비교하지 않는다.

## 2. 테스트 목록 (MEASURED)

| 범주 | 리스트 | 장수 |
|---|---|---:|
| normal | test0_normal.txt | 9,621 |
| crowded | test1_crowd.txt | 8,113 |
| dazzle light | test2_hlight.txt | 486 |
| shadow | test3_shadow.txt | 930 |
| no line | test4_noline.txt | 4,067 |
| arrow | test5_arrow.txt | 890 |
| curve | test6_curve.txt | 422 |
| crossroad | test7_cross.txt | 3,122 |
| night | test8_night.txt | 7,029 |
| 합계 | = test.txt | 34,680 |

학습 88,880 / 검증 9,675.

## 3. 받아야 할 파일 (사용자)
공식 페이지(EXTERNAL): https://xingangpan.github.io/projects/CULane.html
- Google Drive: https://drive.google.com/open?id=1mSLgwVTiaUMAb4AVOWwlCD5JcWdrwpvu
- Baidu: https://pan.baidu.com/s/1KUtzC24cH20n6BtU5D0oyw

zero-shot 평가에 필요한 것은 **테스트 3개**다(이미지 + 차선 좌표 주석).

| 아카이브 | test.txt 기준 장수 (MEASURED) |
|---|---:|
| driver_37_30frame.tar.gz | 3,357 |
| driver_100_30frame.tar.gz | 17,702 |
| driver_193_90frame.tar.gz | 13,621 |

- **용량: 미확인.** 공식 페이지에 크기가 적혀 있지 않다. 받기 전에 드라이브 화면에서 확인한다(작성 시점 디스크 여유 약 100 GB).
- 라이선스(페이지 기재): 비상업적 목적, 재배포 금지, 인용 필요.
- 미세조정까지 하려면 학습 아카이브(driver_23/161/182)가 추가로 필요하다. 페이지는 2018-04-16 이전 학습 주석은 `annotations_new.tar.gz`로 덮어쓰라고 안내한다.

풀 위치: `data/culane/driver_37_30frame/...` (리스트의 상대 경로와 같게)

## 4. 평가 프로토콜 (EXTERNAL: SCNN 논문 https://arxiv.org/abs/1712.06080)
1640×590 이미지, 차선을 30 px 굵기 선으로 보고 IoU 계산, IoU 0.5 초과를 TP로 하여 F1. Crossroad는 FP 개수만 보고.

## 5. 이미지가 생긴 뒤 할 일 (PLANNED)
1. 예측 생성 스크립트: 확률맵을 590×1640으로 만들고 차선 좌표를 `.lines.txt`로 출력. **현재 후처리 v1은 1280×720 고정**(`tusimple.mask_to_lanes`가 크기를 검사)이라 크기와 gate·min_run 같은 px 파라미터를 일반화해야 한다.
2. 입력 비율 차이(CULane 1640×590 vs TuSimple 1280×720) 처리 방식을 결과를 보기 전에 정해 기록한다.
3. 임계값·후처리는 CULane **val**에서 고르거나 TuSimple에서 고른 값을 그대로 쓴다(어느 쪽인지 사전 지정). test로 고르지 않는다.
4. `python scripts/evaluate_culane.py --gt-root data/culane --pred-root <pred> --output results/culane_eval.json`
