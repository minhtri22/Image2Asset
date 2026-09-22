param(
    [string]$MetaRoot = "D:\I2A\r2_10_d3_a3_m3",
    [string]$RenderRoot = "D:\I2A\r2_10_d3_a3_m3_neutral_renders"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m3_timeout_forensic_authorization.json"
$RunnerPath = "research/current/r2_10_d3_a3/src/audit_d3_a3_m3_timeout_forensics.py"
$TestPath = "research/current/r2_10_d3_a3/src/test_d3_a3_m3_timeout_forensics.py"
$ExpectedToken = "R2.10-D3-A3-M3-F0-84e8fdfd"

Write-Host "=== R2.10-D3-A3-M3-F0 partial-output forensic audit ==="
Write-Host "FORENSIC READ-ONLY INVENTORY ONLY - no Blender render, no delete/overwrite/rename, no scoring, review, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_PARTIAL_OUTPUT_FORENSIC_ONLY") { throw "M3-F0 forensic authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true) { throw "M3-F0 authorization boolean is false." }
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

$ResultPath = Join-Path $MetaRoot "render_result.json"
$MarkerPath = Join-Path $MetaRoot "attempt_started.json"
$ManifestPath = Join-Path $MetaRoot "render_manifest.json"
$AuditPath = Join-Path $MetaRoot "timeout_forensic_audit.json"
$InventoryPath = Join-Path $MetaRoot "partial_render_inventory.json"

if (-not (Test-Path -LiteralPath $ResultPath)) { throw "Failure result missing: $ResultPath" }
$ResultSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower()
if ($ResultSha -ne "84e8fdfdce66ecde34e4a4377598453db6e6b4b2084647c79f001508166cb7d1") { throw "Failure result SHA mismatch: $ResultSha" }
if (-not (Test-Path -LiteralPath $MarkerPath)) { throw "Attempt marker missing." }
if (-not (Test-Path -LiteralPath $ManifestPath)) { throw "Render manifest missing." }

python -m pytest $TestPath -q
if ($LASTEXITCODE -ne 0) { throw "M3-F0 forensic contract tests failed." }

python $RunnerPath `
    --authorization $AuthorizationPath `
    --result $ResultPath `
    --marker $MarkerPath `
    --manifest $ManifestPath `
    --render-root $RenderRoot `
    --out $AuditPath `
    --inventory-out $InventoryPath
$rc = $LASTEXITCODE

if (Test-Path -LiteralPath $AuditPath) {
    Write-Host "Audit:" $AuditPath
    Write-Host "Audit SHA256:" ((Get-FileHash -Algorithm SHA256 -LiteralPath $AuditPath).Hash.ToLower())
}
if (Test-Path -LiteralPath $InventoryPath) {
    Write-Host "Inventory:" $InventoryPath
    Write-Host "Inventory SHA256:" ((Get-FileHash -Algorithm SHA256 -LiteralPath $InventoryPath).Hash.ToLower())
}

if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M3-F0 FORENSIC AUDIT FAIL / STOP."
    Write-Host "Do not render, delete, repair, or rerun. Return the forensic JSON artifacts for adjudication."
    exit $rc
}

$Audit = Get-Content -Raw -LiteralPath $AuditPath | ConvertFrom-Json
if ($Audit.verdict -ne "D3_A3_M3_TIMEOUT_FORENSIC_AUDIT_PASS") { throw "Unexpected forensic verdict: $($Audit.verdict)" }

Write-Host ""
Write-Host "=== D3-A3-M3-F0 TIMEOUT FORENSIC AUDIT PASS ==="
Write-Host "audit_path             =" $AuditPath
Write-Host "audit_sha256           =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $AuditPath).Hash.ToLower())
Write-Host "inventory_path         =" $InventoryPath
Write-Host "inventory_sha256       =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $InventoryPath).Hash.ToLower())
Write-Host "materialization_state  =" $Audit.materialization_state
Write-Host "complete_cases         =" $Audit.complete_case_count
Write-Host "partial_cases          =" $Audit.partial_case_count
Write-Host "untouched_cases        =" $Audit.untouched_case_count
Write-Host "valid_png_count        =" $Audit.valid_png_count
Write-Host "expected_png_count     =" $Audit.expected_png_count
Write-Host "rendering_by_forensic  = false"
Write-Host "holdout100             = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not rerun Blender. The next action depends on COMPLETE_ON_DISK vs PREFIX_PARTIAL vs INCONSISTENT."
