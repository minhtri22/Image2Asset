param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
  [string]$OutputRoot = "D:\I2A\r2_10_d2_neutral_renders"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$runner=Join-Path $root "r2_10_d2\run_d2_a_neutral_render.py"
$tests=Join-Path $root "r2_10_d2\test_d2_a_neutral_render.py"
$auth=Join-Path $root "contracts\r2_10_d2_a_render_authorization.json"
$preflight=Join-Path $root "r2_10_d2_preflight_result.json"
$contract=Join-Path $root "contracts\r2_10_d2_label_free_scoring_freeze.json"
$audit=Join-Path $root "r2_10_d1_complete_evidence_audit.json"
$manifest=Join-Path $root "r2_10_d2_a_render_manifest.json"
$out=Join-Path $root "r2_10_d2_a_render_result.json"

Write-Host "=== R2.10-D2-A compile ===" -ForegroundColor Cyan
& $Python -m py_compile $runner $tests
if($LASTEXITCODE -ne 0){throw "D2-A compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-A contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-A tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-A ONE-SHOT neutral render materialization ===" -ForegroundColor Cyan
Write-Host "100 verified GLBs x 26 frozen neutral views = 2600 PNGs."
Write-Host "No DINO/XFeat load or scoring; no ECDF/joint score; no labels/GT/holdout."
& $Python $runner --authorization $auth --preflight $preflight --d2-contract $contract --d1-audit $audit --blender $Blender --output-root $OutputRoot --render-manifest $manifest --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_count,views_per_case,png_count,render_total_bytes,render_set_sha256,elapsed_s,d2_b_authorized,d2_c_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-A stopped. Do NOT rerun; the one-shot authorization is consumed by the attempt marker. Return the report for adjudication."}
Write-Host "D2-A materialization PASS. D2-B/D2-C remain unauthorized; return report SHA + render_set_sha256." -ForegroundColor Green
