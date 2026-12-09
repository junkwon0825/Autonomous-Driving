# TuSimple 라벨 JSON 받기 (이미지 제외, 합계 약 10 MB 이하)
# 출처: Hugging Face 미러 dhbloo/TuSimple (Apache-2.0 표기, 원 출처 TuSimple/tusimple-benchmark)
# 미러이므로 받은 뒤 줄 수·raw_file 집합을 Kaggle 파일명과 대조해 무결성을 확인한다 (scripts/check_label_overlay.py).
$dst = Join-Path $PSScriptRoot "..\data\tusimple"
New-Item -ItemType Directory -Force $dst | Out-Null
$base = "https://huggingface.co/datasets/dhbloo/TuSimple/resolve/main"
& { foreach ($f in 'label_data_0313.json','label_data_0531.json','label_data_0601.json','test_label.json','test_tasks_0627.json') {
  try {
    Invoke-WebRequest "$base/$f" -OutFile (Join-Path $dst $f) -UseBasicParsing
    $p = Join-Path $dst $f
    "{0,-22} {1,10:N0} bytes  lines={2}  sha256={3}" -f $f, (Get-Item $p).Length, (Get-Content $p | Measure-Object -Line).Lines, (Get-FileHash $p -Algorithm SHA256).Hash
  } catch { "{0,-22} 실패: {1}" -f $f, $_.Exception.Message }
} } | Tee-Object (Join-Path $dst "download_log.txt")
