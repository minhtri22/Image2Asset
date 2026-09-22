param(
    [string]$M1Root = "D:\I2A\r2_10_d3_a3_m1",
    [string]$PreflightPath = "D:\I2A\r2_10_d3_a3_m2\preflight_result.json",
    [string]$HistoricalPackageRoot = "D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2",
    [string]$RuntimeRoot = "D:\I2A\r1-xpu",
    [string]$ModelsRoot = "D:\I2A\r1\models",
    [string]$OutputRoot = "D:\I2A\r2_10_d3_a3_m2_reconstruction"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m2_execution_authorization.json"
$ContractPath = "governance/contracts/r2_10_d3_a3_m2_reconstruction.json"
$InventoryPath = "evidence/r2_10/d3/a3/m1_output_hash_inventory.json"
$ExpectedToken = "R2.10-D3-A3-M2-E-5c89c79e"
$ExpectedPreflightSha = "5c89c79e71e86423019eabfcfc135fba69e79bd791e949e8e780ab893337ab77"

Write-Host "=== R2.10-D3-A3-M2 exact historical TripoSR reconstruction ==="
Write-Host "RECONSTRUCTION ONLY - no Blender, rendering, scoring, review, thresholds, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }

& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_RECONSTRUCTION_ONLY") { throw "M2 reconstruction authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true -or $Auth.reconstruction_authorized -ne $true) { throw "Reconstruction is not authorized." }
if ($Auth.rendering_authorized -ne $false -or $Auth.scoring_authorized -ne $false -or $Auth.review_authorized -ne $false -or $Auth.d3_b_authorized -ne $false) { throw "Downstream boundary is not closed." }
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

if (-not (Test-Path -LiteralPath $PreflightPath)) { throw "Local preflight artifact missing: $PreflightPath" }
$PreflightSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $PreflightPath).Hash.ToLower()
if ($PreflightSha -ne $ExpectedPreflightSha) { throw "Local preflight SHA mismatch: $PreflightSha" }
$Preflight = Get-Content -Raw -LiteralPath $PreflightPath | ConvertFrom-Json
if ($Preflight.verdict -ne "D3_A3_M2_ZERO_RECONSTRUCTION_PREFLIGHT_PASS" -or [int]$Preflight.checks_failed -ne 0 -or $Preflight.reconstruction_performed -ne $false) { throw "Local M2 preflight artifact is not admissible PASS evidence." }

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_m2_reconstruction_execution.py -q
if ($LASTEXITCODE -ne 0) { throw "M2 execution contract tests failed." }

New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null
$MarkerPath = Join-Path $OutputRoot "attempt_started.json"
$ResultPath = Join-Path $OutputRoot "m2_reconstruction_result.json"

if (Test-Path -LiteralPath $ResultPath) {
    $Existing = Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
    if ($Existing.verdict -eq "D3_A3_M2_RECONSTRUCTION_COMPLETE_100_OF_100") {
        throw "Completed M2 reconstruction result already exists. Do not rerun a completed execution."
    }
}

if (-not (Test-Path -LiteralPath $MarkerPath)) {
    $marker = [ordered]@{
        stage = "R2.10-D3-A3-M2-EXECUTION"
        authorization_token = $Auth.authorization_token
        preflight_sha256 = $ExpectedPreflightSha
        m2_contract_git_blob = "1a3c49749e6339629df3d892bbae1009f73ad19e"
        input_case_count = 100
        repo_head_at_first_start = (& git rev-parse HEAD).Trim()
        started_at_utc = (Get-Date).ToUniversalTime().ToString("o")
        logical_attempt = 1
        resume_hash_valid_successes_only = $true
        retry_after_explicit_failure_requires_separate_adjudication = $true
    }
    [System.IO.File]::WriteAllText($MarkerPath,(($marker | ConvertTo-Json -Depth 8)+[Environment]::NewLine),[System.Text.UTF8Encoding]::new($false))
    Write-Host "M2 attempt marker written before first model invocation:"
    Write-Host $MarkerPath
} else {
    $marker = Get-Content -Raw -LiteralPath $MarkerPath | ConvertFrom-Json
    if ($marker.authorization_token -ne $Auth.authorization_token) { throw "Existing M2 marker token mismatch." }
    if ($marker.preflight_sha256 -ne $ExpectedPreflightSha) { throw "Existing M2 marker preflight mismatch." }
    Write-Host "Existing marker accepted for hash-valid success resume under the same logical attempt."
}

$pyArgs = @(
    ".\research\current\r2_10_d3_a3\src\run_d3_a3_m2_reconstruction.py",
    "--contract", $ContractPath,
    "--authorization", $AuthorizationPath,
    "--preflight", $PreflightPath,
    "--inventory", $InventoryPath,
    "--m1-root", $M1Root,
    "--historical-package-root", $HistoricalPackageRoot,
    "--runtime-root", $RuntimeRoot,
    "--models-root", $ModelsRoot,
    "--output-root", $OutputRoot,
    "--out", $ResultPath
)
$WorkerPython = Join-Path $RuntimeRoot "venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $WorkerPython)) { throw "Preserved worker Python missing: $WorkerPython" }
Write-Host "Orchestration interpreter =" $WorkerPython
& $WorkerPython @pyArgs
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M2 RECONSTRUCTION STOPPED / FAIL."
    Write-Host "Do not change model/runtime/parameters or retry an explicit FAILED case."
    Write-Host "Preserve the output root and return the terminal output plus m2_reconstruction_result.json."
    exit $rc
}

$Result = Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
if ($Result.verdict -ne "D3_A3_M2_RECONSTRUCTION_COMPLETE_100_OF_100") { throw "Unexpected M2 reconstruction verdict: $($Result.verdict)" }
if ([int]$Result.success_count -ne 100 -or [int]$Result.failed_count -ne 0) { throw "M2 reconstruction exact100 completion failed." }
foreach ($field in @("blender_processing_performed","rendering_performed","dino_scoring_performed","xfeat_scoring_performed","review_labels_accessed","gt_utility_metrics_accessed","threshold_selection_performed","holdout_accessed")) {
    if ($Result.governance.$field -ne $false) { throw "M2 downstream boundary violation: $field" }
}

$ResultSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower()
$MarkerSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $MarkerPath).Hash.ToLower()

Write-Host ""
Write-Host "=== D3-A3-M2 RECONSTRUCTION COMPLETE 100/100 ==="
Write-Host "result_path          =" $ResultPath
Write-Host "result_sha256        =" $ResultSha
Write-Host "attempt_marker_sha256=" $MarkerSha
Write-Host "success_count        = 100"
Write-Host "failed_count         = 0"
Write-Host "holdout100           = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not run Blender/rendering/scoring/review. Reconstruction evidence must be independently audited first."
