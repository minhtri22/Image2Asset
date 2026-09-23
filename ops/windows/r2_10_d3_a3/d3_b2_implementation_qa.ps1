$ErrorActionPreference = "Stop"

$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
$Runner = Join-Path $Repo "research\current\r2_10_d3_a3\src\qa_d3_b2_implementation.py"
$OutDir = Join-Path $Repo "evidence\local\d3_b2_implementation_qa"
$Out = Join-Path $OutDir "implementation_qa.json"

if (-not (Test-Path $Python)) { throw "Pinned Python missing: $Python" }
if (-not (Test-Path $Runner)) { throw "QA runner missing: $Runner" }

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

& $Python $Runner --repo-root $Repo --out $Out
if ($LASTEXITCODE -ne 0) { throw "D3-B2 implementation QA failed" }

Write-Host ""
Write-Host "D3-B2 zero-science implementation QA completed."
Write-Host "Return:"
Write-Host $Out
Write-Host ""
Write-Host "STOP: no scientific feature extraction, scientific case scoring, spent labels, fresh validation, threshold/product-risk work, or holdout access is authorized."
