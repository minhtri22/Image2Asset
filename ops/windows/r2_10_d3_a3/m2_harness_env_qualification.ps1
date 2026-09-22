param(
    [string]$HistoricalPackageRoot = "D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2",
    [string]$RuntimeRoot = "D:\I2A\r1-xpu",
    [string]$OutRoot = "D:\I2A\r2_10_d3_a3_m2"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m2_harness_env_qualification.json"
$ExpectedToken = "R2.10-D3-A3-M2-E0-e4a75476"

Write-Host "=== R2.10-D3-A3-M2-E0 harness interpreter/import qualification ==="
Write-Host "IMPORT QUALIFICATION ONLY - no reconstruction, rendering, scoring, review, package installation, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }

& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_HARNESS_ENV_QUALIFICATION_ONLY") { throw "M2-E0 authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true) { throw "M2-E0 authorization boolean is false." }
if ($Auth.reconstruction_authorized -ne $false) { throw "Reconstruction must remain unauthorized." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state is not SEALED." }

if ((& git hash-object -- $Auth.runner).Trim() -ne $Auth.runner_git_blob_sha) { throw "Qualification runner blob drift." }
if ((& git hash-object -- $Auth.tests).Trim() -ne $Auth.tests_git_blob_sha) { throw "Qualification test blob drift." }

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_m2_harness_env_qualification.py -q
if ($LASTEXITCODE -ne 0) { throw "M2-E0 qualification contract tests failed." }

New-Item -ItemType Directory -Force -Path $OutRoot | Out-Null
$Out = Join-Path $OutRoot "harness_env_qualification.json"

$args = @(
    ".\research\current\r2_10_d3_a3\src\qualify_d3_a3_m2_harness_env.py",
    "--historical-package-root", $HistoricalPackageRoot,
    "--runtime-root", $RuntimeRoot,
    "--out", $Out
)
& python @args
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M2-E0 HARNESS ENV QUALIFICATION FAIL / STOP."
    Write-Host "Do not install packages, modify the preserved runtime, or rerun reconstruction."
    exit $rc
}

$Result = Get-Content -Raw -LiteralPath $Out | ConvertFrom-Json
if ($Result.verdict -ne "D3_A3_M2_HARNESS_ENV_QUALIFICATION_PASS") { throw "Unexpected M2-E0 verdict: $($Result.verdict)" }
if ($Result.reconstruction_performed -ne $false -or $Result.scientific_outcome_observed -ne $false) { throw "M2-E0 boundary violation." }
if ($Result.holdout100 -ne "SEALED") { throw "Holdout state invalid." }

$Sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $Out).Hash.ToLower()
Write-Host ""
Write-Host "=== D3-A3-M2 HARNESS ENV QUALIFICATION PASS ==="
Write-Host "result_path          =" $Out
Write-Host "result_sha256        =" $Sha
Write-Host "checks_passed        =" $Result.checks_passed
Write-Host "checks_failed        =" $Result.checks_failed
Write-Host "reconstruction       = false"
Write-Host "scientific_outcome   = false"
Write-Host "holdout100           = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not rerun reconstruction until a separate bounded harness-repair/resume authorization is committed."
