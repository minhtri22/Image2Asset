param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$auditor=Join-Path $root "r2_10_d2\audit_d2_e_joint_composition.py"
$tests=Join-Path $root "r2_10_d2\test_d2_e_joint_composition_audit.py"
$result=Join-Path $root "r2_10_d2_e_joint_result.json"
$auth=Join-Path $root "contracts\r2_10_d2_e_joint_authorization.json"
$d2dAudit=Join-Path $root "r2_10_d2_d_ecdf_integrity_audit.json"
$dino=Join-Path $root "r2_10_d2_d_dino_rank.csv"
$xfeat=Join-Path $root "r2_10_d2_d_xfeat_rank.csv"
$joint=Join-Path $root "r2_10_d2_e_joint_scores.csv"
$prov=Join-Path $root "r2_10_d2_e_joint_provenance.json"
$out=Join-Path $root "r2_10_d2_e_joint_integrity_audit.json"

Write-Host "=== R2.10-D2-E independent audit compile ===" -ForegroundColor Cyan
& $Python -m py_compile $auditor $tests
if($LASTEXITCODE -ne 0){throw "D2-E audit compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-E independent-audit contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-E audit tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-E ZERO-MODEL independent joint-plane audit ===" -ForegroundColor Cyan
Write-Host "Recomputes exact min(DINO_rank,XFeat_rank) + bottleneck for all 100 cases. No runner import, models, ECDF, labels, GT, thresholds, risk evaluation or holdout."
& $Python $auditor --result $result --authorization $auth --d2-d-audit $d2dAudit --fresh-manifest $FreshManifest --dino-rank $dino --xfeat-rank $xfeat --joint-csv $joint --provenance $prov --out $out
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count_verified,joint_score_set_sha256,joint_plane_sha256,max_joint_score_abs_diff,bottleneck_counts_verified,checks_passed,checks_failed,d2_e_close_eligible,label_evaluation_authorized,threshold_selection_authorized,risk_budget_evaluation_authorized |
    ConvertTo-Json -Depth 6
}
if($rc -ne 0){throw "D2-E independent joint-plane audit FAIL. Do not rerun composition or open evaluation."}
Write-Host "D2-E independent conjunctive joint-plane audit PASS." -ForegroundColor Green
Write-Host "Return report SHA + joint_score_set_sha256 + joint_plane_sha256. Evaluation remains unauthorized until formal D2-E close."
