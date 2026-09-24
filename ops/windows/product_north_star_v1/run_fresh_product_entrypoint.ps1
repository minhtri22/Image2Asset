param(
    [string]$InputDir = "D:\I2A\product_ns_v1\fresh_inputs",
    [string]$OutputRoot = "D:\I2A\product_ns_v1\fresh_runs"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location $Repo
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) { throw "Pinned TripoSR Python missing: $Python" }
$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if (-not (Test-Path -LiteralPath $Blender)) { throw "Blender missing: $Blender" }
New-Item -ItemType Directory -Force -Path $InputDir | Out-Null
$Inputs = @(Get-ChildItem -LiteralPath $InputDir -File -Filter "*.png" | Sort-Object Name)
if ($Inputs.Count -lt 1 -or $Inputs.Count -gt 2) {
    Write-Host ""
    Write-Host "FRESH INPUT CONTRACT"
    Write-Host "Put exactly 1 or 2 transparent-background PNG/RGBA files here:"
    Write-Host "  $InputDir"
    Write-Host ""
    Write-Host "Current PNG count: $($Inputs.Count)"
    throw "Fresh MVP entrypoint requires exactly 1-2 PNG inputs."
}
Write-Host ""
Write-Host "=== IMAGE2ASSET PRODUCT NS V1 / FRESH ENTRYPOINT ==="
Write-Host "ARCH        : LOCAL TRIPOSR -> SMART MESH V0.1 -> E-LITE -> FINAL GLB"
Write-Host "INPUT DIR   : $InputDir"
Write-Host "OUTPUT ROOT : $OutputRoot"
Write-Host "INPUT COUNT : $($Inputs.Count)"
Write-Host "GIT HEAD    : $((& git rev-parse HEAD).Trim())"
foreach ($Input in $Inputs) { Write-Host "INPUT       : $($Input.FullName)" }
Write-Host ""

& $Python -m py_compile "research/current/product_north_star_v1/src/product_entrypoint_lib.py" "research/current/product_north_star_v1/src/run_product_entrypoint.py" "research/current/product_north_star_v1/src/mvp_m2_lib.py"
if ($LASTEXITCODE -ne 0) { throw "Fresh product entrypoint syntax check failed." }

& $Python "research/current/product_north_star_v1/src/test_product_entrypoint.py"
if ($LASTEXITCODE -ne 0) { throw "Fresh product entrypoint local tests failed." }

& $Python "research/current/product_north_star_v1/src/run_product_entrypoint.py" "--input-dir" $InputDir "--output-root" $OutputRoot "--blender" $Blender
if ($LASTEXITCODE -ne 0) { throw "Fresh product entrypoint failed with exit code $LASTEXITCODE" }

$Summary = Join-Path $OutputRoot "product_entrypoint_summary.json"
if (-not (Test-Path -LiteralPath $Summary)) { throw "Primary artifact missing: $Summary" }
$Sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $Summary).Hash.ToLowerInvariant()
Write-Host ""
Write-Host "=== RETURN TO CHATGPT ==="
Write-Host "PRIMARY ARTIFACT : $Summary"
Write-Host "SHA256           : $Sha"
Write-Host "UPLOAD THIS FILE : $Summary"
Write-Host ""
