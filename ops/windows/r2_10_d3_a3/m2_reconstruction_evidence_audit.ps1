param(
    [string]$OutputRoot = "D:\I2A\r2_10_d3_a3_m2_reconstruction"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m2_integrity_authorization.json"
$ContractPath = "governance/contracts/r2_10_d3_a3_m2_reconstruction.json"
$ExpectedToken = "R2.10-D3-A3-M2I-e6c1905c"
$ExpectedResultSha = "e6c1905cf48e7b4707bfaa6cfa01286409b8b4de89525d7acb3d9d306e92e2ef"

Write-Host "=== R2.10-D3-A3-M2 independent reconstruction evidence audit ==="
Write-Host "BYTE/EVIDENCE AUDIT ONLY - no model inference, geometry inspection, rendering, scoring, review, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_RECONSTRUCTION_EVIDENCE_AUDIT_ONLY") { throw "M2 integrity authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true) { throw "M2 integrity authorization boolean is false." }
if ($Auth.reconstruction_authorized -ne $false -or $Auth.rendering_authorized -ne $false -or $Auth.scoring_authorized -ne $false -or $Auth.review_authorized -ne $false) { throw "Downstream boundary is not closed." }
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

$ResultPath = Join-Path $OutputRoot "m2_reconstruction_result.json"
if (-not (Test-Path -LiteralPath $ResultPath)) { throw "M2 reconstruction result missing: $ResultPath" }
$ResultSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower()
if ($ResultSha -ne $ExpectedResultSha) { throw "M2 reconstruction result SHA mismatch: $ResultSha" }

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_m2_reconstruction_evidence_audit.py -q
if ($LASTEXITCODE -ne 0) { throw "M2 integrity audit contract tests failed." }

$AuditPath = Join-Path $OutputRoot "m2_reconstruction_integrity_audit.json"
$InventoryPath = Join-Path $OutputRoot "m2_reconstruction_artifact_inventory.json"
$pyArgs = @(
    ".\research\current\r2_10_d3_a3\src\audit_d3_a3_m2_reconstruction_evidence.py",
    "--contract", $ContractPath,
    "--output-root", $OutputRoot,
    "--out", $AuditPath,
    "--inventory-out", $InventoryPath
)
& python @pyArgs
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M2 RECONSTRUCTION EVIDENCE AUDIT FAIL / STOP."
    Write-Host "Do not reconstruct, repair artifacts, render, score, or review."
    exit $rc
}

$Audit = Get-Content -Raw -LiteralPath $AuditPath | ConvertFrom-Json
if ($Audit.verdict -ne "D3_A3_M2_RECONSTRUCTION_EVIDENCE_AUDIT_PASS") { throw "Unexpected audit verdict: $($Audit.verdict)" }
if ([int]$Audit.verified_cases -ne 100) { throw "Audit verified_cases is not 100." }
if ($Audit.holdout100 -ne "SEALED") { throw "Holdout state invalid." }

$AuditSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $AuditPath).Hash.ToLower()
$InventorySha = (Get-FileHash -Algorithm SHA256 -LiteralPath $InventoryPath).Hash.ToLower()

Write-Host ""
Write-Host "=== D3-A3-M2 RECONSTRUCTION EVIDENCE AUDIT PASS ==="
Write-Host "audit_path           =" $AuditPath
Write-Host "audit_sha256         =" $AuditSha
Write-Host "inventory_path       =" $InventoryPath
Write-Host "inventory_sha256     =" $InventorySha
Write-Host "verified_cases       = 100"
Write-Host "aggregate_result_sha =" $ExpectedResultSha
Write-Host "holdout100           = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not render, score, or review. M2 must be formally closed before the next stage opens."
