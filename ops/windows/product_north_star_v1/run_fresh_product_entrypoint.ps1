param(
    [string]$InputDir = "D:\I2A\product_ns_v1\fresh_inputs",
    [string]$OutputRoot = "D:\I2A\product_ns_v1\fresh_runs",
    [switch]$SkipSelfTest
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location $Repo
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) { throw "Pinned TripoSR Python missing: $Python" }
$BgPython = "D:\I2A\product_ns_v1\bgremove\venv\Scripts\python.exe"
$BgWorker = Join-Path $Repo "research\current\product_north_star_v1\src\background_remove_worker.py"
$BgModelHome = "D:\I2A\product_ns_v1\bgremove\models"
$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if (-not (Test-Path -LiteralPath $Blender)) { throw "Blender missing: $Blender" }
New-Item -ItemType Directory -Force -Path $InputDir | Out-Null
$Inputs = @(Get-ChildItem -LiteralPath $InputDir -File | Where-Object { $_.Extension.ToLowerInvariant() -in @(".png", ".jpg", ".jpeg") } | Sort-Object Name)
if ($Inputs.Count -lt 1 -or $Inputs.Count -gt 3) {
    Write-Host ""
    Write-Host "FRESH INPUT CONTRACT"
    Write-Host "Put 1 to 3 PNG/JPG/JPEG files here:"
    Write-Host "  $InputDir"
    Write-Host ""
    Write-Host "Current supported-image count: $($Inputs.Count)"
    throw "Fresh MVP entrypoint requires 1-3 image inputs."
}
Write-Host ""
Write-Host "=== IMAGE2ASSET PRODUCT NS V1 / FRESH ENTRYPOINT ==="
Write-Host "ARCH        : A-LITE INPUT PREP -> LOCAL TRIPOSR -> SMART MESH V0.1 -> E-LITE -> FINAL GLB"
Write-Host "INPUT DIR   : $InputDir"
Write-Host "OUTPUT ROOT : $OutputRoot"
Write-Host "INPUT COUNT : $($Inputs.Count)"
Write-Host "GIT HEAD    : $((& git rev-parse HEAD).Trim())"
Write-Host "BG RUNTIME  : $BgPython"
Write-Host "BG MODEL    : birefnet-general-lite"
foreach ($Input in $Inputs) { Write-Host "INPUT       : $($Input.FullName)" }
Write-Host ""

if (-not $SkipSelfTest) {
    & $Python -m py_compile "research/current/product_north_star_v1/src/product_entrypoint_lib.py" "research/current/product_north_star_v1/src/run_product_entrypoint.py" "research/current/product_north_star_v1/src/background_remove_worker.py" "research/current/product_north_star_v1/src/mvp_m2_lib.py"
    if ($LASTEXITCODE -ne 0) { throw "Fresh product entrypoint syntax check failed." }

    & $Python "research/current/product_north_star_v1/src/test_product_entrypoint.py"
    if ($LASTEXITCODE -ne 0) { throw "Fresh product entrypoint local tests failed." }
} else {
    Write-Host "SELF TEST   : SKIPPED (web shell pre-qualified package)"
}

& $Python "research/current/product_north_star_v1/src/run_product_entrypoint.py" "--input-dir" $InputDir "--output-root" $OutputRoot "--blender" $Blender "--background-python" $BgPython "--background-worker" $BgWorker "--background-model-home" $BgModelHome "--background-model" "birefnet-general-lite"
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "If an opaque/JPEG input failed because the background runtime is missing, run:"
    Write-Host "  powershell -NoProfile -ExecutionPolicy Bypass -File .\ops\windows\product_north_star_v1\setup_background_removal.ps1"
    throw "Fresh product entrypoint failed with exit code $LASTEXITCODE"
}

$Summary = Join-Path $OutputRoot "product_entrypoint_summary.json"
if (-not (Test-Path -LiteralPath $Summary)) { throw "Primary artifact missing: $Summary" }
$Sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $Summary).Hash.ToLowerInvariant()
Write-Host ""
Write-Host "=== RETURN TO CHATGPT ==="
Write-Host "PRIMARY ARTIFACT : $Summary"
Write-Host "SHA256           : $Sha"
Write-Host "UPLOAD THIS FILE : $Summary"
Write-Host ""