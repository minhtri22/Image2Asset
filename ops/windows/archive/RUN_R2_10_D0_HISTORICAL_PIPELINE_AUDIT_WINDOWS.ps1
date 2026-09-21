param(
  [string]$Python = "D:\\I2A\\r1-xpu\\venv\\Scripts\\python.exe",
  [string]$DatasetRoot = "D:\\I2A\\r2-ycb",
  [string]$WorkspaceRoot = "D:\\WORK\\RESEARCH\\7.Image2Asset",
  [string]$ModelRoot = "D:\\I2A\\models",
  [string]$PythonRoot = "D:\\I2A\\r1-xpu"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
function Abs([string]$p){
  if([System.IO.Path]::IsPathRooted($p)){return [System.IO.Path]::GetFullPath($p)}
  return [System.IO.Path]::GetFullPath((Join-Path $root $p))
}
$pythonAbs=Abs $Python
$datasetAbs=Abs $DatasetRoot
$workspaceAbs=Abs $WorkspaceRoot
$modelAbs=Abs $ModelRoot
$pythonRootAbs=Abs $PythonRoot
if(!(Test-Path -LiteralPath $pythonAbs)){throw "Python not found: $pythonAbs"}
if(!(Test-Path -LiteralPath $datasetAbs)){throw "DatasetRoot not found: $datasetAbs"}
if(!(Test-Path -LiteralPath $workspaceAbs)){throw "WorkspaceRoot not found: $workspaceAbs"}

$collector=Join-Path $root "r2_10_d\collect_historical_pipeline_provenance.py"
$tests=Join-Path $root "r2_10_d\test_r2_10_d0_contract.py"
$out=Join-Path $root "r2_10_d0_historical_pipeline_provenance.json"

Write-Host "=== R2.10-D0 compile ===" -ForegroundColor Cyan
& $pythonAbs -m py_compile $collector $tests
if($LASTEXITCODE -ne 0){throw "R2.10-D0 compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D0 contract tests ===" -ForegroundColor Cyan
& $pythonAbs $tests
if($LASTEXITCODE -ne 0){throw "R2.10-D0 QA FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D0 zero-reconstruction provenance inventory ===" -ForegroundColor Cyan
& $pythonAbs $collector --repo-root $root --dataset-root $datasetAbs --workspace-root $workspaceAbs --model-root $modelAbs --python-root $pythonRootAbs --out $out
if($LASTEXITCODE -ne 0){throw "R2.10-D0 inventory FAIL rc=$LASTEXITCODE"}

$sha=(Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Host "R2.10-D0 INVENTORY COMPLETE" -ForegroundColor Green
Write-Host ("Report: " + $out)
Write-Host ("SHA256: " + $sha)
Write-Host "No reconstruction/model load/label/GT/holdout access was authorized."
