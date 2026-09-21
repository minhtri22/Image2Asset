param(
    [string]$DatasetRoot = "D:\I2A\r2-ycb",
    [string]$RunRoot = "D:\I2A\r2_10_d3_a3_m0"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) {
    throw "Cannot resolve repository root."
}
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m0_source_acquisition_authorization.json"
$ExpectedToken = "R2.10-D3-A3-M0-6e830b21"

Write-Host "=== R2.10-D3-A3-M0 selective source acquisition preflight ==="
Write-Host "SOURCE ACQUISITION ONLY - no reconstruction, rendering, scoring, review, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }

& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

if (-not (Test-Path -LiteralPath $AuthorizationPath)) { throw "Authorization contract missing: $AuthorizationPath" }
$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_SELECTIVE_SOURCE_ACQUISITION_ONLY") { throw "Authorization status is not active." }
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
if ($LASTEXITCODE -ne 0) { throw "Cannot hash launcher." }
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) {
    throw "Launcher blob drift: expected $($Auth.launcher_git_blob_sha) actual=$SelfBlob"
}

Write-Host "Authorization token =" $Auth.authorization_token
Write-Host "Ordered case digest =" $Auth.cohort.ordered_case_id_sha256
Write-Host "Selected identities =" ($Auth.cohort.identities -join ", ")

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_source_acquisition.py -q
if ($LASTEXITCODE -ne 0) { throw "Frozen source-acquisition contract tests failed." }

New-Item -ItemType Directory -Force -Path $RunRoot | Out-Null
$EvidenceDir = Join-Path $RunRoot "object_evidence"
$OutPath = Join-Path $RunRoot "source_acquisition_result.json"
$MarkerPath = Join-Path $RunRoot "attempt_started.json"

if (-not (Test-Path -LiteralPath $MarkerPath)) {
    $marker = [ordered]@{
        stage = "R2.10-D3-A3-M0"
        authorization_token = $Auth.authorization_token
        repo_head_at_first_start = (& git rev-parse HEAD).Trim()
        ordered_case_id_sha256 = $Auth.cohort.ordered_case_id_sha256
        identities = @($Auth.cohort.identities)
        started_at_utc = (Get-Date).ToUniversalTime().ToString("o")
        logical_attempt = 1
        resume_allowed = $true
    }
    [System.IO.File]::WriteAllText($MarkerPath,(($marker | ConvertTo-Json -Depth 8)+[Environment]::NewLine),[System.Text.UTF8Encoding]::new($false))
    Write-Host "One-shot marker written before source network access:"
    Write-Host $MarkerPath
} else {
    $marker = Get-Content -Raw -LiteralPath $MarkerPath | ConvertFrom-Json
    if ($marker.authorization_token -ne $Auth.authorization_token) { throw "Existing marker token mismatch." }
    if ($marker.ordered_case_id_sha256 -ne $Auth.cohort.ordered_case_id_sha256) { throw "Existing marker cohort digest mismatch." }
    Write-Host "Existing marker accepted for deterministic resume of the same logical attempt."
}

& python .\research\current\r2_10_d3_a3\src\acquire_d3_a3_fresh_sources.py --dataset-root "$DatasetRoot" --out "$OutPath" --evidence-dir "$EvidenceDir"
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "SOURCE ACQUISITION STOPPED / FAILED."
    Write-Host "Do not change cohort or source rules."
    Write-Host "The same logical attempt may be resumed only under the frozen resume rule."
    exit $rc
}

if (-not (Test-Path -LiteralPath $OutPath)) { throw "Result artifact missing after zero exit." }
$result = Get-Content -Raw -LiteralPath $OutPath | ConvertFrom-Json
if ($result.verdict -ne "D3_A3_SELECTIVE_SOURCE_ACQUISITION_PASS") { throw "Unexpected result verdict: $($result.verdict)" }
if ([int]$result.rgb_count -ne 100 -or [int]$result.mask_count -ne 100) { throw "Source file counts are not exact100 RGB + exact100 PBM." }
if (@($result.completed_objects).Count -ne 10) { throw "Completed object count is not 10." }
if (@($result.temporary_archives_remaining).Count -ne 0) { throw "Temporary TGZ archives remain." }

foreach ($field in @("rgba_generation_performed","reconstruction_performed","neutral_rendering_performed","scoring_performed","review_labels_accessed","private_mapping_accessed","gt_utility_metrics_accessed","holdout_accessed")) {
    if ($result.$field -ne $false) { throw "Scientific boundary violation in result: $field" }
}

$ResultSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $OutPath).Hash.ToLower()
$MarkerSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $MarkerPath).Hash.ToLower()
Write-Host ""
Write-Host "=== D3-A3-M0 SOURCE ACQUISITION PASS ==="
Write-Host "result                =" $OutPath
Write-Host "result_sha256         =" $ResultSha
Write-Host "attempt_marker_sha256 =" $MarkerSha
Write-Host "rgb_count             = 100"
Write-Host "mask_count            = 100"
Write-Host "holdout100            = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not run RGBA materialization, reconstruction, rendering, scoring, or review."
