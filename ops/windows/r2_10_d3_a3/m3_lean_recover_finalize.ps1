param(
    [string]$CanonicalRoot = "D:\I2A\r2_10_d3_a3_m3_neutral_renders",
    [string]$TempRoot = "D:\I2A\r2_10_d3_a3_m3_continuation_temp",
    [string]$MetaRoot = "D:\I2A\r2_10_d3_a3_m3",
    [string]$ContinuationMetaRoot = "D:\I2A\r2_10_d3_a3_m3_continuation",
    [string]$OutRoot = "D:\I2A\r2_10_d3_a3_m3_final"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m3_lean_finalize.json"
$RunnerPath = "research/current/r2_10_d3_a3/src/m3_lean_recover_finalize.py"
$TestPath = "research/current/r2_10_d3_a3/src/test_m3_lean_recover_finalize.py"
$ExpectedToken = "R2.10-D3-A3-M3-LEAN-FINALIZE-v1"

Write-Host "=== R2.10-D3-A3-M3 LEAN RECOVERY + FINALIZE ==="
Write-Host "ONE CLICK: verify failed F2 temp outputs -> decoded overlap check -> admit missing 180 -> final 2600 audit."
Write-Host "NO BLENDER RENDERING. NO scoring/review/holdout."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_LEAN_RECOVERY_FINALIZE_M3") { throw "Lean M3 finalization authorization inactive." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true) { throw "Lean finalization authorization false." }
if ($Auth.rendering_authorized -ne $false) { throw "Rendering must remain closed." }
if ($Auth.canonical_admission_authorized -ne $true) { throw "Canonical admission not authorized." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state mismatch." }

foreach ($binding in $Auth.bindings.PSObject.Properties) {
    $path=[string]$binding.Name; $expected=[string]$binding.Value
    if (-not (Test-Path -LiteralPath $path)) { throw "Bound file missing: $path" }
    $actual=(& git hash-object -- $path).Trim()
    if ($actual -ne $expected) { throw "Bound blob drift: $path expected=$expected actual=$actual" }
}

$SelfBlob = (& git hash-object -- $MyInvocation.MyCommand.Path).Trim()
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) { throw "Launcher blob drift." }

python -m pytest $TestPath -q
if ($LASTEXITCODE -ne 0) { throw "Lean M3 finalization tests failed." }

$F2Result = Join-Path $ContinuationMetaRoot "continuation_render_result.json"
$F2Marker = Join-Path $ContinuationMetaRoot "attempt_started.json"
$F2Manifest = Join-Path $ContinuationMetaRoot "continuation_render_manifest.json"
$Plan = Join-Path $MetaRoot "continuation_plan.json"
$PartialInventory = Join-Path $MetaRoot "partial_render_inventory.json"
$SourceManifest = Join-Path $MetaRoot "render_manifest.json"

python $RunnerPath `
    --authorization $AuthorizationPath `
    --f2-result $F2Result `
    --f2-marker $F2Marker `
    --f2-manifest $F2Manifest `
    --plan $Plan `
    --partial-inventory $PartialInventory `
    --source-manifest $SourceManifest `
    --canonical-root $CanonicalRoot `
    --temp-root $TempRoot `
    --out-root $OutRoot
$rc=$LASTEXITCODE

$ResultPath = Join-Path $OutRoot "m3_lean_finalize_result.json"
$InventoryPath = Join-Path $OutRoot "m3_canonical_render_inventory.json"
if (Test-Path -LiteralPath $ResultPath) {
    Write-Host "Result:" $ResultPath
    Write-Host "Result SHA256:" ((Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower())
}

if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M3 LEAN FINALIZE STOPPED."
    Write-Host "Do not rerender. The same macro is resumable for plumbing failures under unchanged frozen inputs."
    Write-Host "Return m3_lean_finalize_result.json for adjudication."
    exit $rc
}

$R=Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
if ($R.verdict -ne "D3_A3_M3_LEAN_RECOVERY_FINALIZE_PASS") { throw "Unexpected verdict: $($R.verdict)" }

Write-Host ""
Write-Host "=== D3-A3-M3 LEAN RECOVERY + FINALIZE PASS ==="
Write-Host "result_path            =" $ResultPath
Write-Host "result_sha256          =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower())
Write-Host "inventory_path         =" $InventoryPath
Write-Host "inventory_sha256       =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $InventoryPath).Hash.ToLower())
Write-Host "overlap_equivalent     =" $R.overlap_equivalent
Write-Host "canonical_final_pngs   =" $R.canonical_png_count_final
Write-Host "admitted_missing_pngs  =" $R.admission_requested
Write-Host "render_set_sha256      =" $R.render_set_sha256
Write-Host "rendering              = false"
Write-Host "scoring                 = false"
Write-Host "review                  = false"
Write-Host "holdout100              = SEALED"
Write-Host ""
Write-Host "M3 evidence is complete. Return the result JSON; next macro-stage is review-package materialization."