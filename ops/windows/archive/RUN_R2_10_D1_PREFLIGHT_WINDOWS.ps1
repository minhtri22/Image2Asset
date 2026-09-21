param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$HistoricalPackageRoot = "D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2",
  [string]$RuntimeRoot = "D:\I2A\r1-xpu",
  [string]$ModelsRoot = "D:\I2A\r1\models",
  [string]$Manifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json",
  [string]$OutputRoot = "D:\I2A\r2_10_d1_reconstruction"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$pre=Join-Path $root "r2_10_d1\preflight_d1_execution.py"
$tests=Join-Path $root "r2_10_d1\test_d1_preflight_contract.py"
$contract=Join-Path $root "contracts\r2_10_d1_reconstruction_execution.json"
$d01=Join-Path $root "r2_10_d0_1_exact_pipeline_fingerprint.json"
$out=Join-Path $root "r2_10_d1_preflight_result.json"

Write-Host "=== R2.10-D1 compile ===" -ForegroundColor Cyan
& $Python -m py_compile $pre $tests
if($LASTEXITCODE -ne 0){throw "D1 compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1 contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D1 tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1 zero-reconstruction preflight ===" -ForegroundColor Cyan
& $Python $pre --contract $contract --d0-1-report $d01 --manifest $Manifest --historical-package-root $HistoricalPackageRoot --runtime-root $RuntimeRoot --models-root $ModelsRoot --output-root $OutputRoot --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  $sha=(Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant()
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + $sha)
  $r=Get-Content -LiteralPath $out -Raw | ConvertFrom-Json
  $bad=@($r.checks | Where-Object { $_.status -ne "PASS" })
  if($bad.Count -gt 0){
    Write-Host "=== R2.10-D1 non-PASS checks ===" -ForegroundColor Yellow
    $bad | ConvertTo-Json -Depth 10
  }
  Write-Host "=== R2.10-D1 runtime probe ===" -ForegroundColor Cyan
  $r.runtime_probe | ConvertTo-Json -Depth 8
}
if($rc -ne 0){throw "D1 preflight did not PASS rc=$rc. Reconstruction remains forbidden."}
Write-Host "R2.10-D1 PREFLIGHT PASS" -ForegroundColor Green
Write-Host "Independent review is still required before reconstruction authorization."
Write-Host "No model load/reconstruction/Blender/scoring/label/GT/holdout access was authorized."
