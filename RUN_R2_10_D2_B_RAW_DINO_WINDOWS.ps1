param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json",
  [string]$RenderRoot = "D:\I2A\r2_10_d2_neutral_renders",
  [string]$DinoModelDir = "D:\I2A\models\dino-vitb16-f010b059",
  [string]$StagingRoot = "D:\I2A\r2_10_d2_b_dino_staging"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$runner=Join-Path $root "r2_10_d2\run_d2_b_raw_dino.py"
$tests=Join-Path $root "r2_10_d2\test_d2_b_raw_dino.py"
$auth=Join-Path $root "contracts\r2_10_d2_b_dino_authorization.json"
$audit=Join-Path $root "r2_10_d2_a_integrity_audit.json"
$contract=Join-Path $root "contracts\r2_10_d2_label_free_scoring_freeze.json"
$renderResult=Join-Path $root "r2_10_d2_a_render_result.json"
$outcsv=Join-Path $root "r2_10_d2_b_dino_raw_scores.csv"
$out=Join-Path $root "r2_10_d2_b_dino_result.json"

Write-Host "=== R2.10-D2-B compile ===" -ForegroundColor Cyan
& $Python -m py_compile $runner $tests
if($LASTEXITCODE -ne 0){throw "D2-B compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-B contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-B tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-B ONE-SHOT raw DINO scoring ===" -ForegroundColor Cyan
Write-Host "Exact fresh100 sources + audited 2600-render set + pinned DINO. No XFeat/ECDF/joint score/labels/GT/holdout."
& $Python $runner --authorization $auth --d2-a-audit $audit --d2-contract $contract --d2-a-result $renderResult --fresh-manifest $FreshManifest --render-root $RenderRoot --dino-model-dir $DinoModelDir --python $Python --staging-root $StagingRoot --out-csv $outcsv --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count,views_per_case,raw_score_csv_sha256,provenance_json_sha256,raw_dino_score_set_sha256,score_min,score_max,elapsed_s,d2_c_authorized,rank_transform_authorized,joint_score_authorized,label_evaluation_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-B stopped. Do NOT rerun; if the one-shot marker was written, return the report for adjudication."}
Write-Host "D2-B raw DINO scoring PASS. D2-C and all composition/evaluation remain unauthorized; return report SHA + raw_dino_score_set_sha256." -ForegroundColor Green
