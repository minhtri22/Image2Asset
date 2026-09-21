param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$runner=Join-Path $root "r2_10_d2\run_d2_e_joint_composition.py"
$tests=Join-Path $root "r2_10_d2\test_d2_e_joint_composition.py"
$auth=Join-Path $root "contracts\r2_10_d2_e_joint_authorization.json"
$audit=Join-Path $root "r2_10_d2_d_ecdf_integrity_audit.json"
$d2d=Join-Path $root "r2_10_d2_d_ecdf_result.json"
$dino=Join-Path $root "r2_10_d2_d_dino_rank.csv"
$xfeat=Join-Path $root "r2_10_d2_d_xfeat_rank.csv"
$joint=Join-Path $root "r2_10_d2_e_joint_scores.csv"
$prov=Join-Path $root "r2_10_d2_e_joint_provenance.json"
$out=Join-Path $root "r2_10_d2_e_joint_result.json"

Write-Host "=== R2.10-D2-E compile ===" -ForegroundColor Cyan
& $Python -m py_compile $runner $tests
if($LASTEXITCODE -ne 0){throw "D2-E compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-E contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-E tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-E ONE-SHOT deterministic conjunctive composition ===" -ForegroundColor Cyan
Write-Host "Computes only joint_score=min(DINO_rank,XFeat_rank) from audited rank planes. No models, ECDF, labels, GT, thresholds, risk evaluation or holdout."
& $Python $runner --authorization $auth --d2-d-audit $audit --d2-d-result $d2d --fresh-manifest $FreshManifest --dino-rank $dino --xfeat-rank $xfeat --joint-out $joint --provenance-out $prov --out $out
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,candidate_id,composition_rule,case_count,joint_csv_sha256,joint_score_set_sha256,joint_plane_sha256,provenance_json_sha256,joint_score_min,joint_score_max,bottleneck_counts,elapsed_s,label_evaluation_authorized,threshold_selection_authorized,risk_budget_evaluation_authorized |
    ConvertTo-Json -Depth 6
}
if($rc -ne 0){throw "D2-E stopped. Do NOT rerun if the one-shot marker was written; return the report for adjudication."}
Write-Host "D2-E conjunctive composition PASS. Labels/threshold/risk evaluation remain unauthorized; return report SHA + joint_score_set_sha256 + joint_plane_sha256." -ForegroundColor Green
