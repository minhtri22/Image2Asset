param(
    [string]$DatasetRoot = "D:\I2A\r2-ycb",
    [string]$RunRoot = "D:\I2A\r2_10_d3_a3_m1"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m1_integrity_authorization.json"
$ExpectedToken = "R2.10-D3-A3-M1I-03a451c6"

Write-Host "=== R2.10-D3-A3-M1 independent output integrity audit ==="
Write-Host "MACHINE BYTE/PIXEL AUDIT ONLY - no visual review, reconstruction, rendering, scoring, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }

& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_M1_OUTPUT_INTEGRITY_AUDIT_ONLY") { throw "M1 integrity authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true) { throw "Authorization boolean is false." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state is not SEALED." }

foreach ($binding in $Auth.bindings.PSObject.Properties) {
    $path = [string]$binding.Name
    $expected = [string]$binding.Value
    if (-not (Test-Path -LiteralPath $path)) { throw "Bound file missing: $path" }
    $actual = (& git hash-object -- $path).Trim()
    if ($LASTEXITCODE -ne 0) { throw "git hash-object failed: $path" }
    if ($actual -ne $expected) { throw "Bound blob drift: $path expected=$expected actual=$actual" }
}

$AuditScript = ".\research\current\r2_10_d3_a3\src\audit_d3_a3_m1_output_integrity.py"
python -m py_compile $AuditScript
if ($LASTEXITCODE -ne 0) { throw "M1 integrity auditor compile failed." }

$ResultPath = Join-Path $RunRoot "materialization_result.json"
$ManifestPath = Join-Path $RunRoot "manifest.json"
$MarkerPath = Join-Path $RunRoot "attempt_started.json"
$AuditOut = Join-Path $RunRoot "m1_integrity_audit.json"
$InventoryOut = Join-Path $RunRoot "m1_output_hash_inventory.json"

foreach ($p in @($ResultPath,$ManifestPath,$MarkerPath)) {
    if (-not (Test-Path -LiteralPath $p)) { throw "Required local M1 artifact missing: $p" }
}

python $AuditScript `
    --source-manifest .\evidence\r2_10\d3\a3\m0_source_hash_manifest.json `
    --dataset-root "$DatasetRoot" `
    --run-root "$RunRoot" `
    --out "$AuditOut" `
    --inventory-out "$InventoryOut"

$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M1 OUTPUT INTEGRITY AUDIT FAIL / STOP."
    Write-Host "Do not repair outputs, rerun materialization, reconstruct, render, score, or review."
    exit $rc
}

$Audit = Get-Content -Raw -LiteralPath $AuditOut | ConvertFrom-Json
if ($Audit.verdict -ne "D3_A3_M1_OUTPUT_INTEGRITY_AUDIT_PASS") { throw "Unexpected M1 integrity verdict: $($Audit.verdict)" }
if ([int]$Audit.verified_cases -ne 100) { throw "M1 integrity verified_cases is not 100." }
if ($Audit.holdout100 -ne "SEALED") { throw "M1 integrity holdout state invalid." }

$AuditSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $AuditOut).Hash.ToLower()
$InventorySha = (Get-FileHash -Algorithm SHA256 -LiteralPath $InventoryOut).Hash.ToLower()

Write-Host ""
Write-Host "=== D3-A3-M1 OUTPUT INTEGRITY AUDIT PASS ==="
Write-Host "audit_path             =" $AuditOut
Write-Host "audit_sha256           =" $AuditSha
Write-Host "inventory_path         =" $InventoryOut
Write-Host "inventory_sha256       =" $InventorySha
Write-Host "verified_cases         = 100"
Write-Host "manifest_sha256        = 78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a"
Write-Host "holdout100             = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not run reconstruction, rendering, scoring, or review."
