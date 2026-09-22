param(
    [string]$OutRoot = "D:\I2A\r2_10_d3_n1_dev",
    [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
    [string]$XFeatRepo = "D:\I2A\models\xfeat-e92685f",
    [string]$DinoModelDir = "D:\I2A\models\dino-vitb16-f010b059"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$Authorization = "governance/contracts/r2_10_d3_n1_development_authorization.json"
$Runner = "research/current/r2_10_d3_a3/src/run_d3_n1_development.py"
$Test = "research/current/r2_10_d3_a3/src/test_d3_n1_development.py"

Write-Host "=== R2.10-D3-N1 DEVELOPMENT-ONLY MACRO ==="
Write-Host "IRCA source-relative controls + SCPC silhouette geometry on spent D3-A2/D3-A3 only."
Write-Host "Sequence: static tests -> unlabeled 20-case feasibility pilot -> 200-case materialization -> score freeze -> spent-label survival gates."
Write-Host "NO fresh validation, candidate freeze, threshold/product-risk, or holdout."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $Authorization | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_DEVELOPMENT_ONLY" -or $Auth.authorized -ne $true) { throw "D3-N1 development authorization inactive." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state mismatch." }
if ($Auth.fresh_validation_authorized -ne $false -or $Auth.candidate_freeze_authorized -ne $false) { throw "Downstream boundary unexpectedly open." }

foreach ($binding in $Auth.bindings.PSObject.Properties) {
    $path=[string]$binding.Name; $expected=[string]$binding.Value
    if (-not (Test-Path -LiteralPath $path)) { throw "Bound file missing: $path" }
    $actual=(& git hash-object -- $path).Trim()
    if ($actual -ne $expected) { throw "Bound blob drift: $path expected=$expected actual=$actual" }
}

$SelfBlob = (& git hash-object -- $MyInvocation.MyCommand.Path).Trim()
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) { throw "Launcher blob drift." }

python -m pytest $Test -q
if ($LASTEXITCODE -ne 0) { throw "D3-N1 implementation/contract tests failed." }

if (-not (Test-Path -LiteralPath $Python)) { throw "Pinned XPU Python not found: $Python" }

& $Python $Runner `
  --authorization $Authorization `
  --dino-model-dir $DinoModelDir `
  --xfeat-repo $XFeatRepo `
  --out-root $OutRoot
$rc=$LASTEXITCODE
if ($rc -ne 0) {
    Write-Host ""
    Write-Host "D3-N1 DEVELOPMENT MACRO STOPPED."
    Write-Host "Do not change controls/metric/fusion. Existing case checkpoints may be reused under the same design."
    exit $rc
}

$Result = Join-Path $OutRoot "d3_n1_development_result.json"
$R = Get-Content -Raw -LiteralPath $Result | ConvertFrom-Json

Write-Host ""
Write-Host "=== D3-N1 DEVELOPMENT COMPLETE ==="
Write-Host "classification              =" $R.classification
Write-Host "CAL_SURVIVE                 =" $R.survival.CAL.pass
Write-Host "GEO_SURVIVE                 =" $R.survival.GEO.pass
Write-Host "ARCH_SURVIVE                =" $R.survival.ARCH.pass
Write-Host "raw_joint_all               =" $R.metrics.raw_joint.all.value
Write-Host "F_all                       =" $R.metrics.F.all.value
Write-Host "G_all                       =" $R.metrics.G.all.value
Write-Host "Q_all                       =" $R.metrics.Q_dev.all.value
Write-Host "F_cross                     =" $R.metrics.F.cross.value
Write-Host "Q_cross                     =" $R.metrics.Q_dev.cross.value
Write-Host "F_G_spearman                =" $R.F_G_spearman
Write-Host "candidate_freeze_eligible   =" $R.candidate_freeze_eligible
Write-Host "result_sha256               =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $Result).Hash.ToLower())
Write-Host "holdout100                  = SEALED"
Write-Host ""
Write-Host "STOP HERE. Return d3_n1_development_result.json."
Write-Host "If mechanisms survive, freeze exactly one candidate next. If falsified, return to theory; do not search alternates on this spent plane."
