param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$auditor=Join-Path $root "r2_10_d2\audit_d2_c_raw_xfeat.py"
$tests=Join-Path $root "r2_10_d2\test_d2_c_raw_xfeat_audit.py"
$result=Join-Path $root "r2_10_d2_c_xfeat_result.json"
$pair=Join-Path $root "r2_10_d2_c_xfeat_pairs.csv"
$diag=Join-Path $root "r2_10_d2_c_xfeat_pair_scores.csv"
$score=Join-Path $root "r2_10_d2_c_xfeat_raw_scores.csv"
$prov=Join-Path $root "r2_10_d2_c_xfeat_raw_scores.csv.provenance.json"
$auth=Join-Path $root "contracts\r2_10_d2_c_xfeat_authorization.json"
$out=Join-Path $root "r2_10_d2_c_xfeat_integrity_audit.json"

Write-Host "=== R2.10-D2-C independent audit compile ===" -ForegroundColor Cyan
& $Python -m py_compile $auditor $tests
if($LASTEXITCODE -ne 0){throw "D2-C audit compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-C independent-audit contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-C audit tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-C ZERO-MODEL independent pair/score-plane audit ===" -ForegroundColor Cyan
Write-Host "Independently recomputes coverage/view/case scores from raw pair evidence. No XFeat/Torch/adapter/ECDF/joint/labels/GT/holdout."
& $Python $auditor --result $result --pair-csv $pair --diagnostic-csv $diag --score-csv $score --provenance $prov --fresh-manifest $FreshManifest --authorization $auth --out $out
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count_verified,pair_rows_verified,low_match_case_count_verified,max_coverage_formula_abs_diff,max_view_score_formula_abs_diff,max_case_score_abs_diff,best_view_mismatches,metadata_mismatches,raw_pair_set_sha256,raw_xfeat_score_set_sha256,checks_passed,checks_failed,d2_c_close_eligible,rank_transform_authorized,joint_score_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-C independent audit FAIL. Do not rerun XFeat or apply ECDF."}
Write-Host "D2-C independent raw-XFeat pair/score audit PASS." -ForegroundColor Green
Write-Host "Return report SHA + raw_xfeat_score_set_sha256. ECDF/rank/joint remain unauthorized until formal D2-C close."
