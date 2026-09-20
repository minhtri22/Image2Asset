param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$Manifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json",
  [string]$HistoricalPackageRoot = "D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2",
  [string]$RuntimeRoot = "D:\I2A\r1-xpu",
  [string]$ModelsRoot = "D:\I2A\r1\models",
  [string]$OutputRoot = "D:\I2A\r2_10_d1_reconstruction",
  [string]$ReplayOutputRoot = "D:\I2A\r2_10_d1_f1_retry"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$runner=Join-Path $root "r2_10_d1\run_d1_resume95.py"
$tests=Join-Path $root "r2_10_d1\test_d1_resume95.py"
$auth=Join-Path $root "contracts\r2_10_d1_resume95_authorization.json"
$contract=Join-Path $root "contracts\r2_10_d1_reconstruction_execution.json"
$preflight=Join-Path $root "r2_10_d1_preflight_result.json"
$partial=Join-Path $root "r2_10_d1_reconstruction_result.json"
$f1=Join-Path $root "r2_10_d1_f1_failure_forensics.json"
$replay=Join-Path $root "r2_10_d1_f1_replay_result.json"
$out=Join-Path $root "r2_10_d1_resume95_result.json"

Write-Host "=== R2.10-D1 resume95 compile ===" -ForegroundColor Cyan
& $Python -m py_compile $runner $tests
if($LASTEXITCODE -ne 0){throw "D1 resume95 compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1 resume95 contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D1 resume95 tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1 resume 95 remaining cases ===" -ForegroundColor Cyan
Write-Host "Cases 1-4 preserved; case 5 uses replay-resolved artifact; execution begins only on the 95 not-yet-run cases."
Write-Host "Sequential; fail-fast; no automatic retry; a newly failed case cannot be retried under this authorization."
& $Python $runner --authorization $auth --contract $contract --preflight $preflight --partial $partial --f1-report $f1 --replay-report $replay --manifest $Manifest --historical-package-root $HistoricalPackageRoot --runtime-root $RuntimeRoot --models-root $ModelsRoot --output-root $OutputRoot --replay-output-root $ReplayOutputRoot --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count_expected,success_count,failed_count,resolved_prior_count,resume_target_count,elapsed_s |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D1 resume95 stopped. Do not retry a failed case; return the report for adjudication."}
Write-Host "D1 reconstruction COMPLETE 100/100." -ForegroundColor Green
Write-Host "Do not run Blender/scoring/labels/GT/holdout. Return the final report SHA for independent reconstruction-evidence audit."
