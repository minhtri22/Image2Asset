param(
    [string]$DatasetRoot = "D:\I2A\r2-ycb",
    [string]$RunRoot = "D:\I2A\r2_10_d3_a3_m1"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m1_execution_authorization.json"
$ExpectedToken = "R2.10-D3-A3-M1-E-a4f5a915"

Write-Host "=== R2.10-D3-A3-M1 RGBA materialization ==="
Write-Host "RGBA MATERIALIZATION ONLY - no reconstruction, rendering, scoring, review, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }

& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

if (-not (Test-Path -LiteralPath $AuthorizationPath)) { throw "Authorization contract missing: $AuthorizationPath" }
$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_RGBA_MATERIALIZATION_ONLY") { throw "M1 execution authorization is not active." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true -or $Auth.rgba_materialization_authorized -ne $true) { throw "RGBA materialization is not authorized." }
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

Write-Host "Authorization token =" $Auth.authorization_token
Write-Host "Source manifest     =" $Auth.source_manifest_sha256
Write-Host "Frozen case count   =" $Auth.case_count

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_m1_rgba_materialization.py .\research\current\r2_10_d3_a3\src\test_d3_a3_m1_zero_materialization_qa.py -q
if ($LASTEXITCODE -ne 0) { throw "Pre-execution synthetic/regression tests failed." }

New-Item -ItemType Directory -Force -Path $RunRoot | Out-Null
$MarkerPath = Join-Path $RunRoot "attempt_started.json"
$ResultPath = Join-Path $RunRoot "materialization_result.json"
$ManifestPath = Join-Path $RunRoot "manifest.json"

if (Test-Path -LiteralPath $ResultPath) {
    throw "M1 materialization_result.json already exists. Do not rerun a completed M1 attempt."
}

if (-not (Test-Path -LiteralPath $MarkerPath)) {
    $marker = [ordered]@{
        stage = "R2.10-D3-A3-M1"
        authorization_token = $Auth.authorization_token
        source_manifest_sha256 = $Auth.source_manifest_sha256
        case_count = [int]$Auth.case_count
        repo_head_at_first_start = (& git rev-parse HEAD).Trim()
        started_at_utc = (Get-Date).ToUniversalTime().ToString("o")
        logical_attempt = 1
        deterministic_resume_allowed = $true
    }
    [System.IO.File]::WriteAllText($MarkerPath,(($marker | ConvertTo-Json -Depth 8)+[Environment]::NewLine),[System.Text.UTF8Encoding]::new($false))
    Write-Host "M1 attempt marker written before fresh source decode:"
    Write-Host $MarkerPath
} else {
    $marker = Get-Content -Raw -LiteralPath $MarkerPath | ConvertFrom-Json
    if ($marker.authorization_token -ne $Auth.authorization_token) { throw "Existing M1 marker token mismatch." }
    if ($marker.source_manifest_sha256 -ne $Auth.source_manifest_sha256) { throw "Existing M1 marker source-manifest mismatch." }
    if ([int]$marker.case_count -ne [int]$Auth.case_count) { throw "Existing M1 marker case-count mismatch." }
    Write-Host "Existing marker accepted for deterministic resume of the same logical M1 attempt."
}

& python .\research\current\r2_10_d3_a3\src\materialize_d3_a3_m1_rgba.py --dataset-root "$DatasetRoot" --source-manifest .\evidence\r2_10\d3\a3\m0_source_hash_manifest.json --out-root "$RunRoot"
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "M1 RGBA MATERIALIZATION FAIL / STOP."
    Write-Host "Do not change source cohort, mask semantics, transform, or downstream science."
    Write-Host "The same logical attempt may be resumed only under the unchanged frozen authorization."
    exit $rc
}

if (-not (Test-Path -LiteralPath $ResultPath)) { throw "M1 result artifact missing." }
if (-not (Test-Path -LiteralPath $ManifestPath)) { throw "M1 manifest artifact missing." }
$Result = Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
if ($Result.verdict -ne "D3_A3_M1_RGBA_MATERIALIZATION_PASS") { throw "Unexpected M1 verdict: $($Result.verdict)" }
if ([int]$Result.case_count -ne 100 -or [int]$Result.png_count -ne 100) { throw "M1 exact100 output count failed." }
if ([int]$Result.source_hash_mismatches -ne 0) { throw "M1 source hash mismatch count is nonzero." }
if (@($Result.degenerate_masks).Count -ne 0) { throw "M1 degenerate mask list is nonempty." }
if ([int]$Result.reopen_mismatch_pixels -ne 0) { throw "M1 reopen mismatch pixels is nonzero." }
foreach ($field in @("reconstruction_performed","neutral_rendering_performed","scoring_performed","review_labels_accessed","gt_utility_metrics_accessed","holdout_accessed")) {
    if ($Result.$field -ne $false) { throw "M1 downstream boundary violation: $field" }
}

$PngCount = @(Get-ChildItem -LiteralPath (Join-Path $RunRoot "images") -Filter "*.png" -File).Count
if ($PngCount -ne 100) { throw "M1 image directory count is $PngCount, expected 100." }

$ResultSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower()
$ManifestSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $ManifestPath).Hash.ToLower()
$MarkerSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $MarkerPath).Hash.ToLower()

Write-Host ""
Write-Host "=== D3-A3-M1 RGBA MATERIALIZATION PASS ==="
Write-Host "result_path          =" $ResultPath
Write-Host "result_sha256        =" $ResultSha
Write-Host "manifest_path        =" $ManifestPath
Write-Host "manifest_sha256      =" $ManifestSha
Write-Host "attempt_marker_sha256=" $MarkerSha
Write-Host "png_count            = 100"
Write-Host "holdout100           = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not run reconstruction, rendering, scoring, or review."
