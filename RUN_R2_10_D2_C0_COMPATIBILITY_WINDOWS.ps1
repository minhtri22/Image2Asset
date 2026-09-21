param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$adapter=Join-Path $root "r2_10_d2\xfeat_fresh_adapter.py"
$qual=Join-Path $root "r2_10_d2\qualify_d2_c0_xfeat_adapter.py"
$tests=Join-Path $root "r2_10_d2\test_d2_c0_xfeat_adapter.py"
$out=Join-Path $root "r2_10_d2_c0_compatibility_result.json"

Write-Host "=== R2.10-D2-C0 compile ===" -ForegroundColor Cyan
& $Python -m py_compile $adapter $qual $tests
if($LASTEXITCODE -ne 0){throw "D2-C0 compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-C0 contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-C0 tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-C0 ZERO-FRESH / ZERO-MODEL compatibility qualification ===" -ForegroundColor Cyan
Write-Host "Replays archived unlabeled historical XFeat pair evidence only. No fresh100, model inference, labels, GT, ECDF, joint score or holdout."
& $Python $qual --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,historical_pair_rows,historical_cases,max_coverage_formula_abs_diff,max_view_score_formula_abs_diff,case_score_mismatches,best_view_mismatches,adapter_git_blob_sha,fresh_d2_c_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-C0 compatibility qualification FAIL. Do not execute fresh XFeat."}
Write-Host "D2-C0 compatibility qualification PASS. Fresh D2-C remains unauthorized pending independent adjudication." -ForegroundColor Green
