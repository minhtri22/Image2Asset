param(
  [string]$Out = ""
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) { $Python = "python" }
$Runner = Join-Path $RepoRoot "research\current\r2_10_d3_a3\src\qa_d3_b2_evaluation.py"

if ([string]::IsNullOrWhiteSpace($Out)) {
  $Out = Join-Path $RepoRoot "evidence\local\d3_b2_evaluator_qa\d3_b2_evaluator_qa.json"
}

Write-Host ""
Write-Host "============================================================"
Write-Host "D3-B2 EVALUATOR ZERO-SCIENCE QA"
Write-Host "REPO ROOT        : $RepoRoot"
Write-Host "PRIMARY ARTIFACT : $Out"
Write-Host "REAL LABELS      : NOT READ"
Write-Host "REAL MAPPINGS    : NOT READ"
Write-Host "holdout100       : SEALED"
Write-Host "============================================================"
Write-Host ""

& $Python $Runner --out $Out
if ($LASTEXITCODE -ne 0) { throw "D3-B2 evaluator QA failed rc=$LASTEXITCODE" }

Write-Host ""
Write-Host "============================================================"
Write-Host "QA COMPLETE"
Write-Host "PRIMARY ARTIFACT : $Out"
Write-Host "SHA256           :" (Get-FileHash -Algorithm SHA256 -LiteralPath $Out).Hash.ToLowerInvariant()
Write-Host "UPLOAD THIS FILE : $Out"
Write-Host "============================================================"
