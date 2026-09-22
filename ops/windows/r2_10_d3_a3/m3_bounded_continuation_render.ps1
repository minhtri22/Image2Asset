param(
    [string]$MetaRoot = "D:\I2A\r2_10_d3_a3_m3",
    [string]$CanonicalRoot = "D:\I2A\r2_10_d3_a3_m3_neutral_renders",
    [string]$TempRoot = "D:\I2A\r2_10_d3_a3_m3_continuation_temp",
    [string]$ContinuationMetaRoot = "D:\I2A\r2_10_d3_a3_m3_continuation",
    [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot

$AuthorizationPath = "governance/contracts/r2_10_d3_a3_m3_continuation_execution_authorization.json"
$RunnerPath = "research/current/r2_10_d3_a3/src/run_d3_a3_m3_bounded_continuation.py"
$TestPath = "research/current/r2_10_d3_a3/src/test_d3_a3_m3_bounded_continuation.py"
$RendererPath = "research/archive/r2_4_b/blender/render_neutral_multiview.py"
$PlanPath = Join-Path $MetaRoot "continuation_plan.json"
$PartialInventory = Join-Path $MetaRoot "partial_render_inventory.json"
$SourceManifest = Join-Path $MetaRoot "render_manifest.json"
$ExpectedToken = "R2.10-D3-A3-M3-F2-9a7b18fb"

Write-Host "=== R2.10-D3-A3-M3-F2 bounded continuation render ==="
Write-Host "TEMP-ROOT RENDER ONLY - canonical render root is read-only; no admission, scoring, review, D3-B, or holdout access."

$branch = (& git branch --show-current).Trim()
if ($branch -ne "main") { throw "Expected branch main, found $branch" }
& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist." }

$Auth = Get-Content -Raw -LiteralPath $AuthorizationPath | ConvertFrom-Json
if ($Auth.status -ne "AUTHORIZED_BOUNDED_CONTINUATION_RENDER_ONLY") { throw "F2 authorization inactive." }
if ($Auth.authorization_token -ne $ExpectedToken) { throw "Authorization token mismatch." }
if ($Auth.authorized -ne $true -or $Auth.rendering_authorized -ne $true) { throw "F2 rendering not authorized." }
if ($Auth.canonical_admission_authorized -ne $false) { throw "Canonical admission must remain closed." }
if ($Auth.holdout100 -ne "SEALED") { throw "Holdout state mismatch." }

foreach ($binding in $Auth.bindings.PSObject.Properties) {
    $path=[string]$binding.Name; $expected=[string]$binding.Value
    if (-not (Test-Path -LiteralPath $path)) { throw "Bound file missing: $path" }
    $actual=(& git hash-object -- $path).Trim()
    if ($actual -ne $expected) { throw "Bound blob drift: $path" }
}

$SelfBlob = (& git hash-object -- $MyInvocation.MyCommand.Path).Trim()
if ($SelfBlob -ne [string]$Auth.launcher_git_blob_sha) { throw "Launcher blob drift." }

python -m pytest $TestPath -q
if ($LASTEXITCODE -ne 0) { throw "F2 execution tests failed." }

python $RunnerPath `
    --authorization $AuthorizationPath `
    --plan $PlanPath `
    --partial-inventory $PartialInventory `
    --source-manifest $SourceManifest `
    --canonical-root $CanonicalRoot `
    --renderer $RendererPath `
    --blender $Blender `
    --temp-root $TempRoot `
    --meta-root $ContinuationMetaRoot
$rc=$LASTEXITCODE

$ResultPath = Join-Path $ContinuationMetaRoot "continuation_render_result.json"
if (Test-Path -LiteralPath $ResultPath) {
  Write-Host "Result:" $ResultPath
  Write-Host "Result SHA256:" ((Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower())
}
if ($rc -ne 0) {
  Write-Host ""; Write-Host "M3-F2 BOUNDED CONTINUATION STOPPED / FAIL."
  Write-Host "Do NOT rerun. Preserve canonical/temp/meta roots for adjudication."
  exit $rc
}

$R=Get-Content -Raw -LiteralPath $ResultPath | ConvertFrom-Json
Write-Host ""
Write-Host "=== D3-A3-M3-F2 BOUNDED CONTINUATION RENDER PASS ==="
Write-Host "result_path             =" $ResultPath
Write-Host "result_sha256           =" ((Get-FileHash -Algorithm SHA256 -LiteralPath $ResultPath).Hash.ToLower())
Write-Host "temp_render_set_sha256  =" $R.temp_render_set_sha256
Write-Host "case_count              =" $R.case_count
Write-Host "png_count               =" $R.png_count
Write-Host "boundary_overlap_match  =" $R.boundary_overlap_match
Write-Host "canonical_mutated       =" $R.canonical_files_mutated
Write-Host "canonical_admission     =" $R.canonical_admission_performed
Write-Host "holdout100              = SEALED"
Write-Host ""
Write-Host "STOP HERE."
Write-Host "Do not copy temp renders into canonical root. Independent F2 integrity/admission audit is required."