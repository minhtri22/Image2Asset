param(
    [string]$M1Root = "D:\I2A\r2_10_d3_a3_m1",
    [string]$HistoricalPackageRoot = "D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2",
    [string]$RuntimeRoot = "D:\I2A\r1-xpu",
    [string]$ModelsRoot = "D:\I2A\r1\models",
    [string]$PlannedOutputRoot = "D:\I2A\r2_10_d3_a3_m2_reconstruction",
    [string]$PreflightRoot = "D:\I2A\r2_10_d3_a3_m2"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m2_preflight_authorization.json"
$ContractPath = "governance/contracts/r2_10_d3_a3_m2_reconstruction.json"
$InventoryPath = "evidence/r2_10/d3/a3/m1_output_hash_inventory.json"
$ExpectedToken = "R2.10-D3-A3-M2-P0-dd196143"

Write-Host "=== R2.10-D3-A3-M2 zero-reconstruction workstation preflight ==="
Write-Host "PREFLIGHT ONLY - no TripoSR reconstruction, rendering, scoring, review, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }

& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_ZERO_RECONSTRUCTION_PREFLIGHT_ONLY") { throw "M2 preflight authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true) { throw "Preflight authorization boolean is false." }
if ($Auth.reconstruction_authorized -ne $false) { throw "Reconstruction must remain unauthorized during preflight." }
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

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_m2_reconstruction_preflight.py -q
if ($LASTEXITCODE -ne 0) { throw "M2 preflight contract tests failed." }

New-Item -ItemType Directory -Force -Path $PreflightRoot | Out-Null
$Out = Join-Path $PreflightRoot "preflight_result.json"

$pyArgs = @(
    ".\research\current\r2_10_d3_a3\src\preflight_d3_a3_m2_reconstruction.py",
    "--contract", $ContractPath,
    "--authorization", $AuthorizationPath,
    "--inventory", $InventoryPath,
    "--m1-root", $M1Root,
    "--historical-package-root", $HistoricalPackageRoot,
    "--runtime-root", $RuntimeRoot,
    "--models-root", $ModelsRoot,
    "--planned-output-root", $PlannedOutputRoot,
    "--out", $Out
)
& python @pyArgs
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M2 ZERO-RECONSTRUCTION PREFLIGHT FAIL / STOP."
    Write-Host "Do not reconstruct or modify the frozen contract/runtime."
    exit $rc
}

$Result = Get-Content -Raw -LiteralPath $Out | ConvertFrom-Json
if ($Result.verdict -ne "D3_A3_M2_ZERO_RECONSTRUCTION_PREFLIGHT_PASS") { throw "Unexpected M2 preflight verdict: $($Result.verdict)" }
if ($Result.reconstruction_performed -ne $false) { throw "Preflight unexpectedly reports reconstruction." }
if ($Result.holdout100 -ne "SEALED") { throw "Holdout state invalid." }

$Sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $Out).Hash.ToLower()

Write-Host ""
Write-Host "=== D3-A3-M2 ZERO-RECONSTRUCTION PREFLIGHT PASS ==="
Write-Host "preflight_path   =" $Out
Write-Host "preflight_sha256 =" $Sha
Write-Host "checks_passed    =" $Result.checks_passed
Write-Host "checks_failed    =" $Result.checks_failed
Write-Host "reconstruction   = false"
Write-Host "holdout100       = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not run reconstruction until a separate execution authorization is committed."
