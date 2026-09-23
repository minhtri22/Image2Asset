param(
  [string]$Out = ""
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) { $Python = "python" }
$Runner = Join-Path $RepoRoot "research\current\r2_10_d3_a3\src\qa_d3_b2_fast_train.py"
if ([string]::IsNullOrWhiteSpace($Out)) {
  $Out = Join-Path $RepoRoot "evidence\local\d3_b2_perf_v1\zero_science_qa.json"
}
Write-Host "=== D3-B2 Performance-v1 zero-science QA ==="
Write-Host "No scientific cache, labels, mappings, fresh data, or holdout are accessed."
& $Python $Runner --out $Out
exit $LASTEXITCODE
