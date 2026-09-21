param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json",
  [string]$RenderRoot = "D:\I2A\r2_10_d2_neutral_renders",
  [string]$XFeatRepoDir = $env:I2A_XFEAT_REPO,
  [string]$StagingRoot = "D:\I2A\r2_10_d2_c_xfeat_staging"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
if([string]::IsNullOrWhiteSpace($XFeatRepoDir)){
  $candidates=@(
    "D:\I2A\models\xfeat-e92685f",
    "D:\I2A\accelerated_features",
    "D:\I2A\xfeat\accelerated_features",
    "D:\I2A\models\accelerated_features"
  )
  foreach($c in $candidates){
    Write-Host ("Probe XFeat candidate: " + $c) -ForegroundColor DarkGray
    if((Test-Path (Join-Path $c ".git")) -and (Test-Path (Join-Path $c "weights\xfeat.pt"))){
      $XFeatRepoDir=$c; Write-Host ("Resolved XFeat repo: " + $XFeatRepoDir) -ForegroundColor Green; break
    }
  }
}
if([string]::IsNullOrWhiteSpace($XFeatRepoDir)){
  throw "XFeat repo path not resolved. Set I2A_XFEAT_REPO or pass -XFeatRepoDir. Do not clone/change dependency under this authorization."
}

$runner=Join-Path $root "r2_10_d2\run_d2_c_raw_xfeat.py"
$tests=Join-Path $root "r2_10_d2\test_d2_c_raw_xfeat.py"
$auth=Join-Path $root "contracts\r2_10_d2_c_xfeat_authorization.json"
$c0=Join-Path $root "r2_10_d2_c0_compatibility_result.json"
$contract=Join-Path $root "contracts\r2_10_d2_label_free_scoring_freeze.json"
$audit=Join-Path $root "r2_10_d2_a_integrity_audit.json"
$renderResult=Join-Path $root "r2_10_d2_a_render_result.json"
$pair=Join-Path $root "r2_10_d2_c_xfeat_pairs.csv"
$diag=Join-Path $root "r2_10_d2_c_xfeat_pair_scores.csv"
$score=Join-Path $root "r2_10_d2_c_xfeat_raw_scores.csv"
$prov=Join-Path $root "r2_10_d2_c_xfeat_raw_scores.csv.provenance.json"
$out=Join-Path $root "r2_10_d2_c_xfeat_result.json"

Write-Host "=== R2.10-D2-C compile ===" -ForegroundColor Cyan
& $Python -m py_compile $runner $tests
if($LASTEXITCODE -ne 0){throw "D2-C compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-C contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-C tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-C ONE-SHOT fresh100 raw XFeat extraction/scoring ===" -ForegroundColor Cyan
Write-Host ("XFeat repo: " + $XFeatRepoDir)
Write-Host "Exact 100 sources + audited 2600 renders + qualified adapter. Low-match cases retained. No ECDF/rank/joint/labels/GT/holdout."
& $Python $runner --authorization $auth --c0-result $c0 --d2-contract $contract --d2-a-audit $audit --d2-a-result $renderResult --fresh-manifest $FreshManifest --render-root $RenderRoot --xfeat-repo $XFeatRepoDir --staging-root $StagingRoot --pair-out $pair --diagnostic-out $diag --score-out $score --provenance-out $prov --out $out
$rc=$LASTEXITCODE

if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count,views_per_case,pair_rows,low_match_case_count,pair_csv_sha256,diagnostic_csv_sha256,raw_score_csv_sha256,provenance_json_sha256,raw_pair_set_sha256,raw_xfeat_score_set_sha256,score_min,score_max,elapsed_s,rank_transform_authorized,joint_score_authorized,label_evaluation_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-C stopped. Do NOT rerun if the one-shot marker was written; return the report for adjudication."}
Write-Host "D2-C raw XFeat PASS. ECDF/rank/joint/evaluation remain unauthorized; return report SHA + raw_xfeat_score_set_sha256." -ForegroundColor Green
