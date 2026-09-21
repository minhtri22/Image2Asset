param(
  [string]$DatasetRoot = "D:\\I2A\\r2-ycb"
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RepoRoot

Write-Host "=== R2.10-D3-A3.2 fresh non-holdout availability audit ==="
Write-Host "NETWORK PROBE ONLY - no image download/inspection, no labels, holdout sealed."

python -m pytest .\\r2_10_d3\\test_d3_a3_fresh_cohort_availability.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python .\\r2_10_d3\\audit_d3_a3_fresh_cohort_availability.py `
  --dataset-root $DatasetRoot `
  --out .\\r2_10_d3_a3_availability_audit.json
exit $LASTEXITCODE
