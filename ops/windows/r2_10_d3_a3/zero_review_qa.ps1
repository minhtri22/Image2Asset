param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

Write-Host "=== R2.10-D3-A3.5 zero-review QA ==="
Write-Host "STATIC REPO QA ONLY - no dataset access, no network, no review, holdout sealed."

python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_source_acquisition.py .\research\current\r2_10_d3_a3\src\test_d3_a3_zero_review_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python .\research\current\r2_10_d3_a3\src\qa_d3_a3_zero_review.py --out .\evidence\r2_10\d3\a3\post_migration_zero_review_qa.json
exit $LASTEXITCODE