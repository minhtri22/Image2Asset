param(
    [string]$Root = "D:\I2A\product_ns_v1\web"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$BasePython = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $BasePython)) { throw "Base Python missing: $BasePython" }
$Venv = Join-Path $Root "venv"
$Python = Join-Path $Venv "Scripts\python.exe"
$Vendor = Join-Path $Repo "product_ui\static\vendor"
$ModelViewer = Join-Path $Vendor "model-viewer.min.js"
$BgPython = "D:\I2A\product_ns_v1\bgremove\venv\Scripts\python.exe"
$BgSetup = Join-Path $Repo "ops\windows\product_north_star_v1\setup_background_removal.ps1"
New-Item -ItemType Directory -Force -Path $Root | Out-Null
New-Item -ItemType Directory -Force -Path $Vendor | Out-Null

if (-not (Test-Path -LiteralPath $Python)) {
    Write-Host "Creating isolated web environment..."
    & $BasePython -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "web venv creation failed" }
}

if (-not (Test-Path -LiteralPath $BgPython)) {
    Write-Host "A-lite runtime is missing; bootstrapping local background removal..."
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $BgSetup
    if ($LASTEXITCODE -ne 0) { throw "A-lite setup failed" }
}

Write-Host "Installing pinned web dependencies..."
& $Python -m pip install --disable-pip-version-check "fastapi==0.141.1" "uvicorn==0.54.0" "python-multipart==0.0.32"
if ($LASTEXITCODE -ne 0) { throw "web dependency installation failed" }

if (-not (Test-Path -LiteralPath $ModelViewer) -or (Get-Item -LiteralPath $ModelViewer).Length -lt 100000) {
    Write-Host "Downloading pinned model-viewer 4.3.1 browser bundle..."
    Invoke-WebRequest -UseBasicParsing -Uri "https://ajax.googleapis.com/ajax/libs/model-viewer/4.3.1/model-viewer.min.js" -OutFile $ModelViewer
}
if ((Get-Item -LiteralPath $ModelViewer).Length -lt 100000) { throw "model-viewer bundle looks incomplete" }

$Src = Join-Path $Repo "research\current\product_north_star_v1\src"
& $BasePython -m py_compile (Join-Path $Src "product_web_runner.py") (Join-Path $Src "product_web_api.py")
if ($LASTEXITCODE -ne 0) { throw "web source compile failed" }
& $BasePython (Join-Path $Src "test_product_web_runner.py")
if ($LASTEXITCODE -ne 0) { throw "web runner tests failed" }
& $Python -c "import fastapi,uvicorn,multipart; print('WEB_RUNTIME_IMPORT_PASS')"
if ($LASTEXITCODE -ne 0) { throw "web runtime import failed" }

Write-Host ""
Write-Host "=== IMAGE2ASSET WEB SHELL READY ==="
Write-Host "PYTHON       : $Python"
Write-Host "MODEL VIEWER : $ModelViewer"
Write-Host "NEXT         : .\ops\windows\product_north_star_v1\run_product_web_ui.ps1"
Write-Host ""