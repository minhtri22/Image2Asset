param(
  [string]$Python = "D:\\I2A\\r1-xpu\\venv\\Scripts\\python.exe",
  [string]$DatasetRoot = "D:\\I2A\\r2-ycb"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
function Abs([string]$p){
  if([System.IO.Path]::IsPathRooted($p)){return [System.IO.Path]::GetFullPath($p)}
  return [System.IO.Path]::GetFullPath((Join-Path $root $p))
}
$pythonAbs=Abs $Python
$datasetAbs=Abs $DatasetRoot
if(!(Test-Path -LiteralPath $pythonAbs)){throw "Python not found: $pythonAbs"}
if(!(Test-Path -LiteralPath $datasetAbs)){throw "DatasetRoot not found: $datasetAbs"}

Write-Host "=== R2.10-C4-B compile ===" -ForegroundColor Cyan
& $pythonAbs -m py_compile (Join-Path $root "r2_10_c4_b\materialize_fresh_rgba.py") (Join-Path $root "r2_10_c4_b\test_r2_10_c4_b_contract.py")
if($LASTEXITCODE -ne 0){throw "R2.10-C4-B compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-C4-B contract tests ===" -ForegroundColor Cyan
& $pythonAbs (Join-Path $root "r2_10_c4_b\test_r2_10_c4_b_contract.py")
if($LASTEXITCODE -ne 0){throw "R2.10-C4-B QA FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-C4-B fresh RGBA materialization ===" -ForegroundColor Cyan
& $pythonAbs (Join-Path $root "r2_10_c4_b\materialize_fresh_rgba.py") --dataset-root $datasetAbs --repo-root $root
if($LASTEXITCODE -ne 0){throw "R2.10-C4-B materialization FAIL rc=$LASTEXITCODE"}

Write-Host "R2.10-C4-B COMPLETE" -ForegroundColor Green
Write-Host ("Manifest: " + (Join-Path $datasetAbs "fresh_dev100_r2_10\manifest.json"))
Write-Host ("Report:   " + (Join-Path $root "r2_10_c4_b_materialization_result.json"))
