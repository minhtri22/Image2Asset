[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$Sf3dRoot = "D:\I2A\product_ns_v1\sf3d",
    [string]$OutputRoot = "D:\I2A\product_ns_v1\qh1_sf3d_cpu_smoke",
    [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\..\.."))
} else {
    $RepoRoot = [IO.Path]::GetFullPath($RepoRoot)
}

$ExpectedBranch = "research/product-north-star-v1"
$Lock = Join-Path $RepoRoot "research\current\product_north_star_v1\QH1_SF3D_CPU_SMOKE_LOCK.json"
$SetupEvidence = Join-Path $RepoRoot "evidence\product_north_star_v1\qh1_sf3d_cpu_smoke_setup.json"
$Runner = Join-Path $RepoRoot "research\current\product_north_star_v1\qh1_sf3d_cpu_smoke.py"
$Renderer = Join-Path $RepoRoot "research\archive\r2_4_b\blender\render_neutral_multiview.py"

$lockObj = Get-Content -LiteralPath $Lock -Raw | ConvertFrom-Json
if ($lockObj.status -ne "STATIC_PACKAGE_REVIEW_PASS_EXECUTION_AUTHORIZED") { throw "Smoke package not authorized." }
if (-not $lockObj.authorization.generation_authorized) { throw "Generation is not authorized." }
if ($lockObj.boundaries.exact_case_count -ne 6) { throw "Exact-six boundary drift." }
if ($lockObj.boundaries.holdout100 -ne "SEALED") { throw "Holdout boundary drift." }

$branch = ((& git -C $RepoRoot rev-parse --abbrev-ref HEAD) | Out-String).Trim()
if ($branch -ne $ExpectedBranch) { throw "Wrong branch: $branch" }

if (-not (Test-Path -LiteralPath $SetupEvidence -PathType Leaf)) { throw "Setup PASS evidence missing. Run qh1_sf3d_cpu_smoke_setup.ps1 first." }
$setup = Get-Content -LiteralPath $SetupEvidence -Raw | ConvertFrom-Json
if ($setup.verdict -ne "QH1_SF3D_CPU_SMOKE_SETUP_PASS") { throw "Setup evidence is not PASS." }
if ($setup.generation_attempted -ne $false) { throw "Setup boundary mismatch." }
if ([string]$lockObj.candidate.remesh_option -ne "none") { throw "QH1 compatibility shim is valid only for remesh=none." }

$meshPy = Join-Path $Sf3dRoot "repo\sf3d\models\mesh.py"
if (-not (Test-Path -LiteralPath $meshPy -PathType Leaf)) { throw "Patched SF3D mesh.py missing." }
$meshSha = (Get-FileHash -LiteralPath $meshPy -Algorithm SHA256).Hash.ToLowerInvariant()
if ($meshSha -ne [string]$setup.runtime_import_shim.patched_sha256) { throw "SF3D mesh.py compatibility-shim SHA256 drift since setup." }
if ([bool]$setup.runtime_import_shim.gpytoolbox_installed) { throw "Setup evidence unexpectedly reports gpytoolbox installed." }

$python = Join-Path $Sf3dRoot "venv\Scripts\python.exe"
$sfRepo = Join-Path $Sf3dRoot "repo"
$modelDir = Join-Path $Sf3dRoot ("models\stable-fast-3d-" + $lockObj.candidate.model_revision)
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw "SF3D venv Python missing." }
if (-not (Test-Path -LiteralPath $Blender -PathType Leaf)) { throw "Blender 5.2 missing: $Blender" }

if (Test-Path -LiteralPath $OutputRoot) {
    $existing = @(Get-ChildItem -LiteralPath $OutputRoot -Force -ErrorAction SilentlyContinue)
    if ($existing.Count -gt 0) { throw "Smoke output root is not empty; no automatic retry/overwrite allowed: $OutputRoot" }
}

$env:SF3D_USE_CPU = "1"
$env:CUDA_VISIBLE_DEVICES = ""
$env:U2NET_HOME = Join-Path $Sf3dRoot "models\rembg\u2net"
$rembgModel = Join-Path $env:U2NET_HOME "u2net.onnx"
if (-not (Test-Path -LiteralPath $rembgModel -PathType Leaf)) { throw "Locked rembg u2net model missing; rerun setup." }
$rembgMd5 = (Get-FileHash -LiteralPath $rembgModel -Algorithm MD5).Hash.ToLowerInvariant()
if ($rembgMd5 -ne [string]$lockObj.candidate.preprocessing.rembg_model_md5) { throw "Locked rembg u2net MD5 drift: $rembgMd5" }
$rembgSha256 = (Get-FileHash -LiteralPath $rembgModel -Algorithm SHA256).Hash.ToLowerInvariant()
if ($rembgSha256 -ne [string]$setup.rembg.model_sha256) { throw "rembg u2net SHA256 drift since setup." }

Write-Host "=== QH1 SF3D CPU EXACT-SIX QUALITY SMOKE ==="
Write-Host "Device: CPU"
Write-Host "Cases: 6 exact"
Write-Host "Holdout100: SEALED"
Write-Host "Automatic retry: false"

& $python $Runner generate --lock $Lock --output-root $OutputRoot --sf3d-repo $sfRepo --model-dir $modelDir
if ($LASTEXITCODE -ne 0) { throw "SF3D generation harness failed before completing the exact-six attempt." }

$renderManifest = Join-Path $OutputRoot "meta\render_manifest.json"
$renders = Join-Path $OutputRoot "renders"
$manifestRows = @(Get-Content -LiteralPath $renderManifest -Raw | ConvertFrom-Json)
if ($manifestRows.Count -gt 0) {
    & $Blender --background --python $Renderer -- --manifest $renderManifest --out-dir $renders
    if ($LASTEXITCODE -ne 0) { throw "Neutral render materialization failed." }
}

& $python $Runner package --lock $Lock --output-root $OutputRoot
if ($LASTEXITCODE -ne 0) { throw "Review package materialization failed." }

$gen = Get-Content -LiteralPath (Join-Path $OutputRoot "meta\generation_result.json") -Raw | ConvertFrom-Json
$pkg = Get-Content -LiteralPath (Join-Path $OutputRoot "meta\review_package_result.json") -Raw | ConvertFrom-Json

Write-Host ""
Write-Host "QH1_SF3D_CPU_SMOKE_COMPLETE"
Write-Host ("SUCCESS_COUNT={0}" -f $gen.success_count)
Write-Host ("FAILED_COUNT={0}" -f $gen.failed_count)
Write-Host ("REVIEW_ZIP={0}" -f $pkg.review_zip)
Write-Host ("REVIEW_ZIP_SHA256={0}" -f $pkg.review_zip_sha256)
Write-Host "STOP: do not open QH2/QH3/QH4. Review the exact-six quality evidence first."
