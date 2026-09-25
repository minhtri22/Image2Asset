param(
    [int]$Port = 8765,
    [string]$JobsRoot = "D:\I2A\product_ns_v1\web_jobs"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$Python = "D:\I2A\product_ns_v1\web\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Web runtime missing. Run .\ops\windows\product_north_star_v1\setup_product_web_ui.ps1 first."
}
$ModelViewer = Join-Path $Repo "product_ui\static\vendor\model-viewer.min.js"
if (-not (Test-Path -LiteralPath $ModelViewer)) {
    throw "Local model-viewer bundle missing. Run setup_product_web_ui.ps1 first."
}
$AppDir = Join-Path $Repo "research\current\product_north_star_v1\src"
$env:I2A_PRODUCT_WEB_JOBS = $JobsRoot
New-Item -ItemType Directory -Force -Path $JobsRoot | Out-Null
$Url = "http://127.0.0.1:$Port"
Write-Host ""
Write-Host "=== IMAGE2ASSET INTERACTIVE LOCAL MVP ==="
Write-Host "URL       : $Url"
Write-Host "JOBS ROOT : $JobsRoot"
Write-Host "QUEUE     : single local pipeline job at a time"
Write-Host "STOP      : Ctrl+C"
Write-Host ""
Start-Process $Url
& $Python -m uvicorn product_web_api:app --app-dir $AppDir --host 127.0.0.1 --port $Port
if ($LASTEXITCODE -ne 0) { throw "Image2Asset web UI stopped with exit code $LASTEXITCODE" }
