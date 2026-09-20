param(
  [string]$Python = "D:\\I2A\\r1-xpu\\venv\\Scripts\\python.exe",
  [string]$DatasetRoot = "D:\\I2A\\r2-ycb",
  [string]$OutFile = ".\\r2_10_c2_1_repaired_remote_preflight.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
function Abs([string]$p){
  if([System.IO.Path]::IsPathRooted($p)){return [System.IO.Path]::GetFullPath($p)}
  return [System.IO.Path]::GetFullPath((Join-Path $root $p))
}
$pythonAbs=Abs $Python
$datasetAbs=Abs $DatasetRoot
$outAbs=Abs $OutFile
if(!(Test-Path -LiteralPath $pythonAbs)){throw "Python not found: $pythonAbs"}
if(!(Test-Path -LiteralPath $datasetAbs)){throw "DatasetRoot not found: $datasetAbs"}
& $pythonAbs (Join-Path $root "r2_10_c2_1\remote_acquisition_preflight.py") --dataset-root $datasetAbs --out $outAbs
if($LASTEXITCODE -ne 0){throw "R2.10-C2.1 repaired remote preflight failed rc=$LASTEXITCODE"}
Write-Host "R2.10-C2.1 repaired remote preflight COMPLETE: $outAbs" -ForegroundColor Green
