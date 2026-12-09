"""notebooks/carla_lane.ipynb 를 만들고 실행한다 (학습은 기본으로 건너뛰고 저장된 결과·체크포인트를 읽는다).

python scripts/make_carla_notebook.py
"""
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "carla_lane.ipynb"

md = nbformat.v4.new_markdown_cell
code = nbformat.v4.new_code_cell

CELLS = [
    md("""# CARLA 차선 분할: 3클래스(배경·왼쪽·오른쪽) U-Net

이 노트북은 데이터 확인 → 분할 → 모델·손실 → 학습 → 평가 → 사례 확인 순서로 설명한다.

- 데이터: Kaggle `thomasfermi/lane-detection-for-carla-driving-simulator` (CC-BY-SA-4.0). 직접 내려받아 `data/carla/raw/`에 푼다.
- 코드: `src/lane_segmentation/carla.py`. 노트북은 같은 함수를 부른다.
- 기본값은 **학습을 건너뛰고** 저장된 결과를 읽는다. 처음부터 재현하려면 `RUN_TRAINING = True`(RTX 4060 Laptop에서 15 epoch, epoch당 약 80초).

**먼저 알아둘 한계:** 전체 데이터가 주행 한 번(Town04, 맑은 낮)이고, 검증(val) 프레임이 학습 프레임 사이에 섞여 있다. 아래 점수는 **처음 보는 도로에 대한 성능이 아니다.**"""),
    code("""import csv, json, sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import torch
from PIL import Image

ROOT = Path.cwd()
while not (ROOT / "src" / "lane_segmentation").is_dir():
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))
from lane_segmentation import carla

RAW = ROOT / "data" / "carla" / "raw"
RESULTS = ROOT / "results" / "carla"
CHECKPOINT = ROOT / "experiments" / "carla_s42" / "best.pt"
RUN_TRAINING = False
DEVICE = "cpu"  # 평가·시각화용. 학습은 carla.train 이 CUDA 를 쓴다."""),
    md("""## 1. 데이터와 분할

라벨 PNG의 화소값은 0=배경, 1=왼쪽 차선, 2=오른쪽 차선이다. 원본은 512×1024.

저자의 `val`(이름에 `validation_set`)은 **마지막에 한 번만** 채점한다. early stopping에는 저자 `train`의 뒤쪽 연속 10%를 떼어 쓰고, 경계의 30프레임은 버린다."""),
    code("""fit, selection, val = carla.split_frames(RAW)
print(f"fit {len(fit)} / selection {len(selection)} / val {len(val)}")
train_frames = np.array([f[2] for f in fit])
gap = np.array([np.abs(train_frames - f[2]).min() for f in val])
print(f"val 프레임에서 가장 가까운 학습 프레임까지: 중앙값 {np.median(gap):.0f}, 5프레임 이내 {(gap <= 5).sum()}/{len(val)}장")

image, label = Image.open(fit[0][0]), np.array(Image.open(fit[0][1]))
fig, ax = plt.subplots(1, 2, figsize=(12, 3.2))
ax[0].imshow(image); ax[1].imshow(label, vmin=0, vmax=2)
for a, t in zip(ax, ("input", "label (0 background, 1 left, 2 right)")):
    a.set_title(t); a.axis("off")
plt.tight_layout(); plt.show()
print("클래스별 화소 비율(%):", np.round(100 * np.bincount(label.ravel(), minlength=3) / label.size, 2))"""),
    md("""차선 화소는 전체의 약 1% 안팎이다. 그래서 화소 정확도나 배경을 포함한 평균은 높게 나오기 쉽다. **차선 두 클래스의 Dice**를 함께 봐야 한다.

## 2. 모델·손실·지표

- 모델: scratch U-Net, 출력 3채널. 입력은 256×512(원본 절반, 종횡비 유지), [0,1] 스케일.
- 손실: 교차 엔트로피 + 차선 두 클래스의 soft Dice. TuSimple 실험의 선택 설정(BCE+Dice)을 3클래스로 옮긴 것이다. TuSimple에서 이 손실이 BCE보다 낫다고 판정된 것은 **아니다**(0531 Δ +0.0075, 사전 등록 기준 +0.010 미만).
- 증강 없음. 좌우 반전을 쓰려면 왼쪽·오른쪽 라벨도 바꿔야 한다.
- 지표 `dice_multi`: 데이터 전체를 합산한 클래스별 Dice의 평균(배경 포함). fastai `DiceMulti`와 같은 정의이며, 원본 해상도에서 argmax로 채점한다."""),
    code("""model = carla.build_model()
print(f"parameters: {sum(p.numel() for p in model.parameters()):,}")"""),
    md("""## 3. 학습

AdamW(lr 1e-3, weight decay 1e-4), batch 2, 최대 15 epoch, 선택 split loss 기준 patience 4, seed 42."""),
    code("""if RUN_TRAINING:
    carla.train(fit, selection, CHECKPOINT.parent)
    history = list(csv.DictReader((CHECKPOINT.parent / "metrics.csv").open(encoding="utf-8")))
else:
    history = list(csv.DictReader((RESULTS / "metrics.csv").open(encoding="utf-8")))

epochs = [int(r["epoch"]) for r in history]
fig, ax = plt.subplots(1, 2, figsize=(11, 3.2))
for key, name in (("train_loss", "fit"), ("sel_loss", "selection")):
    ax[0].plot(epochs, [float(r[key]) for r in history], label=name)
for key, name in (("train_dice_lane_mean", "fit"), ("sel_dice_lane_mean", "selection")):
    ax[1].plot(epochs, [float(r[key]) for r in history], label=name)
ax[0].set_title("loss"); ax[1].set_title("lane Dice (left, right mean)")
for a in ax:
    a.set_xlabel("epoch"); a.legend()
plt.tight_layout(); plt.show()"""),
    md("""## 4. 평가

저장된 결과(`results/carla/val.json`, 단일 실행)를 읽고, 체크포인트가 있으면 앞의 8장을 CPU에서 다시 계산해 파일의 이미지별 값과 비교한다."""),
    code("""recorded = json.loads((RESULTS / "val.json").read_text(encoding="utf-8"))
for k, v in recorded["val"].items():
    print(f"{k:16s} {v:.4f}")
per_image = list(csv.DictReader((RESULTS / "val_per_image.csv").open(encoding="utf-8")))
if CHECKPOINT.is_file():
    _, again = carla.evaluate(CHECKPOINT, val[:8], device=DEVICE)
    stored = {r["image"]: float(r["dice_lane_mean"]) for r in per_image}
    print("재계산 최대 차이(8장):", max(abs(r["dice_lane_mean"] - stored[r["image"]]) for r in again))"""),
    md("""**저자 예시와의 관계.** 강의 자료는 "dice metric 0.9 이상"을 목표로 제시한다([course page](https://thomasfermi.github.io/Algorithms-for-Automated-Driving/LaneDetection/Segmentation.html), 외부 자료). 예시 해법 노트북의 공개본에는 실행 출력이 없어 **저자의 실제 점수는 확인하지 못했다.** 저자 설정(fastseg MobileV3Small, 조명 증강, `fine_tune(5)`)은 우리와 다르므로 점수를 나란히 놓고 우열을 말할 수 없다.

## 5. 잘 안 되는 사례

val 이미지 중 차선 Dice가 가장 낮은 3장과 가장 높은 1장. 가운데는 정답, 오른쪽은 예측이다."""),
    code("""ordered = sorted(per_image, key=lambda r: float(r["dice_lane_mean"]))
paths = {f[0].name: f for f in val}
if CHECKPOINT.is_file():
    model = carla.build_model()
    model.load_state_dict(torch.load(CHECKPOINT, map_location="cpu", weights_only=True)["model_state_dict"])
    model.eval()
    picks = ordered[:3] + ordered[-1:]
    fig, ax = plt.subplots(len(picks), 3, figsize=(13, 2.4 * len(picks)))
    for row, record in zip(ax, picks):
        image_path, label_path, frame = paths[record["image"]]
        image = Image.open(image_path).convert("RGB")
        x = torch.from_numpy(np.array(image.resize((512, 256), Image.Resampling.BILINEAR))).permute(2, 0, 1)[None] / 255
        with torch.inference_mode():
            logits = torch.nn.functional.interpolate(model(x), image.size[::-1], mode="bilinear", align_corners=False)
        for a, content in zip(row, (image, np.array(Image.open(label_path)), logits.argmax(1)[0].numpy())):
            a.imshow(content, **({} if a is row[0] else {"vmin": 0, "vmax": 2})); a.axis("off")
        row[0].set_title(f"frame {frame}, lane Dice {float(record['dice_lane_mean']):.3f}")
    plt.tight_layout(); plt.show()"""),
    md("""## 6. 정리와 다음 일

- 위 수치는 한 번의 실행이고, 같은 주행 안에서의 보간 성능이다.
- 일반화를 보려면 다른 맵·날씨에서 새로 수집한 데이터가 필요하다.
- 시도할 만한 변경(아직 안 함): 좌우 라벨을 함께 바꾸는 반전 증강, 조명 증강, 원본 해상도 학습. 한 번에 하나씩 바꿔 비교한다."""),
]


def main():
    notebook = nbformat.v4.new_notebook(cells=CELLS)
    notebook.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    NotebookClient(notebook, timeout=600, kernel_name="python3",
                   resources={"metadata": {"path": str(ROOT)}}).execute()
    OUT.parent.mkdir(exist_ok=True)
    nbformat.write(notebook, OUT)
    for cell in notebook.cells:
        for output in cell.get("outputs", []):
            if output.get("output_type") == "stream":
                print(output["text"])


if __name__ == "__main__":
    main()
