param(
  [string]$Python = "D:\\I2A\\r1-xpu\\venv\\Scripts\\python.exe"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
function Abs([string]$p){
  if([System.IO.Path]::IsPathRooted($p)){return [System.IO.Path]::GetFullPath($p)}
  return [System.IO.Path]::GetFullPath((Join-Path $root $p))
}
$pythonAbs=Abs $Python
if(!(Test-Path -LiteralPath $pythonAbs)){throw "Python not found: $pythonAbs"}
Push-Location $root
try {
  Write-Host "=== R2.10-C3 compile ===" -ForegroundColor Cyan
  & $pythonAbs -m py_compile ".\r2_10_c3\selective_acquisition.py" ".\r2_10_c3\test_r2_10_c3_contract.py"
  if($LASTEXITCODE -ne 0){throw "R2.10-C3 compile FAIL rc=$LASTEXITCODE"}
  Write-Host "=== R2.10-C3 contract tests ===" -ForegroundColor Cyan
  & $pythonAbs ".\r2_10_c3\test_r2_10_c3_contract.py"
  if($LASTEXITCODE -ne 0){throw "R2.10-C3 contract test FAIL rc=$LASTEXITCODE"}
} finally {
  Pop-Location
}
Write-Host "R2.10-C3 LOCAL QA PASS" -ForegroundColor Green
