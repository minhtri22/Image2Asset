param(
  [string]$FreshManifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json",
  [string]$D2AResult = "",
  [string]$RenderRoot = "D:\I2A\r2_10_d2_neutral_renders",
  [string]$ReviewerRoot = "D:\I2A\r2_10_d3_a2_review_bundle",
  [string]$PrivateRoot = "D:\I2A\r2_10_d3_a2_private"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if ([string]::IsNullOrWhiteSpace($D2AResult)) {
  $D2AResult = Join-Path $RepoRoot "r2_10_d2_a_render_result.json"
}

$AuthPath = Join-Path $RepoRoot "contracts\r2_10_d3_a2_review_authorization.json"
$Materializer = Join-Path $RepoRoot "r2_10_d3\materialize_d3_a2_blinded_bundle.py"
$Marker = "D:\I2A\r2_10_d3_a2_phase_m_attempt_started.json"

$ExpectedToken = "R2.10-D3-A2-M-51bb46dd"
$ExpectedSpecLockBlob = "a4fab259fd9a0a626ed8e66f5a2760994dbdc928"
$ExpectedProtocolBlob = "9d4dbe57973cb1e3761b3c1f70c677024173d312"
$ExpectedQaBlob = "51bb46dd15a42029134ba2f7b6557497479a0e31"
$ExpectedMaterializerBlob = "9095e9fe36afb4816832854e2a4c9c0e3a5f5d7e"

Write-Host "=== R2.10-D3-A2 Phase M authorization preflight ==="
if (-not (Test-Path $AuthPath)) { throw "Authorization contract missing: $AuthPath" }
$auth = Get-Content -Raw -LiteralPath $AuthPath | ConvertFrom-Json
if ($auth.stage -ne "R2.10-D3-A2-AUTHORIZATION") { throw "Authorization stage mismatch" }
if ($auth.status -ne "AUTHORIZED_PHASE_M_ONE_SHOT") { throw "Phase M authorization status inactive: $($auth.status)" }
if ($auth.authorized -ne $true) { throw "Phase M master authorization is false" }
if ($auth.authorization_token -ne $ExpectedToken) { throw "Phase M token mismatch" }
if ($auth.spec_lock_git_blob_sha -ne $ExpectedSpecLockBlob) { throw "Spec-lock binding mismatch" }
if ($auth.protocol_git_blob_sha -ne $ExpectedProtocolBlob) { throw "Protocol binding mismatch" }
if ($auth.zero_review_qa_git_blob_sha -ne $ExpectedQaBlob) { throw "Zero-review QA binding mismatch" }
if ($auth.phases.bundle_materialization_authorized -ne $true) { throw "Bundle materialization not authorized" }
if ($auth.phases.human_review_authorized -ne $false) { throw "Human review MUST remain unauthorized in Phase M" }
if ($auth.phases.label_validation_authorized -ne $false) { throw "Label validation MUST remain unauthorized in Phase M" }

$matBlob = (& git -C $RepoRoot hash-object $Materializer).Trim()
if ($LASTEXITCODE -ne 0) { throw "git hash-object failed for materializer" }
if ($matBlob -ne $ExpectedMaterializerBlob) { throw "Materializer blob drift: $matBlob" }

if (Test-Path $Marker) { throw "Phase M one-shot marker already exists; DO NOT RERUN" }
foreach ($root in @($ReviewerRoot, $PrivateRoot)) {
  if (Test-Path $root) {
    $entries = @(Get-ChildItem -LiteralPath $root -Force)
    if ($entries.Count -gt 0) { throw "Output root is not empty: $root" }
  }
}

# One-shot authorization is consumed by ATTEMPT, not by success.
# Marker is written BEFORE fresh manifest/source/render inputs are read by the materializer.
$markerObj = [ordered]@{
  stage = "R2.10-D3-A2-PHASE-M"
  authorization_token = $ExpectedToken
  started_utc = [DateTime]::UtcNow.ToString("o")
  repo_head = (& git -C $RepoRoot rev-parse HEAD).Trim()
  spec_lock_git_blob_sha = $ExpectedSpecLockBlob
  protocol_git_blob_sha = $ExpectedProtocolBlob
  zero_review_qa_git_blob_sha = $ExpectedQaBlob
  materializer_git_blob_sha = $ExpectedMaterializerBlob
  fresh_manifest = $FreshManifest
  d2_a_result = $D2AResult
  render_root = $RenderRoot
  reviewer_root = $ReviewerRoot
  private_root = $PrivateRoot
  human_review_authorized = $false
  label_validation_authorized = $false
  automatic_retry = $false
}
$markerJson = $markerObj | ConvertTo-Json -Depth 8
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($Marker, $markerJson, $utf8NoBom)

Write-Host "One-shot marker written BEFORE fresh-data access:"
Write-Host $Marker
Write-Host "=== Materialize blinded reviewer/private bundles ONLY ==="
Write-Host "Human review remains UNAUTHORIZED."

$pyArgs = @(
  $Materializer,
  "--authorization", $AuthPath,
  "--fresh-manifest", $FreshManifest,
  "--d2a-result", $D2AResult,
  "--render-root", $RenderRoot,
  "--reviewer-root", $ReviewerRoot,
  "--private-root", $PrivateRoot
)
& python @pyArgs
$rc = $LASTEXITCODE
if ($rc -ne 0) {
  Write-Host "Phase M STOPPED after one-shot marker. DO NOT RERUN."
  exit $rc
}

$PrivateMapping = Join-Path $PrivateRoot "private_mapping.json"
$MaterializationResult = Join-Path $PrivateRoot "materialization_result.json"
$ReviewerManifest = Join-Path $ReviewerRoot "REVIEWER_MANIFEST.json"
foreach ($p in @($PrivateMapping,$MaterializationResult,$ReviewerManifest)) {
  if (-not (Test-Path $p)) { throw "Expected Phase M output missing: $p" }
}

Write-Host "=== R2.10-D3-A2 Phase M materialization completed ==="
Write-Host "private_mapping_sha256 =" (Get-FileHash -Algorithm SHA256 -LiteralPath $PrivateMapping).Hash.ToLower()
Write-Host "materialization_result_sha256 =" (Get-FileHash -Algorithm SHA256 -LiteralPath $MaterializationResult).Hash.ToLower()
Write-Host "reviewer_manifest_sha256 =" (Get-FileHash -Algorithm SHA256 -LiteralPath $ReviewerManifest).Hash.ToLower()
Write-Host ""
Write-Host "DO NOT OPEN reviewer cases yet."
Write-Host "Next gate: independent D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS."
Write-Host "human_review_authorized = false"
Write-Host "label_validation_authorized = false"
