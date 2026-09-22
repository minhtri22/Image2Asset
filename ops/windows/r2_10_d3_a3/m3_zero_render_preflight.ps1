param(
    [string]$M2Root = "D:\I2A\r2_10_d3_a3_m2_reconstruction",
    [string]$M2Audit = "D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_integrity_audit.json",
    [string]$M2Inventory = "D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_artifact_inventory.json",
    [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
    [string]$PlannedOutputRoot = "D:\I2A\r2_10_d3_a3_m3_neutral_renders",
    [string]$PreflightRoot = "D:\I2A\r2_10_d3_a3_m3"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m3_preflight_authorization.json"
$ContractPath = "governance/contracts/r2_10_d3_a3_m3_neutral_rendering.json"
$M2ContractPath = "governance/contracts/r2_10_d3_a3_m2_reconstruction.json"
$RendererPath = "research/archive/r2_4_b/blender/render_neutral_multiview.py"
$ExpectedToken = "R2.10-D3-A3-M3-P0-9f4c0b28"

Write-Host "=== R2.10-D3-A3-M3 zero-render workstation preflight ==="
Write-Host "PREFLIGHT ONLY - no Blender rendering, geometry inspection, scoring, review, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_ZERO_RENDER_PREFLIGHT_ONLY") { throw "M3 preflight authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true) { throw "M3 preflight authorization boolean is false." }
if ($Auth.rendering_authorized -ne $false -or $Auth.scoring_authorized -ne $false -or $Auth.review_authorized -ne $false) { throw "M3 downstream boundary is not closed." }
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

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_m3_neutral_render_preflight.py -q
if ($LASTEXITCODE -ne 0) { throw "M3 preflight contract tests failed." }

New-Item -ItemType Directory -Force -Path $PreflightRoot | Out-Null
$Out = Join-Path $PreflightRoot "preflight_result.json"

$pyArgs = @(
    ".\research\current\r2_10_d3_a3\src\preflight_d3_a3_m3_neutral_render.py",
    "--contract", $ContractPath,
    "--authorization", $AuthorizationPath,
    "--m2-contract", $M2ContractPath,
    "--m2-audit", $M2Audit,
    "--m2-inventory", $M2Inventory,
    "--m2-root", $M2Root,
    "--renderer", $RendererPath,
    "--blender", $Blender,
    "--planned-output-root", $PlannedOutputRoot,
    "--out", $Out
)
& python @pyArgs
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M3 ZERO-RENDER PREFLIGHT FAIL / STOP."
    Write-Host "Do not render or modify the frozen M2 artifacts/renderer."
    exit $rc
}

$Result = Get-Content -Raw -LiteralPath $Out | ConvertFrom-Json
if ($Result.verdict -ne "D3_A3_M3_ZERO_RENDER_PREFLIGHT_PASS") { throw "Unexpected M3 preflight verdict: $($Result.verdict)" }
if ($Result.rendering_performed -ne $false) { throw "Preflight unexpectedly reports rendering." }
if ($Result.holdout100 -ne "SEALED") { throw "Holdout state invalid." }

$Sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $Out).Hash.ToLower()
Write-Host ""
Write-Host "=== D3-A3-M3 ZERO-RENDER PREFLIGHT PASS ==="
Write-Host "preflight_path   =" $Out
Write-Host "preflight_sha256 =" $Sha
Write-Host "checks_passed    =" $Result.checks_passed
Write-Host "checks_failed    =" $Result.checks_failed
Write-Host "case_count       = 100"
Write-Host "views_per_case   = 26"
Write-Host "expected_pngs    = 2600"
Write-Host "rendering        = false"
Write-Host "holdout100       = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not render until a separate M3 rendering authorization is committed."
