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
$runner=Join-Path $root "r2_10_d1\run_d1_reconstruction.py"
$tests=Join-Path $root "r2_10_d1\test_d1_execution_contract.py"
$contract=Join-Path $root "contracts\r2_10_d1_reconstruction_execution.json"
$auth=Join-Path $root "contracts\r2_10_d1_execution_authorization.json"
$preflight=Join-Path $root "r2_10_d1_preflight_result.json"
$out=Join-Path $root "r2_10_d1_reconstruction_result.json"

Write-Host "=== R2.10-D1 execution compile ===" -ForegroundColor Cyan
& $Python -m py_compile $runner $tests
if($LASTEXITCODE -ne 0){throw "D1 execution compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1 execution contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D1 execution tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1 authorized sequential reconstruction ===" -ForegroundColor Cyan
Write-Host "100 frozen cases; concurrency=1; fail-fast; resumable; no automatic retry."
& $Python $runner --contract $contract --authorization $auth --preflight $preflight --manifest $Manifest --historical-package-root $HistoricalPackageRoot --runtime-root $RuntimeRoot --models-root $ModelsRoot --output-root $OutputRoot --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  $sha=(Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant()
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + $sha)
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count_expected,success_count,failed_count,elapsed_s |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D1 reconstruction stopped rc=$rc. Inspect the first failed case evidence; do not change model/params/device."}
Write-Host "R2.10-D1 RECONSTRUCTION COMPLETE 100/100" -ForegroundColor Green
Write-Host "Do not run Blender/scoring/labels/GT/holdout. Return the report SHA for independent adjudication."
