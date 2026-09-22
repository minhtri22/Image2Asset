param(
    [string]$M3FinalRoot = "D:\\I2A\\r2_10_d3_a3_m3_final",
    [string]$M1Root = "D:\\I2A\\r2_10_d3_a3_m1",
    [string]$RenderRoot = "D:\\I2A\\r2_10_d3_a3_m3_neutral_renders",
    [string]$OutRoot = "D:\\I2A\\r2_10_d3_a3_review_package"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m4_review_package.json"
$RunnerPath = "research/current/r2_10_d3_a3/src/build_d3_a3_review_package.py"
$TestPath = "research/current/r2_10_d3_a3/src/test_d3_a3_review_package.py"
$ExpectedToken = "R2.10-D3-A3-M4-REVIEW-PACKAGE-v1"

Write-Host "=== R2.10-D3-A3-M4 LEAN REVIEW PACKAGE ==="
Write-Host "ONE CLICK: verify frozen M1/M3 evidence -> blind exact100 -> copy exact evidence -> build reviewer sheets/HTML -> self-audit -> zip."
Write-Host "NO review labels are created. NO scoring or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_LEAN_REVIEW_PACKAGE_MATERIALIZATION") { throw "M4 authorization inactive." }
if ($Auth.authorization_token -ne $ExpectedToken -or $Auth.authorized -ne $true) { throw "M4 authorization mismatch." }
if ($Auth.review_authorized -ne $false -or $Auth.scoring_authorized -ne $false) { throw "Reviewer/scoring boundary unexpectedly open." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state mismatch." }

foreach ($binding in $Auth.bindings.PSObject.Properties) {
  $path=[string]$binding.Name; $expected=[string]$binding.Value
  if (-not (Test-Path -LiteralPath $path)) { throw "Bound file missing: $path" }
  $actual=(& git hash-object -- $path).Trim()
  if ($actual -ne $expected) { throw "Bound blob drift: $path expected=$expected actual=$actual" }
}

$SelfBlob = (& git hash-object -- $MyInvocation.MyCommand.Path).Trim()
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) { throw "Launcher blob drift." }

# Pillow availability is exercised by pytest because the test imports the M4
# materializer, which imports PIL at module load. Avoid native-shell quoting
# through python -c on Windows PowerShell.
python -m pytest $TestPath -q
if ($LASTEXITCODE -ne 0) { throw "M4 package tests failed." }

$M3Result = Join-Path $M3FinalRoot "m3_lean_finalize_result.json"
$M3Inventory = Join-Path $M3FinalRoot "m3_canonical_render_inventory.json"
$M1Manifest = Join-Path $M1Root "manifest.json"

python $RunnerPath `
  --authorization $AuthorizationPath `
  --m3-result $M3Result `
  --m3-inventory $M3Inventory `
  --m1-manifest $M1Manifest `
  --m1-root $M1Root `
  --render-root $RenderRoot `
  --out-root $OutRoot
$rc=$LASTEXITCODE
if ($rc -ne 0) {
  Write-Host ""; Write-Host "M4 REVIEW PACKAGE STOPPED."
  Write-Host "No primary labels are authorized. Fix only plumbing under unchanged frozen evidence, then resume this macro."
  exit $rc
}

$ResultPath = Join-Path $OutRoot "private\materialization_result.json"
$R=Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
if ($R.verdict -ne "D3_A3_REVIEW_PACKAGE_MATERIALIZATION_PASS") { throw "Unexpected M4 verdict: $($R.verdict)" }

Write-Host ""
Write-Host "=== D3-A3-M4 REVIEW PACKAGE PASS ==="
Write-Host "result_path          =" $ResultPath
Write-Host "result_sha256        =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower())
Write-Host "reviewer_zip         =" $R.reviewer_zip
Write-Host "reviewer_zip_sha256  =" $R.reviewer_zip_sha256
Write-Host "reviewer_bundle_hash =" $R.reviewer_bundle_digest
Write-Host "case_count           =" $R.case_count
Write-Host "views_per_case       =" $R.views_per_case
Write-Host "identity_leaks       =" $R.reviewer_identity_leaks.Count
Write-Host "review_performed     = false"
Write-Host "labels_materialized  = false"
Write-Host "holdout100           = SEALED"
Write-Host ""
Write-Host "STOP HERE at the scientific review boundary."
Write-Host "Upload ONLY reviewer_bundle.zip and materialization_result.json next. Do NOT upload the private folder or BLINDING_SEED_PRIVATE.hex."
