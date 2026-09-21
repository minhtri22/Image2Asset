param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$Manifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json",
  [string]$OutputRoot = "D:\I2A\r2_10_d1_reconstruction",
  [string]$ReplayOutputRoot = "D:\I2A\r2_10_d1_f1_retry"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$auditor=Join-Path $root "r2_10_d1\audit_d1_complete_evidence.py"
$tests=Join-Path $root "r2_10_d1\test_d1_complete_evidence_audit.py"
$aggregate=Join-Path $root "r2_10_d1_resume95_result.json"
$contract=Join-Path $root "contracts\r2_10_d1_reconstruction_execution.json"
$partial=Join-Path $root "r2_10_d1_reconstruction_result.json"
$f1=Join-Path $root "r2_10_d1_f1_failure_forensics.json"
$replay=Join-Path $root "r2_10_d1_f1_replay_result.json"
$auth=Join-Path $root "contracts\r2_10_d1_resume95_authorization.json"
$out=Join-Path $root "r2_10_d1_complete_evidence_audit.json"

Write-Host "=== R2.10-D1 independent evidence audit compile ===" -ForegroundColor Cyan
& $Python -m py_compile $auditor $tests
if($LASTEXITCODE -ne 0){throw "D1 evidence-audit compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1 evidence-audit contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D1 evidence-audit tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D1 zero-inference independent reconstruction evidence audit ===" -ForegroundColor Cyan
Write-Host "No model load, no reconstruction, no Blender/scoring/labels/GT/holdout."
& $Python $auditor --aggregate $aggregate --contract $contract --manifest $Manifest --partial $partial --f1-report $f1 --replay-report $replay --authorization $auth --output-root $OutputRoot --replay-output-root $ReplayOutputRoot --out $out
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,artifact_count_verified,artifact_hash_unique_count,artifact_total_bytes,artifact_set_sha256,checks_passed,checks_failed,d1_close_eligible,downstream_scoring_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D1 independent evidence audit FAIL. Do not run reconstruction or downstream stages."}
Write-Host "D1 INDEPENDENT RECONSTRUCTION EVIDENCE AUDIT PASS." -ForegroundColor Green
Write-Host "Return the report SHA and artifact_set_sha256. Downstream scoring remains unauthorized until formal D1 close."
