param(
    [string]$MetaRoot = "D:\I2A\r2_10_d3_a3_m3",
    [string]$RenderRoot = "D:\I2A\r2_10_d3_a3_m3_neutral_renders",
    [string]$TempRoot = "D:\I2A\r2_10_d3_a3_m3_continuation_temp"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m3_continuation_plan_authorization.json"
$RunnerPath = "research/current/r2_10_d3_a3/src/derive_d3_a3_m3_continuation_plan.py"
$TestPath = "research/current/r2_10_d3_a3/src/test_d3_a3_m3_continuation_plan.py"
$RendererPath = "research/archive/r2_4_b/blender/render_neutral_multiview.py"
$ExpectedToken = "R2.10-D3-A3-M3-F1-af348857"

Write-Host "=== R2.10-D3-A3-M3-F1 continuation-plan derivation ==="
Write-Host "READ-ONLY PLAN DERIVATION - no Blender rendering, no file mutation, no scoring, review, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_CONTINUATION_PLAN_DERIVATION_ONLY") { throw "M3-F1 authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true) { throw "M3-F1 authorization boolean is false." }
if ($Auth.rendering_authorized -ne $false -or $Auth.scoring_authorized -ne $false -or $Auth.review_authorized -ne $false) { throw "Downstream boundary is not closed." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state is not SEALED." }

foreach ($binding in $Auth.bindings.PSObject.Properties) {
    $path = [string]$binding.Name
    $expected = [string]$binding.Value
    if (-not (Test-Path -LiteralPath $path)) { throw "Bound file missing: $path" }
    $actual = (& git hash-object -- $path).Trim()
    if ($LASTEXITCODE -ne 0) { throw "git hash-object failed: $path" }
    if ($actual -ne $expected) { throw "Bound blob drift: $path expected=$expected actual=$actual" }
}

$SelfBlob = (& git hash-object -- $MyInvocation.MyCommand.Path).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot hash launcher." }
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) { throw "Launcher blob drift: expected $($Auth.launcher_git_blob_sha) actual=$SelfBlob" }

$F0Audit = Join-Path $MetaRoot "timeout_forensic_audit.json"
$PartialInventory = Join-Path $MetaRoot "partial_render_inventory.json"
$RenderManifest = Join-Path $MetaRoot "render_manifest.json"
$Out = Join-Path $MetaRoot "continuation_plan.json"

python -m pytest $TestPath -q
if ($LASTEXITCODE -ne 0) { throw "M3-F1 continuation-plan contract tests failed." }

python $RunnerPath `
    --authorization $AuthorizationPath `
    --f0-audit $F0Audit `
    --partial-inventory $PartialInventory `
    --render-manifest $RenderManifest `
    --render-root $RenderRoot `
    --renderer $RendererPath `
    --temp-root $TempRoot `
    --out $Out
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M3-F1 CONTINUATION PLAN DERIVATION FAIL / STOP."
    Write-Host "Do not render or mutate outputs. Return the terminal output for adjudication."
    exit $rc
}

$Plan = Get-Content -Raw -LiteralPath $Out | ConvertFrom-Json
$PlanSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $Out).Hash.ToLower()

Write-Host ""
Write-Host "=== D3-A3-M3-F1 CONTINUATION PLAN DERIVATION PASS ==="
Write-Host "plan_path                 =" $Out
Write-Host "plan_sha256               =" $PlanSha
Write-Host "canonical_plan_sha256     =" $Plan.canonical_plan_sha256
Write-Host "boundary_case_id          =" $Plan.boundary_case_id
Write-Host "boundary_existing_views   =" $Plan.boundary_existing_views.Count
Write-Host "boundary_missing_views    =" $Plan.boundary_missing_views.Count
Write-Host "untouched_cases           =" $Plan.untouched_case_ids.Count
Write-Host "temporary_render_pngs     =" $Plan.temporary_render_png_count
Write-Host "new_canonical_pngs        =" $Plan.new_canonical_png_count
Write-Host "expected_final_pngs       =" $Plan.expected_final_canonical_png_count
Write-Host "rendering                 = false"
Write-Host "holdout100                = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not render. A separate bounded continuation execution authorization is required."
