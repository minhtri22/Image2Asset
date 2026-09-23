param(
  [Parameter(Mandatory=$true)][string]$D3A2RenderResult,
  [Parameter(Mandatory=$true)][string]$D3A2Control,
  [string]$Authorization = "",
  [string]$D3A2Manifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json",
  [string]$D3A2SourceRoot = "D:\I2A\r2-ycb\fresh_dev100_r2_10",
  [string]$D3A2RenderRoot = "D:\I2A\r2_10_d2_neutral_renders",
  [string]$D3A3Manifest = "D:\I2A\r2_10_d3_a3_m1\manifest.json",
  [string]$D3A3SourceRoot = "D:\I2A\r2_10_d3_a3_m1",
  [string]$D3A3RenderInventory = "D:\I2A\r2_10_d3_a3_m3_final\m3_canonical_render_inventory.json",
  [string]$D3A3RenderRoot = "D:\I2A\r2_10_d3_a3_m3_neutral_renders",
  [string]$D3A3Control = "D:\I2A\r2_10_d3_a3_d3b\d3_a3_candidate_joint_scores.csv",
  [string]$DinoModelDir = "D:\I2A\models\dino-vitb16-f010b059",
  [string]$XFeatRoot = "D:\I2A\models\xfeat-e92685f",
  [string]$OutRoot = "D:\I2A\r2_10_d3_b2_spent"
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
if ([string]::IsNullOrWhiteSpace($Authorization)) {
  $Authorization = Join-Path $RepoRoot "governance\contracts\r2_10_d3_b2_phase_s_execution_authorization.json"
}
$Executor = Join-Path $RepoRoot "research\current\r2_10_d3_a3\src\run_d3_b2_phase_s.py"
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Authorization)) { throw "Phase-S authorization missing: $Authorization" }
if (-not (Test-Path -LiteralPath $Executor)) { throw "Phase-S executor missing: $Executor" }
if (-not (Test-Path -LiteralPath $Python)) { throw "Pinned Python missing: $Python" }
$auth = Get-Content -Raw -LiteralPath $Authorization | ConvertFrom-Json
if ($auth.stage -ne "R2.10-D3-B2-PHASE-S-AUTHORIZATION") { throw "Authorization stage mismatch" }
if ($auth.authorized -ne $true) { throw "Phase-S authorization is inactive; STOP before scientific corpus access" }
if ($auth.authorization_token -ne "R2.10-D3-B2-S-85246348") { throw "Authorization token mismatch" }
if ($auth.spent_labels_authorized -ne $false -or $auth.private_mapping_authorized -ne $false) { throw "Label/mapping boundary is open" }
if ($auth.holdout100 -ne "SEALED") { throw "holdout100 boundary drift" }
$executorBlob = (& git -C $RepoRoot hash-object $Executor).Trim()
$launcherBlob = (& git -C $RepoRoot hash-object $MyInvocation.MyCommand.Path).Trim()
if ($executorBlob -ne $auth.executor_blob) { throw "Executor blob drift: $executorBlob" }
if ($launcherBlob -ne $auth.launcher_blob) { throw "Launcher blob drift: $launcherBlob" }
Write-Host "=== D3-B2 Phase-S label-free spent-development execution ==="
Write-Host "authorization token:" $auth.authorization_token
Write-Host "executor blob:" $executorBlob
Write-Host "launcher blob:" $launcherBlob
Write-Host "labels/mapping remain CLOSED; holdout100 SEALED"
& $Python $Executor `
  --repo-root $RepoRoot `
  --authorization $Authorization `
  --launcher-path $MyInvocation.MyCommand.Path `
  --d3a2-manifest $D3A2Manifest `
  --d3a2-source-root $D3A2SourceRoot `
  --d3a2-render-result $D3A2RenderResult `
  --d3a2-render-root $D3A2RenderRoot `
  --d3a3-manifest $D3A3Manifest `
  --d3a3-source-root $D3A3SourceRoot `
  --d3a3-render-inventory $D3A3RenderInventory `
  --d3a3-render-root $D3A3RenderRoot `
  --d3a2-control $D3A2Control `
  --d3a3-control $D3A3Control `
  --dino-model-dir $DinoModelDir `
  --xfeat-root $XFeatRoot `
  --out-root $OutRoot
exit $LASTEXITCODE
