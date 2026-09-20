param(
  [string]$Python = "D:\\I2A\\r1-xpu\\venv\\Scripts\\python.exe",
  [string]$DatasetRoot = "D:\\I2A\\r2-ycb",
  [string]$OutFile = ".\\r2_10_c4_a_materializer_qualification.json"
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

& $pythonAbs -m py_compile (Join-Path $root "r2_10_c4_a\qualify_materializer.py") (Join-Path $root "r2_10_c4_a\test_r2_10_c4_a_contract.py")
if($LASTEXITCODE -ne 0){throw "R2.10-C4-A compile FAIL rc=$LASTEXITCODE"}

& $pythonAbs (Join-Path $root "r2_10_c4_a\test_r2_10_c4_a_contract.py")
if($LASTEXITCODE -ne 0){throw "R2.10-C4-A contract QA FAIL rc=$LASTEXITCODE"}

& $pythonAbs (Join-Path $root "r2_10_c4_a\qualify_materializer.py") --dataset-root $datasetAbs --out $outAbs
if($LASTEXITCODE -ne 0){throw "R2.10-C4-A qualification FAIL; inspect $outAbs"}

Write-Host "R2.10-C4-A RGBA_MATERIALIZER_QUALIFIED: $outAbs" -ForegroundColor Green
