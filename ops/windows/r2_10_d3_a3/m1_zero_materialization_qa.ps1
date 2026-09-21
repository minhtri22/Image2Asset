param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

Write-Host "=== R2.10-D3-A3-M1 zero-materialization QA ==="
Write-Host "STATIC/SYNTHETIC QA ONLY - no fresh source decode, no RGBA materialization, no reconstruction, no review, holdout sealed."

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_m1_rgba_materialization.py .\research\current\r2_10_d3_a3\src\test_d3_a3_m1_zero_materialization_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$Out = "D:\I2A\r2_10_d3_a3_m1\zero_materialization_qa.json"
python .\research\current\r2_10_d3_a3\src\qa_d3_a3_m1_zero_materialization.py --out "$Out"
exit $LASTEXITCODE
