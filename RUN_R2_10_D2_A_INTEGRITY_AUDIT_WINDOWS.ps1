param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$RenderRoot = "D:\I2A\r2_10_d2_neutral_renders"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
$auditor=Join-Path $root "r2_10_d2\audit_d2_a_render_integrity.py"
$tests=Join-Path $root "r2_10_d2\test_d2_a_render_integrity.py"
$result=Join-Path $root "r2_10_d2_a_render_result.json"
$auth=Join-Path $root "contracts\r2_10_d2_a_render_authorization.json"
$out=Join-Path $root "r2_10_d2_a_integrity_audit.json"

Write-Host "=== R2.10-D2-A integrity audit compile ===" -ForegroundColor Cyan
& $Python -m py_compile $auditor $tests
if($LASTEXITCODE -ne 0){throw "D2-A audit compile FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-A integrity-audit contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2-A audit tests FAIL rc=$LASTEXITCODE"}

Write-Host "=== R2.10-D2-A ZERO-RENDER independent integrity audit ===" -ForegroundColor Cyan
Write-Host "Reads/hashes/decodes the existing 2600 PNGs only. No Blender, DINO, XFeat, ECDF, labels, GT or holdout."
& $Python $auditor --result $result --render-root $RenderRoot --authorization $auth --out $out
$rc=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content -LiteralPath $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,case_directories_verified,views_per_case,png_count_verified,render_total_bytes_verified,render_set_sha256,checks_passed,checks_failed,d2_a_close_eligible,d2_b_authorized,d2_c_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2-A independent integrity audit FAIL. Do not render or score anything."}
Write-Host "D2-A independent render integrity audit PASS." -ForegroundColor Green
Write-Host "Return report SHA + render_set_sha256. D2-B/D2-C remain unauthorized until formal D2-A close."
