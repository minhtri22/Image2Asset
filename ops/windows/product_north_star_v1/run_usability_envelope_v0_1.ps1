param(
    [switch]$PreflightOnly
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location $Repo
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) { throw "Pinned product Python missing: $Python" }

$CharDir = "D:\I2A\product_ns_v1\usability_envelope_v0_1\character_inputs"
New-Item -ItemType Directory -Force $CharDir | Out-Null

Write-Host ""
Write-Host "=== PRODUCT_USABILITY_ENVELOPE_V0_1 ==="
Write-Host "PROJECT     : IMAGE2ASSET ONLY"
Write-Host "TARGET      : 10 cases = 7 historical objects + Boxer + 2 user characters"
Write-Host "CHAR INPUTS : $CharDir"
Write-Host "HOLDOUT100  : SEALED"
Write-Host "GIT HEAD    : $((& git rev-parse HEAD).Trim())"
Write-Host ""

$CharFiles = @(Get-ChildItem -LiteralPath $CharDir -File -Filter "*.png" | Sort-Object Name)
if ($CharFiles.Count -gt 0) {
    Write-Host "=== CHARACTER INPUT ALPHA CHECK ==="
    foreach ($F in $CharFiles) {
        & $Python -c "from PIL import Image; p=r'''$($F.FullName)'''; im=Image.open(p).convert('RGBA'); lo,hi=im.getchannel('A').getextrema(); print(f'{p} | alpha_min={lo} alpha_max={hi} | ' + ('READY' if lo < 255 else 'OPAQUE_NEEDS_CUTOUT'))"
    }
    Write-Host ""
}

& $Python -m py_compile "research/current/product_north_star_v1/src/run_usability_envelope_v0_1.py" "research/current/product_north_star_v1/src/summarize_usability_envelope_v0_1.py"
if ($LASTEXITCODE -ne 0) { throw "Envelope syntax check failed" }

$Args = @("research/current/product_north_star_v1/src/run_usability_envelope_v0_1.py")
if ($PreflightOnly) { $Args += "--preflight-only" }
& $Python @Args
if ($LASTEXITCODE -ne 0) { throw "Envelope run failed with exit code $LASTEXITCODE" }

Write-Host ""
Write-Host "=== RETURN ==="
Write-Host "SUMMARY : D:\I2A\product_ns_v1\usability_envelope_v0_1\PRODUCT_USABILITY_ENVELOPE_V0_1_SUMMARY.json"
Write-Host "UAT CSV : D:\I2A\product_ns_v1\usability_envelope_v0_1\PRODUCT_USABILITY_ENVELOPE_V0_1_UAT.csv"
Write-Host ""