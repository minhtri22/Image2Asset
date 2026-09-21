param(
    [string]$DatasetRoot = "D:\I2A\r2-ycb",
    [string]$RunRoot = "D:\I2A\r2_10_d3_a3_m0"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m0_integrity_authorization.json"
$ExpectedToken = "R2.10-D3-A3-M0I-b4e2d691"

Write-Host "=== R2.10-D3-A3-M0 independent source integrity audit ==="
Write-Host "BYTE HASH AUDIT ONLY - no image decode, network, reconstruction, scoring, review, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }

& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_M0_SOURCE_INTEGRITY_AUDIT_ONLY") { throw "Integrity authorization is not active." }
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

$SelfBlob = (& git hash-object -- $MyInvocation.MyCommand.Path).Trim()
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) { throw "Launcher blob drift: expected $($Auth.launcher_git_blob_sha) actual=$SelfBlob" }

$Manifest = "evidence/r2_10/d3/a3/m0_source_hash_manifest.json"
$Result = Join-Path $RunRoot "source_acquisition_result.json"
$Marker = Join-Path $RunRoot "attempt_started.json"
$AuditOut = Join-Path $RunRoot "source_integrity_audit.json"

if (-not (Test-Path -LiteralPath $Result)) { throw "Local acquisition result missing: $Result" }
if (-not (Test-Path -LiteralPath $Marker)) { throw "Local attempt marker missing: $Marker" }

python -m py_compile .\research\current\r2_10_d3_a3\src\audit_d3_a3_m0_source_integrity.py
if ($LASTEXITCODE -ne 0) { throw "Integrity auditor compile failed." }

python .\research\current\r2_10_d3_a3\src\audit_d3_a3_m0_source_integrity.py `
    --manifest "$Manifest" `
    --result "$Result" `
    --marker "$Marker" `
    --dataset-root "$DatasetRoot" `
    --out "$AuditOut"

$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M0 SOURCE INTEGRITY AUDIT FAIL / STOP."
    Write-Host "Do not repair, reacquire, substitute, reconstruct, render, score, or review."
    exit $rc
}

$AuditSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $AuditOut).Hash.ToLower()
Write-Host ""
Write-Host "=== D3-A3-M0 SOURCE INTEGRITY AUDIT PASS ==="
Write-Host "audit_path             =" $AuditOut
Write-Host "audit_sha256           =" $AuditSha
Write-Host "manifest_sha256        = b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a"
Write-Host "source_files_rehashed  = 200"
Write-Host "holdout100             = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not run RGBA materialization, reconstruction, rendering, scoring, or review."
