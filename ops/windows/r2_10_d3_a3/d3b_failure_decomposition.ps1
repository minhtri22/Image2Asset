param(
    [string]$OutRoot = "D:\I2A\r2_10_d3_a3_d3b",
    [string]$PrivateMapping = "D:\I2A\r2_10_d3_a3_review_package\private\private_mapping.json"
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repo root." }
Set-Location $RepoRoot

$Runner = "research/current/r2_10_d3_a3/src/run_d3_a3_d3b_failure_decomposition.py"
$D3BResult = Join-Path $OutRoot "d3_b_discrimination_result.json"
$ScoreCsv = Join-Path $OutRoot "d3_a3_candidate_joint_scores.csv"
$Labels = "evidence/r2_10/d3/a3/d3_a3_primary_review_labels.csv"

Write-Host "=== R2.10-D3-A3 D3-B FAILURE DECOMPOSITION ==="
Write-Host "READ-ONLY/ANALYTIC ONLY: reuse frozen score plane + frozen labels; no rescoring, tuning, threshold/risk, or holdout."

python $Runner --d3b-result $D3BResult --score-csv $ScoreCsv --private-mapping $PrivateMapping --labels $Labels --out (Join-Path $OutRoot "d3_b_failure_decomposition.json")
if ($LASTEXITCODE -ne 0) { throw "D3-B failure decomposition stopped." }

$Result = Join-Path $OutRoot "d3_b_failure_decomposition.json"
$R = Get-Content -Raw -LiteralPath $Result | ConvertFrom-Json
Write-Host ""
Write-Host "=== D3-B FAILURE DECOMPOSITION COMPLETE ==="
Write-Host "joint_concordance         =" $R.components.joint_score.all_pairs.value
Write-Host "dino_concordance          =" $R.components.dino_rank.all_pairs.value
Write-Host "xfeat_concordance         =" $R.components.xfeat_rank.all_pairs.value
Write-Host "same_object_joint         =" $R.components.joint_score.same_object_pairs.value
Write-Host "cross_object_joint        =" $R.components.joint_score.cross_object_pairs.value
Write-Host "reverse_joint_diagnostic  =" $R.components.joint_score.reverse_orientation_diagnostic.value
Write-Host "result_sha256             =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $Result).Hash.ToLower())
Write-Host "threshold/risk/holdout    = CLOSED / SEALED"
Write-Host ""
Write-Host "STOP. This macro is explanatory only and cannot rescue the failed confirmatory candidate."
