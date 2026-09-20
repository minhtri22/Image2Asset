param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$OutputRoot = "D:\I2A\r2_10_d1_reconstruction",
  [string]$RuntimeRoot = "D:\I2A\r1-xpu",
  [string]$Manifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$collector=Join-Path $root "r2_10_d1\collect_d1_f1_failure_forensics.py"
$tests=Join-Path $root "r2_10_d1\test_d1_f1_failure_forensics.py"
$aggregate=Join-Path $root "r2_10_d1_reconstruction_result.json"
$out=Join-Path $root "r2_10_d1_f1_failure_forensics.json"
$zip=Join-Path $root "r2_10_d1_f1_failure_forensics.zip"

Write-Host "=== R2.10-D1-F1 compile ===" -ForegroundColor Cyan
& $Python -m py_compile $collector $tests
if($LASTEXITCODE -ne 0){throw "D1-F1 compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1-F1 contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D1-F1 tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1-F1 zero-reconstruction failure forensics ===" -ForegroundColor Cyan
& $Python $collector --aggregate $aggregate --manifest $Manifest --output-root $OutputRoot --runtime-root $RuntimeRoot --out $out --zip $zip
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("Report SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
}
if(Test-Path -LiteralPath $zip){
  Write-Host ("ZIP: " + $zip)
  Write-Host ("ZIP SHA256: " + (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant())
}
if($rc -ne 0){throw "D1-F1 forensics incomplete rc=$rc. Reconstruction remains suspended."}
Write-Host "R2.10-D1-F1 FORENSICS COLLECTED" -ForegroundColor Green
Write-Host "Retry remains forbidden until independent adjudication."
