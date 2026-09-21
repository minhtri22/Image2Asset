param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$auditor=Join-Path $root "r2_10_d2\audit_d2_b_raw_dino.py"
$tests=Join-Path $root "r2_10_d2\test_d2_b_raw_dino_audit.py"
$result=Join-Path $root "r2_10_d2_b_dino_result.json"
$auth=Join-Path $root "contracts\r2_10_d2_b_dino_authorization.json"
$out=Join-Path $root "r2_10_d2_b_dino_integrity_audit.json"

Write-Host "=== R2.10-D2-B score-plane audit compile ===" -ForegroundColor Cyan
& $Python -m py_compile $auditor $tests
if($LASTEXITCODE -ne 0){throw "D2-B audit compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-B score-plane audit contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-B audit tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-B ZERO-MODEL independent raw-DINO audit ===" -ForegroundColor Cyan
Write-Host "Reads result/CSV/provenance only. No DINO inference, XFeat, ECDF, joint score, labels, GT or holdout."
& $Python $auditor --result $result --fresh-manifest $FreshManifest --authorization $auth --out $out
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count_expected,case_count_verified,raw_score_csv_sha256,provenance_json_sha256,raw_dino_score_set_sha256,checks_passed,checks_failed,d2_b_close_eligible,d2_c_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-B independent score-plane audit FAIL. Do not rerun DINO or start XFeat."}
Write-Host "D2-B independent raw-DINO score-plane audit PASS." -ForegroundColor Green
Write-Host "Return report SHA + raw_dino_score_set_sha256. D2-C remains unauthorized until formal D2-B close."
