param(
    [string]$Cases = "all",
    [string]$OutputRoot = "D:\I2A\product_ns_v1\mvp_m2"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location $Repo

$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Pinned Python runtime not found: $Python"
}

$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if (-not (Test-Path -LiteralPath $Blender)) {
    throw "Blender not found: $Blender"
}

Write-Host ""
Write-Host "=== IMAGE2ASSET PRODUCT NS V1 / MVP M2 ==="
Write-Host "MODE        : SMALL_SAMPLE_PRODUCT_SMOKE"
Write-Host "ARCH        : TRIPOSR + SMART_MESH_LITE + E-LITE"
Write-Host "CASES       : $Cases"
Write-Host "OUTPUT ROOT : $OutputRoot"
Write-Host "GIT HEAD    : $((& git rev-parse HEAD).Trim())"
Write-Host ""

& $Python -c "import sys, trimesh; print('python=', sys.version); print('trimesh=', trimesh.__version__); assert trimesh.__version__ == '4.0.5'"
if ($LASTEXITCODE -ne 0) {
    throw "MVP M2 runtime qualification failed."
}

& $Python -m py_compile "research/current/product_north_star_v1/src/mvp_m2_lib.py" "research/current/product_north_star_v1/src/run_mvp_m2.py" "research/current/product_north_star_v1/src/test_mvp_m2.py"
if ($LASTEXITCODE -ne 0) {
    throw "MVP M2 Python syntax check failed."
}

& $Python "research/current/product_north_star_v1/src/test_mvp_m2.py"
if ($LASTEXITCODE -ne 0) {
    throw "MVP M2 local tests failed."
}

$RunnerArgs = @(
    "research/current/product_north_star_v1/src/run_mvp_m2.py",
    "--cases", $Cases,
    "--output-root", $OutputRoot,
    "--blender", $Blender
)

& $Python @RunnerArgs
$Rc = $LASTEXITCODE
if ($Rc -ne 0) {
    throw "MVP M2 smoke failed with exit code $Rc"
}

$Summary = Join-Path $OutputRoot "mvp_m2_summary.json"
if (-not (Test-Path -LiteralPath $Summary)) {
    throw "Primary artifact missing: $Summary"
}

$Sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $Summary).Hash.ToLowerInvariant()

Write-Host ""
Write-Host "=== RETURN TO CHATGPT ==="
Write-Host "PRIMARY ARTIFACT : $Summary"
Write-Host "SHA256           : $Sha"
Write-Host "UPLOAD THIS FILE : $Summary"
Write-Host ""