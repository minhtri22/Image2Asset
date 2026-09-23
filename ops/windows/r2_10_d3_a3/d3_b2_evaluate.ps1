param(
  [string]$D3A2Mapping = "D:\I2A\r2_10_d3_a2_private\private_mapping.json",
  [string]$D3A3Mapping = "D:\I2A\r2_10_d3_a3_review_package\private\private_mapping.json",
  [string]$ScoreRoot = "D:\I2A\r2_10_d3_b2_spent",
  [string]$Out = "D:\I2A\r2_10_d3_b2_evaluation\d3_b2_evaluation_result.json"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) { throw "Pinned Python missing: $Python" }

$Evaluator = Join-Path $RepoRoot "research\current\r2_10_d3_a3\src\run_d3_b2_evaluation.py"
$Authorization = Join-Path $RepoRoot "governance\contracts\r2_10_d3_b2_spent_development_evaluation_authorization.json"
$D3A2Labels = Join-Path $RepoRoot "evidence\r2_10_d3_a2_assistant_review_diagnostic.csv"
$D3A3Labels = Join-Path $RepoRoot "evidence\r2_10\d3\a3\d3_a3_primary_review_labels.csv"

foreach ($p in @($Evaluator,$Authorization,$D3A2Labels,$D3A3Labels,$D3A2Mapping,$D3A3Mapping,$ScoreRoot)) {
  if (-not (Test-Path -LiteralPath $p)) { throw "Required evaluation input missing: $p" }
}

$auth = Get-Content -Raw -LiteralPath $Authorization | ConvertFrom-Json
if ($auth.stage -ne "R2.10-D3-B2-SPENT-DEVELOPMENT-EVALUATION-AUTHORIZATION") {
  throw "Evaluation authorization stage mismatch"
}
if ($auth.authorization_token -ne "R2.10-D3-B2-EVAL-570d2097") {
  throw "Evaluation authorization token mismatch"
}
if ($auth.governance.evaluation_execution_authorized -ne $true) {
  throw "Evaluation execution is inactive. STOP before label/private-mapping access."
}
if ($auth.governance.holdout100 -ne "SEALED") {
  throw "holdout100 boundary drift"
}

$EvaluatorBlob = (& git -C $RepoRoot hash-object $Evaluator).Trim()
$LauncherBlob = (& git -C $RepoRoot hash-object $MyInvocation.MyCommand.Path).Trim()
if ($EvaluatorBlob -ne $auth.evaluator_blob) { throw "Evaluator blob drift: $EvaluatorBlob" }
if ($LauncherBlob -ne $auth.launcher_blob) { throw "Launcher blob drift: $LauncherBlob" }

Write-Host ""
Write-Host "============================================================"
Write-Host "D3-B2 SPENT-DEVELOPMENT EVALUATION"
Write-Host "REPO ROOT        : $RepoRoot"
Write-Host "SCORE ROOT       : $ScoreRoot"
Write-Host "D3-A2 LABELS     : $D3A2Labels"
Write-Host "D3-A2 MAPPING    : $D3A2Mapping"
Write-Host "D3-A3 LABELS     : $D3A3Labels"
Write-Host "D3-A3 MAPPING    : $D3A3Mapping"
Write-Host "PRIMARY ARTIFACT : $Out"
Write-Host "holdout100       : SEALED"
Write-Host "============================================================"
Write-Host ""

& $Python $Evaluator `
  --repo-root $RepoRoot `
  --authorization $Authorization `
  --launcher-path $MyInvocation.MyCommand.Path `
  --score-root $ScoreRoot `
  --d3a2-labels $D3A2Labels `
  --d3a2-mapping $D3A2Mapping `
  --d3a3-labels $D3A3Labels `
  --d3a3-mapping $D3A3Mapping `
  --out $Out

if ($LASTEXITCODE -ne 0) {
  throw "D3-B2 evaluation STOPPED rc=$LASTEXITCODE"
}

Write-Host ""
Write-Host "============================================================"
Write-Host "EVALUATION COMPLETE"
Write-Host "PRIMARY ARTIFACT : $Out"
Write-Host "SHA256           :" (Get-FileHash -Algorithm SHA256 -LiteralPath $Out).Hash.ToLowerInvariant()
Write-Host "UPLOAD THIS FILE : $Out"
Write-Host "============================================================"
