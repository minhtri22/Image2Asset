param(
  [string]$Out = ""
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) { $Python = "python" }
$Runner = Join-Path $RepoRoot "research\current\r2_10_d3_a3\src\qa_d3_b2_phase_s_executor.py"
if ([string]::IsNullOrWhiteSpace($Out)) {
  $Out = Join-Path $RepoRoot "evidence\local\d3_b2_phase_s_executor_qa\executor_qa.json"
}
& $Python $Runner --out $Out
exit $LASTEXITCODE
