param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$auditor=Join-Path $root "r2_10_d2\audit_d2_d_ecdf_normalization.py"
$tests=Join-Path $root "r2_10_d2\test_d2_d_ecdf_normalization_audit.py"
$result=Join-Path $root "r2_10_d2_d_ecdf_result.json"
$auth=Join-Path $root "contracts\r2_10_d2_d_ecdf_authorization.json"
$bAudit=Join-Path $root "r2_10_d2_b_dino_integrity_audit.json"
$cAudit=Join-Path $root "r2_10_d2_c_xfeat_integrity_audit.json"
$dinoRaw=Join-Path $root "r2_10_d2_b_dino_raw_scores.csv"
$xfeatRaw=Join-Path $root "r2_10_d2_c_xfeat_raw_scores.csv"
$ref=Join-Path $root "evidence\r2_10_a\ECDF_REFERENCE.json"
$dinoRank=Join-Path $root "r2_10_d2_d_dino_rank.csv"
$xfeatRank=Join-Path $root "r2_10_d2_d_xfeat_rank.csv"
$prov=Join-Path $root "r2_10_d2_d_ecdf_provenance.json"
$out=Join-Path $root "r2_10_d2_d_ecdf_integrity_audit.json"

Write-Host "=== R2.10-D2-D independent audit compile ===" -ForegroundColor Cyan
& $Python -m py_compile $auditor $tests
if($LASTEXITCODE -ne 0){throw "D2-D audit compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-D independent-audit contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-D audit tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-D ZERO-MODEL independent ECDF audit ===" -ForegroundColor Cyan
Write-Host "Recomputes all 200 ranks from frozen raw planes + frozen ECDF reference. No runner import, joint score, labels, GT, thresholds or holdout."
& $Python $auditor --result $result --authorization $auth --d2-b-audit $bAudit --d2-c-audit $cAudit --fresh-manifest $FreshManifest --dino-raw $dinoRaw --xfeat-raw $xfeatRaw --ecdf-reference $ref --dino-rank $dinoRank --xfeat-rank $xfeatRank --provenance $prov --out $out
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,dino_case_count_verified,xfeat_case_count_verified,dino_rank_set_sha256,xfeat_rank_set_sha256,dino_max_rank_abs_diff,xfeat_max_rank_abs_diff,checks_passed,checks_failed,d2_d_close_eligible,joint_score_authorized,label_evaluation_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-D independent normalization audit FAIL. Do not rerun normalization or compute joint score."}
Write-Host "D2-D independent frozen-ECDF audit PASS." -ForegroundColor Green
Write-Host "Return report SHA + both rank-set SHA256 values. Joint composition remains unauthorized until formal D2-D close."
