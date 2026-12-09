# Phase 0 확인: Windows PowerShell, 저장소 루트에서 실행
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
python -m pytest -q
# 데이터: 기존 저장소의 ZIP을 복사 (data/는 git 제외)
New-Item -ItemType Directory -Force data | Out-Null
Copy-Item ..\Autonomous-Driving\lane-segmentation\data\lanesegmentationchallenge.zip data\
python -m lane_segmentation.prepare_data --archive data/lanesegmentationchallenge.zip --data-root data/raw/lanesegmentationchallenge --processed-root data/processed --seed 42
