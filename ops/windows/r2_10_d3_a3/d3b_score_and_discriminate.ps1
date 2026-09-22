param(
    [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
    [string]$PrivateMapping = "D:\I2A\r2_10_d3_a3_review_package\private\private_mapping.json",
    [string]$M1Root = "D:\I2A\r2_10_d3_a3_m1",
    [string]$M3FinalRoot = "D:\I2A\r2_10_d3_a3_m3_final",
    [string]$RenderRoot = "D:\I2A\r2_10_d3_a3_m3_neutral_renders",
    [string]$DinoModelDir = "D:\I2A\models\dino-vitb16-f010b059",
    [string]$XFeatRepo = "D:\I2A\models\xfeat-e92685f",
    [string]$OutRoot = "D:\I2A\r2_10_d3_a3_d3b"
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repo root." }
Set-Location $RepoRoot

$Authorization = "governance/contracts/r2_10_d3_a3_d3b_lean.json"
$Runner = "research/current/r2_10_d3_a3/src/run_d3_a3_d3b_lean.py"
$Test = "research/current/r2_10_d3_a3/src/test_d3_a3_d3b_lean.py"
$Labels = "evidence/r2_10/d3/a3/d3_a3_primary_review_labels.csv"
$ReviewResult = "evidence/r2_10/d3/a3/d3_a3_primary_review_result.json"
$M1Manifest = Join-Path $M1Root "manifest.json"
$M3Inventory = Join-Path $M3FinalRoot "m3_canonical_render_inventory.json"
$ExpectedToken = "R2.10-D3-A3-D3B-LEAN-v1"

Write-Host "=== R2.10-D3-A3 D3-B LEAN SCORE + DISCRIMINATION ==="
Write-Host "ONE MACRO: frozen candidate scoring on NEW D3-A3 cohort -> score freeze -> mapping join -> threshold-free discrimination."
Write-Host "Checkpointing: DINO/XFeat each run in 5 two-object blocks; completed blocks are reused after validation."
Write-Host "NO candidate tuning, no threshold selection, no risk-budget evaluation, no holdout."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

if (-not (Test-Path -LiteralPath $Python)) { throw "Pinned Python missing: $Python" }
if (-not (Test-Path -LiteralPath $PrivateMapping)) { throw "Private mapping missing: $PrivateMapping" }
if (-not (Test-Path -LiteralPath $M1Manifest)) { throw "M1 manifest missing: $M1Manifest" }
if (-not (Test-Path -LiteralPath $M3Inventory)) { throw "M3 inventory missing: $M3Inventory" }

$Auth = Get-Content -Raw -LiteralPath $Authorization | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_LEAN_NEW_COHORT_SCORE_AND_DISCRIMINATION") { throw "D3-B authorization inactive." }
if ($Auth.authorization_token -ne $ExpectedToken -or $Auth.authorized -ne $true) { throw "D3-B authorization mismatch." }
if ($Auth.threshold_selection_authorized -ne $false -or $Auth.risk_budget_evaluation_authorized -ne $false) { throw "Downstream scope unexpectedly open." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state mismatch." }

foreach ($binding in $Auth.bindings.PSObject.Properties) {
    $path=[string]$binding.Name; $expected=[string]$binding.Value
    if (-not (Test-Path -LiteralPath $path)) { throw "Bound file missing: $path" }
    $actual=(& git hash-object -- $path).Trim()
    if ($actual -ne $expected) { throw "Bound blob drift: $path expected=$expected actual=$actual" }
}

$SelfBlob = (& git hash-object -- $MyInvocation.MyCommand.Path).Trim()
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) { throw "Launcher blob drift." }

# Contract tests are repository/static tests and do not require the pinned
# XPU scientific runtime. Run them with the ambient project Python, which
# already carries pytest. Keep the pinned interpreter exclusively for the
# actual frozen D3-B scoring/discrimination runner.
python -m pytest $Test -q
if ($LASTEXITCODE -ne 0) { throw "D3-B contract tests failed." }

$Args = @(
    $Runner,
    "--authorization", $Authorization,
    "--labels", $Labels,
    "--review-result", $ReviewResult,
    "--private-mapping", $PrivateMapping,
    "--m1-manifest", $M1Manifest,
    "--m1-root", $M1Root,
    "--m3-inventory", $M3Inventory,
    "--render-root", $RenderRoot,
    "--dino-model-dir", $DinoModelDir,
    "--xfeat-repo", $XFeatRepo,
    "--out-root", $OutRoot
)
& $Python @Args
$rc=$LASTEXITCODE

$ResultPath = Join-Path $OutRoot "d3_b_discrimination_result.json"
if (Test-Path -LiteralPath $ResultPath) {
    Write-Host "Result:" $ResultPath
    Write-Host "Result SHA256:" ((Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower())
}

if ($rc -ne 0) {
    Write-Host ""
    Write-Host "D3-B MACRO STOPPED."
    Write-Host "Do not tune candidate or open holdout. The same macro is resumable from validated two-object scoring blocks."
    exit $rc
}

$R = Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
Write-Host ""
Write-Host "=== D3-A3 D3-B SCORE + DISCRIMINATION COMPLETE ==="
Write-Host "classification             =" $R.classification
Write-Host "primary_concordance        =" $R.primary_metric.value
Write-Host "cluster_bootstrap_ci95     =" ($R.primary_metric.cluster_bootstrap.ci95 -join ", ")
Write-Host "cluster_permutation_p      =" $R.primary_metric.cluster_permutation.p_one_sided
Write-Host "auc_accept_vs_rest         =" $R.secondary_metrics.auc_accept_vs_rest.value
Write-Host "auc_nonreject_vs_reject    =" $R.secondary_metrics.auc_nonreject_vs_reject.value
Write-Host "candidate_score_sha256     =" $R.candidate_score_csv_sha256
Write-Host "threshold_selection        = false"
Write-Host "risk_budget_evaluation     = false"
Write-Host "holdout100                 = SEALED"
Write-Host ""
Write-Host "STOP HERE. Return d3_b_discrimination_result.json. No threshold/risk/holdout work is authorized yet."
