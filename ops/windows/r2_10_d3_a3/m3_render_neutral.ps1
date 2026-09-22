param(
    [string]$M2Root = "D:\I2A\r2_10_d3_a3_m2_reconstruction",
    [string]$M2Audit = "D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_integrity_audit.json",
    [string]$M2Inventory = "D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_artifact_inventory.json",
    [string]$Preflight = "D:\I2A\r2_10_d3_a3_m3\preflight_result.json",
    [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
    [string]$OutputRoot = "D:\I2A\r2_10_d3_a3_m3_neutral_renders",
    [string]$MetaRoot = "D:\I2A\r2_10_d3_a3_m3"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m3_execution_authorization.json"
$ContractPath = "governance/contracts/r2_10_d3_a3_m3_neutral_rendering.json"
$RendererPath = "research/archive/r2_4_b/blender/render_neutral_multiview.py"
$RunnerPath = "research/current/r2_10_d3_a3/src/run_d3_a3_m3_neutral_render.py"
$TestPath = "research/current/r2_10_d3_a3/src/test_d3_a3_m3_neutral_render_execution.py"
$ExpectedToken = "R2.10-D3-A3-M3-E-c663aeb0"
$ExpectedPreflightSha = "c663aeb061e7f0d28eee96023afd710e637865bcb6bb3140fc2f261072929c3f"

Write-Host "=== R2.10-D3-A3-M3 exact neutral render materialization ==="
Write-Host "RENDERING ONLY - no reconstruction, scoring, review, D3-B, threshold selection, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_RENDERING_ONLY") { throw "M3 rendering authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true -or $Auth.rendering_authorized -ne $true) { throw "M3 rendering is not authorized." }
if ($Auth.scoring_authorized -ne $false -or $Auth.review_authorized -ne $false -or $Auth.d3_b_authorized -ne $false) { throw "Downstream boundary is not closed." }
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

if (-not (Test-Path -LiteralPath $Preflight)) { throw "Local M3 preflight missing: $Preflight" }
$PreflightSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $Preflight).Hash.ToLower()
if ($PreflightSha -ne $ExpectedPreflightSha) { throw "Local M3 preflight SHA mismatch: $PreflightSha" }
$Pf = Get-Content -Raw -LiteralPath $Preflight | ConvertFrom-Json
if ($Pf.verdict -ne "D3_A3_M3_ZERO_RENDER_PREFLIGHT_PASS" -or [int]$Pf.checks_failed -ne 0 -or $Pf.rendering_performed -ne $false) { throw "Local M3 preflight is not admissible PASS evidence." }

python -m pytest $TestPath -q
if ($LASTEXITCODE -ne 0) { throw "M3 rendering execution tests failed." }

python $RunnerPath `
    --authorization $AuthorizationPath `
    --contract $ContractPath `
    --preflight $Preflight `
    --m2-audit $M2Audit `
    --m2-inventory $M2Inventory `
    --m2-root $M2Root `
    --renderer $RendererPath `
    --blender $Blender `
    --output-root $OutputRoot `
    --meta-root $MetaRoot
$rc = $LASTEXITCODE

$ResultPath = Join-Path $MetaRoot "render_result.json"
if (Test-Path -LiteralPath $ResultPath) {
    Write-Host "Result:" $ResultPath
    Write-Host "Result SHA256:" ((Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower())
}

if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M3 RENDER MATERIALIZATION STOPPED / FAIL."
    Write-Host "Do NOT rerun this one-shot authorization. Preserve the render root and metadata root and return the result for adjudication."
    exit $rc
}

$Result = Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
if ($Result.verdict -ne "D3_A3_M3_NEUTRAL_RENDER_MATERIALIZATION_PASS") { throw "Unexpected M3 verdict: $($Result.verdict)" }
if ([int]$Result.case_count -ne 100 -or [int]$Result.views_per_case -ne 26 -or [int]$Result.png_count -ne 2600) { throw "M3 exact output counts mismatch." }
if ($Result.holdout100 -ne "SEALED") { throw "Holdout state invalid." }

$MarkerPath = Join-Path $MetaRoot "attempt_started.json"
$MarkerSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $MarkerPath).Hash.ToLower()
$ResultSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower()

Write-Host ""
Write-Host "=== D3-A3-M3 NEUTRAL RENDER MATERIALIZATION PASS ==="
Write-Host "result_path          =" $ResultPath
Write-Host "result_sha256        =" $ResultSha
Write-Host "attempt_marker_sha256=" $MarkerSha
Write-Host "render_set_sha256    =" $Result.render_set_sha256
Write-Host "case_count           = 100"
Write-Host "views_per_case       = 26"
Write-Host "png_count            = 2600"
Write-Host "holdout100           = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not score or review. M3 render evidence must pass an independent integrity audit first."
