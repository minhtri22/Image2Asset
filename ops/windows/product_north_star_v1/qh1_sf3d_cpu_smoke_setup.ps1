[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$Sf3dRoot = "D:\I2A\product_ns_v1\sf3d"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ExpectedBranch = "research/product-north-star-v1"
$SourceRepo = "https://github.com/Stability-AI/stable-fast-3d"
$SourceCommit = "ff21fc491b4dc5314bf6734c7c0dabd86b5f5bb2"
$LockRelative = "research\current\product_north_star_v1\QH1_SF3D_CPU_SMOKE_LOCK.json"
$SetupEvidenceRelative = "evidence\product_north_star_v1\qh1_sf3d_cpu_smoke_setup.json"

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\..\.."))
} else {
    $RepoRoot = [IO.Path]::GetFullPath($RepoRoot)
}

$lockPath = Join-Path $RepoRoot $LockRelative
$lock = Get-Content -LiteralPath $lockPath -Raw | ConvertFrom-Json
if ($lock.status -ne "STATIC_PACKAGE_REVIEW_PASS_EXECUTION_AUTHORIZED") { throw "Smoke lock not authorized." }
if (-not $lock.authorization.setup_authorized) { throw "Setup not authorized." }
if ($lock.boundaries.exact_case_count -ne 6) { throw "Smoke lock case count drift." }

$branch = ((& git -C $RepoRoot rev-parse --abbrev-ref HEAD) | Out-String).Trim()
if ($branch -ne $ExpectedBranch) { throw "Wrong branch: $branch" }

$sfRepo = Join-Path $Sf3dRoot "repo"
$venv = Join-Path $Sf3dRoot "venv"
$modelDir = Join-Path $Sf3dRoot ("models\stable-fast-3d-" + $lock.candidate.model_revision)
$metaDir = Join-Path $Sf3dRoot "meta"
New-Item -ItemType Directory -Path $Sf3dRoot,$metaDir,(Split-Path -Parent $modelDir) -Force | Out-Null

if (-not (Test-Path -LiteralPath $sfRepo)) {
    & git clone --no-checkout $SourceRepo $sfRepo
    if ($LASTEXITCODE -ne 0) { throw "git clone failed" }
}
& git -C $sfRepo fetch origin $SourceCommit --depth=1
if ($LASTEXITCODE -ne 0) { throw "git fetch pinned commit failed" }
& git -C $sfRepo checkout --detach $SourceCommit
if ($LASTEXITCODE -ne 0) { throw "git checkout pinned commit failed" }
$actualCommit = ((& git -C $sfRepo rev-parse HEAD) | Out-String).Trim()
if ($actualCommit -ne $SourceCommit) { throw "SF3D source commit mismatch: $actualCommit" }

if (-not (Test-Path -LiteralPath (Join-Path $venv "Scripts\python.exe"))) {
    $bootstrap = $null
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($null -ne $py) {
        & $py.Source -3.12 -c "import sys; assert sys.version_info[:2] == (3,12)" 2>$null
        if ($LASTEXITCODE -eq 0) { $bootstrap = @($py.Source, "-3.12") }
    }
    if ($null -eq $bootstrap) {
        $preserved = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
        if (-not (Test-Path -LiteralPath $preserved)) { throw "Python 3.12 bootstrap not found." }
        $v = ((& $preserved -c "import sys; print('.'.join(map(str,sys.version_info[:3])))") | Out-String).Trim()
        if (-not $v.StartsWith("3.12.")) { throw "Preserved bootstrap is not Python 3.12: $v" }
        $bootstrap = @($preserved)
    }
    if ($bootstrap.Count -eq 2) {
        & $bootstrap[0] $bootstrap[1] -m venv $venv
    } else {
        & $bootstrap[0] -m venv $venv
    }
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
}

$python = Join-Path $venv "Scripts\python.exe"
$pip = @($python, "-m", "pip")

& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }
& $python -m pip install "setuptools==69.5.1" wheel
if ($LASTEXITCODE -ne 0) { throw "setuptools/wheel install failed" }
$torchInstallSource = "PYTORCH_CPU_INDEX"
$torchInstallPrimary = $true
& $python -m pip install --retries 2 --timeout 30 "torch==2.4.0" "torchvision==0.19.0" --index-url "https://download.pytorch.org/whl/cpu"
if ($LASTEXITCODE -ne 0) {
    Write-Host "PyTorch CPU index unavailable; trying exact-version PyPI Windows wheel fallback." -ForegroundColor Yellow
    $torchInstallPrimary = $false
    $torchInstallSource = "PYPI_WINDOWS_WHEEL_FALLBACK"
    & $python -m pip install --retries 2 --timeout 30 "torch==2.4.0" "torchvision==0.19.0" --index-url "https://pypi.org/simple"
    if ($LASTEXITCODE -ne 0) { throw "CPU PyTorch install failed on both official CPU index and PyPI Windows-wheel fallback" }
}

$cpuReq = Join-Path $sfRepo ".qh1_requirements_cpu.txt"
$req = Get-Content -LiteralPath (Join-Path $sfRepo "requirements.txt")
$req = $req | ForEach-Object {
    if ($_ -match '^rembg\[gpu\]==2\.0\.57;') { 'rembg==2.0.57' } else { $_ }
}
$req | Set-Content -LiteralPath $cpuReq -Encoding UTF8
Push-Location $sfRepo
try {
    # Keep the adapted requirements file inside the pinned source root so the
    # upstream relative entries ./texture_baker/ and ./uv_unwrapper/ resolve
    # against the exact checked-out source tree.
    & $python -m pip install -r $cpuReq
    if ($LASTEXITCODE -ne 0) { throw "SF3D requirements install failed" }
} finally {
    Pop-Location
    Remove-Item -LiteralPath $cpuReq -Force -ErrorAction SilentlyContinue
}

$rembgHome = Join-Path $Sf3dRoot "models\rembg\u2net"
New-Item -ItemType Directory -Path $rembgHome -Force | Out-Null
$env:U2NET_HOME = $rembgHome
$rembgModel = Join-Path $rembgHome "u2net.onnx"
$rembgCode = @'
import rembg, sys
session = rembg.new_session("u2net", providers=["CPUExecutionProvider"])
print(type(session).__name__)
'@
$tmpRembg = Join-Path $env:TEMP ("i2a_sf3d_rembg_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpRembg,$rembgCode,[Text.UTF8Encoding]::new($false))
    $rembgQual = ((& $python $tmpRembg 2>&1) | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "rembg u2net materialization/qualification failed: $rembgQual" }
} finally {
    Remove-Item -LiteralPath $tmpRembg -Force -ErrorAction SilentlyContinue
}
if (-not (Test-Path -LiteralPath $rembgModel -PathType Leaf)) { throw "rembg u2net model missing after qualification" }
$rembgMd5 = (Get-FileHash -LiteralPath $rembgModel -Algorithm MD5).Hash.ToLowerInvariant()
if ($rembgMd5 -ne [string]$lock.candidate.preprocessing.rembg_model_md5) { throw "rembg u2net MD5 mismatch: $rembgMd5" }
$rembgSha256 = (Get-FileHash -LiteralPath $rembgModel -Algorithm SHA256).Hash.ToLowerInvariant()
$rembgBytes = (Get-Item -LiteralPath $rembgModel).Length

$tokenPresent = -not [string]::IsNullOrWhiteSpace($env:HF_TOKEN)
if (-not $tokenPresent) {
    $cacheToken = Join-Path $env:USERPROFILE ".cache\huggingface\token"
    $tokenPresent = Test-Path -LiteralPath $cacheToken
}
if (-not $tokenPresent) { throw "HF authentication missing. Use HF_TOKEN or the Hugging Face cache login; never commit the token." }

$downloadCode = @'
import os, sys
from huggingface_hub import snapshot_download
repo_id=sys.argv[1]
revision=sys.argv[2]
local_dir=sys.argv[3]
snapshot_download(
    repo_id=repo_id,
    revision=revision,
    allow_patterns=["config.yaml","model.safetensors"],
    local_dir=local_dir,
    local_dir_use_symlinks=False,
    token=os.environ.get("HF_TOKEN") or True,
)
print(local_dir)
'@
$tmpPy = Join-Path $env:TEMP ("i2a_sf3d_download_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpPy,$downloadCode,[Text.UTF8Encoding]::new($false))
    & $python $tmpPy $lock.candidate.model_repository $lock.candidate.model_revision $modelDir
    if ($LASTEXITCODE -ne 0) { throw "locked model download failed" }
} finally {
    Remove-Item -LiteralPath $tmpPy -Force -ErrorAction SilentlyContinue
}

$config = Join-Path $modelDir "config.yaml"
$weights = Join-Path $modelDir "model.safetensors"
if (-not (Test-Path -LiteralPath $config -PathType Leaf)) { throw "config.yaml missing after snapshot download" }
if (-not (Test-Path -LiteralPath $weights -PathType Leaf)) { throw "model.safetensors missing after snapshot download" }
$weightsBytes = (Get-Item -LiteralPath $weights).Length
if ([string]$weightsBytes -ne [string]$lock.candidate.model_checkpoint_bytes) { throw "checkpoint byte-size mismatch: $weightsBytes" }

$qualCode = @'
import sys
from pathlib import Path
repo=Path(sys.argv[1])
sys.path.insert(0,str(repo))
import torch, torchvision, rembg, trimesh
from sf3d.system import SF3D
print("python="+sys.version.split()[0])
assert torch.__version__.startswith("2.4.0"), torch.__version__
assert torchvision.__version__.startswith("0.19.0"), torchvision.__version__
assert torch.version.cuda is None, "Installed torch build is CUDA-enabled: %r" % (torch.version.cuda,)
assert not torch.cuda.is_available(), "CPU smoke torch unexpectedly exposes CUDA"
print("torch="+torch.__version__)
print("torchvision="+torchvision.__version__)
print("torch_cuda_build="+str(torch.version.cuda))
print("cuda_available="+str(torch.cuda.is_available()))
print("sf3d_import=PASS")
'@
$tmpQual = Join-Path $env:TEMP ("i2a_sf3d_qual_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpQual,$qualCode,[Text.UTF8Encoding]::new($false))
    $qual = ((& $python $tmpQual $sfRepo 2>&1) | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "SF3D import qualification failed: $qual" }
} finally {
    Remove-Item -LiteralPath $tmpQual -Force -ErrorAction SilentlyContinue
}

$result = [ordered]@{
    schema_version = 1
    stage = "QH1_SF3D_CPU_SMOKE_SETUP"
    verdict = "QH1_SF3D_CPU_SMOKE_SETUP_PASS"
    timestamp_utc = [DateTime]::UtcNow.ToString("o")
    branch = $branch
    source_commit = $actualCommit
    model_repository = [string]$lock.candidate.model_repository
    model_revision = [string]$lock.candidate.model_revision
    model_dir = $modelDir
    checkpoint_bytes = $weightsBytes
    python = $python
    torch_install_source = $torchInstallSource
    torch_primary_cpu_index_succeeded = $torchInstallPrimary
    qualification = $qual
    rembg = [ordered]@{
        package = [string]$lock.candidate.preprocessing.rembg_package
        model = [string]$lock.candidate.preprocessing.rembg_model
        providers = @($lock.candidate.preprocessing.providers)
        model_path = $rembgModel
        model_bytes = $rembgBytes
        model_md5 = $rembgMd5
        model_sha256 = $rembgSha256
        qualification = $rembgQual
    }
    generation_attempted = $false
    sf3d_model_loaded_for_inference = $false
    rembg_preprocess_model_loaded_for_qualification = $true
    holdout100 = "SEALED"
}
$evidencePath = Join-Path $RepoRoot $SetupEvidenceRelative
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $evidencePath -Encoding UTF8

Write-Host ""
Write-Host "VERDICT=QH1_SF3D_CPU_SMOKE_SETUP_PASS"
Write-Host "EVIDENCE=$evidencePath"
Write-Host "GENERATION_ATTEMPTED=false"
Write-Host "STOP: setup is complete; run the separate smoke launcher only when ready for the exact-six execution."
