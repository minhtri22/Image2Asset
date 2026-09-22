param(
    [string]$ReviewerRoot = "D:\I2A\r2_10_d3_a3_review_package\reviewer",
    [string]$ReviewerZip = "D:\I2A\r2_10_d3_a3_review_package\reviewer_bundle.zip",
    [string]$OutRoot = "D:\I2A\r2_10_d3_a3_primary_review"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m5_primary_review.json"
$RunnerPath = "research/current/r2_10_d3_a3/src/build_d3_a3_primary_reviewbook.py"
$TestPath = "research/current/r2_10_d3_a3/src/test_d3_a3_primary_reviewbook.py"
$ExpectedToken = "R2.10-D3-A3-M5-PRIMARY-REVIEW-v1"

Write-Host "=== R2.10-D3-A3-M5 PRIMARY REVIEWBOOK EXPORT ==="
Write-Host "PRESENTATION-ONLY: verify blinded reviewer package -> build 100-page lossless reviewbook PDF."
Write-Host "NO private mapping/seed access. NO labels/scoring/holdout."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_PRIMARY_REVIEWBOOK_AND_REVIEW") { throw "M5 authorization inactive." }
if ($Auth.authorization_token -ne $ExpectedToken -or $Auth.authorized -ne $true) { throw "M5 authorization mismatch." }
if ($Auth.review_authorized -ne $true) { throw "Primary review is not authorized." }
if ($Auth.private_mapping_access_authorized -ne $false) { throw "Private mapping access must remain forbidden." }
if ($Auth.scoring_authorized -ne $false) { throw "Scoring boundary unexpectedly open." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state mismatch." }

foreach ($binding in $Auth.bindings.PSObject.Properties) {
  $path=[string]$binding.Name; $expected=[string]$binding.Value
  if (-not (Test-Path -LiteralPath $path)) { throw "Bound file missing: $path" }
  $actual=(& git hash-object -- $path).Trim()
  if ($actual -ne $expected) { throw "Bound blob drift: $path expected=$expected actual=$actual" }
}

$SelfBlob = (& git hash-object -- $MyInvocation.MyCommand.Path).Trim()
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) { throw "Launcher blob drift." }

python -m pytest $TestPath -q
if ($LASTEXITCODE -ne 0) { throw "M5 reviewbook tests failed." }

python $RunnerPath `
  --authorization $AuthorizationPath `
  --reviewer-root $ReviewerRoot `
  --reviewer-zip $ReviewerZip `
  --out-root $OutRoot
$rc=$LASTEXITCODE
if ($rc -ne 0) {
  Write-Host ""; Write-Host "M5 REVIEWBOOK EXPORT STOPPED."
  Write-Host "Do not expose private mapping/seed. Fix only presentation plumbing under unchanged blinded package."
  exit $rc
}

$ResultPath = Join-Path $OutRoot "reviewbook_result.json"
$R=Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
if ($R.verdict -ne "D3_A3_PRIMARY_REVIEWBOOK_EXPORT_PASS") { throw "Unexpected M5 verdict: $($R.verdict)" }

Write-Host ""
Write-Host "=== D3-A3-M5 PRIMARY REVIEWBOOK EXPORT PASS ==="
Write-Host "reviewbook_pdf        =" $R.reviewbook_pdf
Write-Host "reviewbook_pdf_sha256 =" $R.reviewbook_pdf_sha256
Write-Host "reviewbook_pdf_bytes  =" $R.reviewbook_pdf_bytes
Write-Host "result_path           =" $ResultPath
Write-Host "result_sha256         =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower())
Write-Host "page_count            =" $R.page_count
Write-Host "private_mapping       = NOT ACCESSED"
Write-Host "review_performed      = false"
Write-Host "labels_materialized   = false"
Write-Host "holdout100            = SEALED"
Write-Host ""
Write-Host "Upload ONLY d3_a3_primary_reviewbook.pdf and reviewbook_result.json."
Write-Host "Do NOT upload BLINDING_SEED_PRIVATE.hex, private_mapping.json, or the private folder."
