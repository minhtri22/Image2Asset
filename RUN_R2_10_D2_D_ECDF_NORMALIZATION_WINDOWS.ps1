param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$runner=Join-Path $root "r2_10_d2\run_d2_d_ecdf_normalization.py"
$tests=Join-Path $root "r2_10_d2\test_d2_d_ecdf_normalization.py"
$auth=Join-Path $root "contracts\r2_10_d2_d_ecdf_authorization.json"
$bAudit=Join-Path $root "r2_10_d2_b_dino_integrity_audit.json"
$cAudit=Join-Path $root "r2_10_d2_c_xfeat_integrity_audit.json"
$dinoRaw=Join-Path $root "r2_10_d2_b_dino_raw_scores.csv"
$xfeatRaw=Join-Path $root "r2_10_d2_c_xfeat_raw_scores.csv"
$ref=Join-Path $root "evidence\r2_10_a\ECDF_REFERENCE.json"
$dinoOut=Join-Path $root "r2_10_d2_d_dino_rank.csv"
$xfeatOut=Join-Path $root "r2_10_d2_d_xfeat_rank.csv"
$prov=Join-Path $root "r2_10_d2_d_ecdf_provenance.json"
$out=Join-Path $root "r2_10_d2_d_ecdf_result.json"

Write-Host "=== R2.10-D2-D compile ===" -ForegroundColor Cyan
& $Python -m py_compile $runner $tests
if($LASTEXITCODE -ne 0){throw "D2-D compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-D contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-D tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-D ONE-SHOT frozen ECDF normalization ===" -ForegroundColor Cyan
Write-Host "Creates separate DINO-rank and XFeat-rank planes only. No joint score, labels, GT, thresholds or holdout."
& $Python $runner --authorization $auth --d2-b-audit $bAudit --d2-c-audit $cAudit --fresh-manifest $FreshManifest --dino-raw $dinoRaw --xfeat-raw $xfeatRaw --ecdf-reference $ref --dino-out $dinoOut --xfeat-out $xfeatOut --provenance-out $prov --out $out
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count,dino_rank_csv_sha256,dino_rank_set_sha256,xfeat_rank_csv_sha256,xfeat_rank_set_sha256,provenance_json_sha256,dino_rank_min,dino_rank_max,xfeat_rank_min,xfeat_rank_max,elapsed_s,joint_score_authorized,label_evaluation_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-D stopped. Do NOT rerun if the one-shot marker was written; return the report for adjudication."}
Write-Host "D2-D frozen ECDF normalization PASS. Joint composition remains unauthorized; return report SHA + both rank-set SHA256 values." -ForegroundColor Green
