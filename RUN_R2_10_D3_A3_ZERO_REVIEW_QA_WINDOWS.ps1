param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RepoRoot

Write-Host "=== R2.10-D3-A3.5 zero-review QA ==="
Write-Host "STATIC REPO QA ONLY - no dataset access, no network, no review, holdout sealed."

python -m pytest .\r2_10_d3\test_d3_a3_source_acquisition.py .\r2_10_d3\test_d3_a3_zero_review_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python .\r2_10_d3\qa_d3_a3_zero_review.py --out .\r2_10_d3_a3_zero_review_qa_workstation.json
exit $LASTEXITCODE
