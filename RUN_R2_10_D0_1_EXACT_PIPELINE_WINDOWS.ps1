param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$HistoricalPackageRoot = "D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2",
  [string]$RuntimeRoot = "D:\I2A\r1-xpu",
  [string]$ModelsRoot = "D:\I2A\r1\models",
  [string]$DatasetRoot = "D:\I2A\r2-ycb"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$verifier=Join-Path $root "r2_10_d\verify_exact_historical_pipeline.py"
$tests=Join-Path $root "r2_10_d\test_r2_10_d0_1_contract.py"
$out=Join-Path $root "r2_10_d0_1_exact_pipeline_fingerprint.json"
$d0=Join-Path $root "r2_10_d0_historical_pipeline_provenance.json"

Write-Host "=== R2.10-D0.1 compile ===" -ForegroundColor Cyan
& $Python -m py_compile $verifier $tests
if($LASTEXITCODE -ne 0){throw "D0.1 compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D0.1 contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D0.1 tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D0.1 exact historical pipeline fingerprint ===" -ForegroundColor Cyan
& $Python $verifier --repo-root $root --d0-report $d0 --historical-package-root $HistoricalPackageRoot --runtime-root $RuntimeRoot --models-root $ModelsRoot --dataset-root $DatasetRoot --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  $sha=(Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant()
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + $sha)
}
if($rc -ne 0){throw "D0.1 did not reach PASS_EXACT_REUSE rc=$rc. Reconstruction remains forbidden."}
Write-Host "R2.10-D0.1 PASS_EXACT_REUSE" -ForegroundColor Green
Write-Host "No reconstruction/model load/label/GT/holdout access was authorized."
