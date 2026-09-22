$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location $Repo

$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Pinned Python runtime not found: $Python"
}

$ExpectedBlobs = [ordered]@{
    "governance/docs/R2_10_D3_N2_P1_MSP_EXACT_SPECIFICATION.md" = "da4f1131df91d99195390ae71a69a6f72bee0182"
    "governance/contracts/r2_10_d3_n2_p1_msp_spec.json" = "d9141be23d850a705b1fdfbbbcbd3987ec85aa37"
    "governance/docs/R2_10_D3_N2_P1_MSP_ZERO_SCIENCE_QA.md" = "744a14be5e3e3ca7b78ab258fcc6a5e091029b8b"
    "research/current/r2_10_d3_a3/src/d3_n2_p1_msp.py" = "3c8c2819281ef43c74319812bc3fd8e2eb230fdc"
    "research/current/r2_10_d3_a3/src/test_d3_n2_p1_msp.py" = "ea3101709b2c0d8cbaf03581b09384381f34c199"
    "research/current/r2_10_d3_a3/src/qa_d3_n2_p1_msp_implementation.py" = "4b87103ef6536bff69993bc8daa0002ffef1f00f"
    "research/current/r2_10_d3_a3/src/run_d3_n2_p1_static_tests.py" = "7bdbf870bf7a824721d7f3c3b066a9c61846fed0"
}

foreach ($entry in $ExpectedBlobs.GetEnumerator()) {
    $actual = (& git hash-object -- $entry.Key).Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "git hash-object failed for $($entry.Key)"
    }
    if ($actual -ne $entry.Value) {
        throw "Blob mismatch for $($entry.Key): expected $($entry.Value), got $actual"
    }
}

& $Python -c "import sys, trimesh; print('python=', sys.version); print('trimesh=', trimesh.__version__); assert sys.version_info[:3] == (3,12,10); assert trimesh.__version__ == '4.0.5'"
if ($LASTEXITCODE -ne 0) {
    throw "Pinned zero-science runtime qualification failed."
}

$OutputRoot = Join-Path $Repo "evidence\local\d3_n2_p1_implementation_qa"
New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null

$StaticOut = Join-Path $OutputRoot "static_tests.json"
$QaOut = Join-Path $OutputRoot "implementation_qa.json"
$SyntheticOut = Join-Path $OutputRoot "synthetic_suite.json"

& $Python "research/current/r2_10_d3_a3/src/run_d3_n2_p1_static_tests.py" --output $StaticOut
if ($LASTEXITCODE -ne 0) {
    throw "D3-N2-P1 static tests failed. STOP before any spent GLB."
}

& $Python "research/current/r2_10_d3_a3/src/qa_d3_n2_p1_msp_implementation.py" --output $QaOut
if ($LASTEXITCODE -ne 0) {
    throw "D3-N2-P1 implementation QA failed. STOP before any spent GLB."
}

& $Python "research/current/r2_10_d3_a3/src/d3_n2_p1_msp.py" --synthetic-only --output $SyntheticOut
if ($LASTEXITCODE -ne 0) {
    throw "D3-N2-P1 synthetic falsification failed. STOP before any spent GLB."
}

Write-Host ""
Write-Host "D3-N2-P1 zero-science implementation QA completed."
Write-Host "Return these files to ChatGPT:"
Write-Host $StaticOut
Write-Host $QaOut
Write-Host $SyntheticOut
Write-Host ""
Write-Host "STOP: no D3-A2/D3-A3 GLB, labels, fresh validation, thresholds, product-risk, or holdout were opened."
