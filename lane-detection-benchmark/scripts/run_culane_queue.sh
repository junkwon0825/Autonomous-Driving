#!/bin/bash
# 사전 등록 순서대로: predict -> evaluate -> aggregate. GPU 한 번에 하나.
cd /c/projects/Autonomous-Driving/lane-detection-benchmark
PY=/c/projects/lane-detection-benchmark/.venv/Scripts/python.exe
for job in B0_s42:P E1_s42:P B0_s42:S B0_s7:P B0_s2026:P E1_s7:P E1_s2026:P; do
  run=${job%%:*}; mode=${job##*:}; tag=${run}_${mode}
  [ -f results/culane/$tag.json ] && { echo "skip $tag"; continue; }
  echo "=== $tag $(date +%H:%M:%S)"
  $PYTHONX $PY scripts/predict_culane.py --run $run --mode $mode || { echo "predict failed $tag"; continue; }
  $PY scripts/evaluate_culane.py --gt-root data/culane --pred-root experiments/culane_pred/$tag --output results/culane/${tag}_eval.json \
    && $PY scripts/aggregate_culane.py --eval results/culane/${tag}_eval.json --pred-dir experiments/culane_pred/$tag --output results/culane/$tag.json
done
echo ALL DONE
