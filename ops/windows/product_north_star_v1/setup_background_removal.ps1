param(
    [string]$Root = "D:\I2A\product_ns_v1\bgremove"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$BasePython = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $BasePython)) { throw "Base Python missing: $BasePython" }
$Venv = Join-Path $Root "venv"
$Python = Join-Path $Venv "Scripts\python.exe"
$Models = Join-Path $Root "models"
New-Item -ItemType Directory -Force -Path $Root | Out-Null
New-Item -ItemType Directory -Force -Path $Models | Out-Null

if (-not (Test-Path -LiteralPath $Python)) {
    Write-Host "Creating isolated A-lite background-removal environment..."
    & $BasePython -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
}

Write-Host "Installing pinned rembg CPU runtime..."
& $Python -m pip install --disable-pip-version-check --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }
& $Python -m pip install --disable-pip-version-check "rembg[cpu]==2.0.85"
if ($LASTEXITCODE -ne 0) { throw "rembg installation failed" }

$env:U2NET_HOME = $Models
Write-Host "Preloading birefnet-general-lite model..."
& $Python -c "import importlib.metadata; from rembg import new_session; new_session('birefnet-general-lite'); print('rembg='+importlib.metadata.version('rembg')); print('model=birefnet-general-lite'); print('A_LITE_BGREMOVE_READY')"
if ($LASTEXITCODE -ne 0) { throw "background model preload failed" }

Write-Host ""
Write-Host "=== A-LITE BACKGROUND REMOVAL READY ==="
Write-Host "PYTHON : $Python"
Write-Host "MODELS : $Models"
Write-Host "MODEL  : birefnet-general-lite"
Write-Host ""
