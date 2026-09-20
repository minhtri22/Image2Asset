param(
  [string]$Python = "D:\\I2A\\r1-xpu\\venv\\Scripts\\python.exe",
  [string]$DatasetRoot = "D:\\I2A\\r2-ycb",
  [string]$OutFile = ".\\r2_10_c3_selective_acquisition.json",
  [string]$EvidenceDir = ".\\r2_10_c3_object_evidence"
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
$evAbs=Abs $EvidenceDir
if(!(Test-Path -LiteralPath $pythonAbs)){throw "Python not found: $pythonAbs"}
if(!(Test-Path -LiteralPath $datasetAbs)){throw "DatasetRoot not found: $datasetAbs"}
& $pythonAbs (Join-Path $root "r2_10_c3\selective_acquisition.py") --dataset-root $datasetAbs --out $outAbs --evidence-dir $evAbs
$rc=$LASTEXITCODE
if($rc -ne 0){throw "R2.10-C3 selective acquisition failed rc=$rc; inspect $outAbs"}
Write-Host "R2.10-C3 SELECTIVE_ACQUISITION_PASS: $outAbs" -ForegroundColor Green
