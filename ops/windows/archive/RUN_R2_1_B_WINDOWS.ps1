param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [Parameter(Mandatory=$true)][string]$CalibrationZip,
  [Parameter(Mandatory=$true)][string]$ReplayZip,
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$OutDir = ".\r2_1_b_results"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$frozen=Join-Path $root "inputs\FROZEN_REVIEW_LABELS_METRICS.csv"
$ad=Join-Path $root "inputs\R2_1_A_D_MULTIVIEW_FEATURES_FROZEN.csv"

Write-Host "=== R2.1-B preflight ==="
& $Python -c "import sys,numpy,PIL,trimesh; print(sys.version); print('numpy',numpy.__version__); print('Pillow',PIL.__version__); print('trimesh',trimesh.__version__)"
if($LASTEXITCODE -ne 0){throw "Python dependency preflight failed"}
if(!(Test-Path (Join-Path $DatasetRoot "staged500\images"))){throw "Dataset staged500 images not found under: $DatasetRoot"}
if(!(Test-Path $CalibrationZip)){throw "CalibrationZip not found: $CalibrationZip"}
if(!(Test-Path $ReplayZip)){throw "ReplayZip not found: $ReplayZip"}

Write-Host "=== R2.1-B run ==="
& $Python (Join-Path $root "r2_1_b\scripts\run.py") `
  --frozen-table $frozen `
  --ad-features $ad `
  --dataset-root $DatasetRoot `
  --calibration-zip $CalibrationZip `
  --replay-zip $ReplayZip `
  --out-dir $OutDir
if($LASTEXITCODE -ne 0){throw "R2.1-B failed rc=$LASTEXITCODE"}
Write-Host "R2.1-B COMPLETE" -ForegroundColor Green
Write-Host "Evidence: $OutDir"
