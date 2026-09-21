param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$Manifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json",
  [string]$HistoricalPackageRoot = "D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2",
  [string]$RuntimeRoot = "D:\I2A\r1-xpu",
  [string]$ModelsRoot = "D:\I2A\r1\models",
  [string]$OriginalOutputRoot = "D:\I2A\r2_10_d1_reconstruction",
  [string]$OutputRoot = "D:\I2A\r2_10_d1_f1_retry"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$runner=Join-Path $root "r2_10_d1\run_d1_f1_single_replay.py"
$tests=Join-Path $root "r2_10_d1\test_d1_f1_single_replay.py"
$auth=Join-Path $root "contracts\r2_10_d1_f1_replay_authorization.json"
$contract=Join-Path $root "contracts\r2_10_d1_reconstruction_execution.json"
$preflight=Join-Path $root "r2_10_d1_preflight_result.json"
$f1=Join-Path $root "r2_10_d1_f1_failure_forensics.json"
$partial=Join-Path $root "r2_10_d1_reconstruction_result.json"
$out=Join-Path $root "r2_10_d1_f1_replay_result.json"

Write-Host "=== R2.10-D1-F1 replay compile ===" -ForegroundColor Cyan
& $Python -m py_compile $runner $tests
if($LASTEXITCODE -ne 0){throw "D1-F1 replay compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1-F1 replay contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D1-F1 replay tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1-F1 ONE authorized replay: 022_windex_bottle__v08 ===" -ForegroundColor Yellow
Write-Host "Attempt 2 only; exact frozen pipeline; separate output root; no automatic retry."
& $Python $runner --authorization $auth --contract $contract --preflight $preflight --f1-report $f1 --partial $partial --manifest $Manifest --historical-package-root $HistoricalPackageRoot --runtime-root $RuntimeRoot --models-root $ModelsRoot --original-output-root $OriginalOutputRoot --output-root $OutputRoot --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,case_id,attempt_number,artifact_sha256,elapsed_s,interpretation,full_resume_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D1-F1 replay FAILED. Do not retry again; full D1 remains suspended."}
Write-Host "D1-F1 replay PASS. Full D1 resume is still NOT authorized; return report SHA for adjudication." -ForegroundColor Green
