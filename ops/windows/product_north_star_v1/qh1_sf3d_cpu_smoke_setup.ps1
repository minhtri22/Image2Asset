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
& git -C $sfRepo reset --hard $SourceCommit
if ($LASTEXITCODE -ne 0) { throw "git reset pinned source failed" }
& git -C $sfRepo clean -fdx
if ($LASTEXITCODE -ne 0) { throw "git clean pinned source failed" }
$actualCommit = ((& git -C $sfRepo rev-parse HEAD) | Out-String).Trim()
if ($actualCommit -ne $SourceCommit) { throw "SF3D source commit mismatch: $actualCommit" }

$meshPy = Join-Path $sfRepo "sf3d\models\mesh.py"
$meshExpectedBlob = "6b56cc2f054cbeaa0966c890c31a3839a3f1e206"
$meshBlob = ((& git -C $sfRepo hash-object "sf3d/models/mesh.py") | Out-String).Trim()
if ($meshBlob -ne $meshExpectedBlob) { throw "sf3d/models/mesh.py upstream blob drift: $meshBlob" }

$meshText = Get-Content -LiteralPath $meshPy -Raw
$meshTextNormalized = $meshText -replace "`r`n", "`n"
$meshTopImport = "import gpytoolbox`nimport numpy as np"
if (-not $meshTextNormalized.Contains($meshTopImport)) { throw "mesh.py top-level gpytoolbox import anchor missing" }
$meshTextNormalized = $meshTextNormalized.Replace($meshTopImport,"import numpy as np")

$triangleOld = @'
    def triangle_remesh(
        self,
        triangle_average_edge_length_multiplier: Optional[float] = None,
        triangle_remesh_steps: int = 10,
        triangle_vertex_count=-1,
    ):
        if triangle_vertex_count > 0:
'@
$triangleNew = @'
    def triangle_remesh(
        self,
        triangle_average_edge_length_multiplier: Optional[float] = None,
        triangle_remesh_steps: int = 10,
        triangle_vertex_count=-1,
    ):
        import gpytoolbox

        if triangle_vertex_count > 0:
'@
if (-not $meshTextNormalized.Contains($triangleOld)) { throw "mesh.py triangle_remesh lazy-import anchor missing" }
$meshTextNormalized = $meshTextNormalized.Replace($triangleOld,$triangleNew)
[IO.File]::WriteAllText($meshPy,$meshTextNormalized,[Text.UTF8Encoding]::new($false))
$meshPatchedSha = (Get-FileHash -LiteralPath $meshPy -Algorithm SHA256).Hash.ToLowerInvariant()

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
$req = @($req | Where-Object {
    $_ -notmatch '^\./(texture_baker|uv_unwrapper)/?$req | Set-Content -LiteralPath $cpuReq -Encoding UTF8
& $python -m pip uninstall -y gpytoolbox | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Unable to clear stale gpytoolbox installation" }
Push-Location $sfRepo
try {
    & $python -m pip install -r $cpuReq
    if ($LASTEXITCODE -ne 0) { throw "SF3D non-local requirements install failed" }
} finally {
    Pop-Location
    Remove-Item -LiteralPath $cpuReq -Force -ErrorAction SilentlyContinue
}

$textureSetup = Join-Path $sfRepo "texture_baker\setup.py"
$uvSetup = Join-Path $sfRepo "uv_unwrapper\setup.py"
$textureExpectedBlob = "d0fbf096096d2e0838a19491859fbb134e249515"
$uvExpectedBlob = "7e2dc686d541760b5c16da0d88251e0392026c19"
$textureBlob = ((& git -C $sfRepo hash-object "texture_baker/setup.py") | Out-String).Trim()
$uvBlob = ((& git -C $sfRepo hash-object "uv_unwrapper/setup.py") | Out-String).Trim()
if ($textureBlob -ne $textureExpectedBlob) { throw "texture_baker/setup.py upstream blob drift: $textureBlob" }
if ($uvBlob -ne $uvExpectedBlob) { throw "uv_unwrapper/setup.py upstream blob drift: $uvBlob" }

$textureText = Get-Content -LiteralPath $textureSetup -Raw
$textureOld = @'
    extra_compile_args = {
        "cxx": [
            "-O3" if not debug_mode else "-O0",
            "-fdiagnostics-color=always",
            "-fopenmp",
        ]
        + ["-march=native"]
        if use_native_arch
        else [],
        "nvcc": [
            "-O3" if not debug_mode else "-O0",
        ],
    }
'@
$textureNew = @'
    if platform.system() == "Windows":
        extra_compile_args = {
            "cxx": ["/O2" if not debug_mode else "/Od", "/openmp"],
            "nvcc": ["-O3" if not debug_mode else "-O0"],
        }
    else:
        extra_compile_args = {
            "cxx": [
                "-O3" if not debug_mode else "-O0",
                "-fdiagnostics-color=always",
                "-fopenmp",
            ]
            + ["-march=native"]
            if use_native_arch
            else [],
            "nvcc": [
                "-O3" if not debug_mode else "-O0",
            ],
        }
'@
if (-not $textureText.Contains($textureOld)) { throw "texture_baker Windows shim anchor missing" }
$textureText = $textureText.Replace($textureOld,$textureNew)
[IO.File]::WriteAllText($textureSetup,$textureText,[Text.UTF8Encoding]::new($false))

$uvText = Get-Content -LiteralPath $uvSetup -Raw
$uvOld = @'
    extra_compile_args = {
        "cxx": [
            "-O3" if not debug_mode else "-O0",
            "-fdiagnostics-color=always",
            ("-Xclang " if is_mac else "") + "-fopenmp",
        ]
        + ["-march=native"]
        if use_native_arch
        else []
        + ["-mmacosx-version-min=10.15"] if is_mac else [],
    }
'@
$uvNew = @'
    if os.name == "nt":
        extra_compile_args = {"cxx": ["/O2" if not debug_mode else "/Od", "/openmp"]}
    else:
        extra_compile_args = {
            "cxx": [
                "-O3" if not debug_mode else "-O0",
                "-fdiagnostics-color=always",
                ("-Xclang " if is_mac else "") + "-fopenmp",
            ]
            + ["-march=native"]
            if use_native_arch
            else []
            + ["-mmacosx-version-min=10.15"] if is_mac else [],
        }
'@
if (-not $uvText.Contains($uvOld)) { throw "uv_unwrapper Windows shim anchor missing" }
$uvText = $uvText.Replace($uvOld,$uvNew)
[IO.File]::WriteAllText($uvSetup,$uvText,[Text.UTF8Encoding]::new($false))

$texturePatchedSha = (Get-FileHash -LiteralPath $textureSetup -Algorithm SHA256).Hash.ToLowerInvariant()
$uvPatchedSha = (Get-FileHash -LiteralPath $uvSetup -Algorithm SHA256).Hash.ToLowerInvariant()

$env:USE_CUDA = "0"
$env:USE_METAL = "0"
$env:USE_NATIVE_ARCH = "0"
Push-Location $sfRepo
try {
    & $python -m pip install --no-build-isolation --no-deps ".\texture_baker"
    if ($LASTEXITCODE -ne 0) { throw "texture_baker CPU extension build failed" }
    & $python -m pip install --no-build-isolation --no-deps ".\uv_unwrapper"
    if ($LASTEXITCODE -ne 0) { throw "uv_unwrapper CPU extension build failed" }
} finally {
    Pop-Location
}

$extensionQualCode = @'
import texture_baker, uv_unwrapper
print("texture_baker_import=PASS")
print("uv_unwrapper_import=PASS")
'@
$tmpExtQual = Join-Path $env:TEMP ("i2a_sf3d_ext_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpExtQual,$extensionQualCode,[Text.UTF8Encoding]::new($false))
    $extensionQual = ((& $python $tmpExtQual 2>&1) | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "SF3D CPU extension import qualification failed: $extensionQual" }
} finally {
    Remove-Item -LiteralPath $tmpExtQual -Force -ErrorAction SilentlyContinue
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
import importlib.util
import torch, torchvision, rembg, trimesh
assert importlib.util.find_spec("gpytoolbox") is None, "gpytoolbox unexpectedly installed; remesh=none shim must not depend on native remesher"
from sf3d.system import SF3D
print("python="+sys.version.split()[0])
print("gpytoolbox_installed=False")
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
    runtime_import_shim = [ordered]@{
        target = "sf3d/models/mesh.py"
        upstream_blob = $meshExpectedBlob
        patched_sha256 = $meshPatchedSha
        dependency_omitted = "gpytoolbox==0.2.0"
        required_remesh_option = [string]$lock.candidate.remesh_option
        gpytoolbox_installed = $false
        algorithmic_effect_on_locked_path = "NONE_EXPECTED"
    }
    windows_extension_build_shim = [ordered]@{
        texture_baker_upstream_blob = $textureExpectedBlob
        uv_unwrapper_upstream_blob = $uvExpectedBlob
        texture_baker_patched_sha256 = $texturePatchedSha
        uv_unwrapper_patched_sha256 = $uvPatchedSha
        build_isolation = $false
        use_cuda = $false
        use_metal = $false
        use_native_arch = $false
        msvc_flags = @("/O2", "/openmp")
        qualification = $extensionQual
    }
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
 -and
    $_ -notmatch '^gpytoolbox==0\.2\.0$req | Set-Content -LiteralPath $cpuReq -Encoding UTF8
Push-Location $sfRepo
try {
    & $python -m pip install -r $cpuReq
    if ($LASTEXITCODE -ne 0) { throw "SF3D non-local requirements install failed" }
} finally {
    Pop-Location
    Remove-Item -LiteralPath $cpuReq -Force -ErrorAction SilentlyContinue
}

$textureSetup = Join-Path $sfRepo "texture_baker\setup.py"
$uvSetup = Join-Path $sfRepo "uv_unwrapper\setup.py"
$textureExpectedBlob = "d0fbf096096d2e0838a19491859fbb134e249515"
$uvExpectedBlob = "7e2dc686d541760b5c16da0d88251e0392026c19"
$textureBlob = ((& git -C $sfRepo hash-object "texture_baker/setup.py") | Out-String).Trim()
$uvBlob = ((& git -C $sfRepo hash-object "uv_unwrapper/setup.py") | Out-String).Trim()
if ($textureBlob -ne $textureExpectedBlob) { throw "texture_baker/setup.py upstream blob drift: $textureBlob" }
if ($uvBlob -ne $uvExpectedBlob) { throw "uv_unwrapper/setup.py upstream blob drift: $uvBlob" }

$textureText = Get-Content -LiteralPath $textureSetup -Raw
$textureOld = @'
    extra_compile_args = {
        "cxx": [
            "-O3" if not debug_mode else "-O0",
            "-fdiagnostics-color=always",
            "-fopenmp",
        ]
        + ["-march=native"]
        if use_native_arch
        else [],
        "nvcc": [
            "-O3" if not debug_mode else "-O0",
        ],
    }
'@
$textureNew = @'
    if platform.system() == "Windows":
        extra_compile_args = {
            "cxx": ["/O2" if not debug_mode else "/Od", "/openmp"],
            "nvcc": ["-O3" if not debug_mode else "-O0"],
        }
    else:
        extra_compile_args = {
            "cxx": [
                "-O3" if not debug_mode else "-O0",
                "-fdiagnostics-color=always",
                "-fopenmp",
            ]
            + ["-march=native"]
            if use_native_arch
            else [],
            "nvcc": [
                "-O3" if not debug_mode else "-O0",
            ],
        }
'@
if (-not $textureText.Contains($textureOld)) { throw "texture_baker Windows shim anchor missing" }
$textureText = $textureText.Replace($textureOld,$textureNew)
[IO.File]::WriteAllText($textureSetup,$textureText,[Text.UTF8Encoding]::new($false))

$uvText = Get-Content -LiteralPath $uvSetup -Raw
$uvOld = @'
    extra_compile_args = {
        "cxx": [
            "-O3" if not debug_mode else "-O0",
            "-fdiagnostics-color=always",
            ("-Xclang " if is_mac else "") + "-fopenmp",
        ]
        + ["-march=native"]
        if use_native_arch
        else []
        + ["-mmacosx-version-min=10.15"] if is_mac else [],
    }
'@
$uvNew = @'
    if os.name == "nt":
        extra_compile_args = {"cxx": ["/O2" if not debug_mode else "/Od", "/openmp"]}
    else:
        extra_compile_args = {
            "cxx": [
                "-O3" if not debug_mode else "-O0",
                "-fdiagnostics-color=always",
                ("-Xclang " if is_mac else "") + "-fopenmp",
            ]
            + ["-march=native"]
            if use_native_arch
            else []
            + ["-mmacosx-version-min=10.15"] if is_mac else [],
        }
'@
if (-not $uvText.Contains($uvOld)) { throw "uv_unwrapper Windows shim anchor missing" }
$uvText = $uvText.Replace($uvOld,$uvNew)
[IO.File]::WriteAllText($uvSetup,$uvText,[Text.UTF8Encoding]::new($false))

$texturePatchedSha = (Get-FileHash -LiteralPath $textureSetup -Algorithm SHA256).Hash.ToLowerInvariant()
$uvPatchedSha = (Get-FileHash -LiteralPath $uvSetup -Algorithm SHA256).Hash.ToLowerInvariant()

$env:USE_CUDA = "0"
$env:USE_METAL = "0"
$env:USE_NATIVE_ARCH = "0"
Push-Location $sfRepo
try {
    & $python -m pip install --no-build-isolation --no-deps ".\texture_baker"
    if ($LASTEXITCODE -ne 0) { throw "texture_baker CPU extension build failed" }
    & $python -m pip install --no-build-isolation --no-deps ".\uv_unwrapper"
    if ($LASTEXITCODE -ne 0) { throw "uv_unwrapper CPU extension build failed" }
} finally {
    Pop-Location
}

$extensionQualCode = @'
import texture_baker, uv_unwrapper
print("texture_baker_import=PASS")
print("uv_unwrapper_import=PASS")
'@
$tmpExtQual = Join-Path $env:TEMP ("i2a_sf3d_ext_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpExtQual,$extensionQualCode,[Text.UTF8Encoding]::new($false))
    $extensionQual = ((& $python $tmpExtQual 2>&1) | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "SF3D CPU extension import qualification failed: $extensionQual" }
} finally {
    Remove-Item -LiteralPath $tmpExtQual -Force -ErrorAction SilentlyContinue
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
    windows_extension_build_shim = [ordered]@{
        texture_baker_upstream_blob = $textureExpectedBlob
        uv_unwrapper_upstream_blob = $uvExpectedBlob
        texture_baker_patched_sha256 = $texturePatchedSha
        uv_unwrapper_patched_sha256 = $uvPatchedSha
        build_isolation = $false
        use_cuda = $false
        use_metal = $false
        use_native_arch = $false
        msvc_flags = @("/O2", "/openmp")
        qualification = $extensionQual
    }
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

})
$req | Set-Content -LiteralPath $cpuReq -Encoding UTF8
Push-Location $sfRepo
try {
    & $python -m pip install -r $cpuReq
    if ($LASTEXITCODE -ne 0) { throw "SF3D non-local requirements install failed" }
} finally {
    Pop-Location
    Remove-Item -LiteralPath $cpuReq -Force -ErrorAction SilentlyContinue
}

$textureSetup = Join-Path $sfRepo "texture_baker\setup.py"
$uvSetup = Join-Path $sfRepo "uv_unwrapper\setup.py"
$textureExpectedBlob = "d0fbf096096d2e0838a19491859fbb134e249515"
$uvExpectedBlob = "7e2dc686d541760b5c16da0d88251e0392026c19"
$textureBlob = ((& git -C $sfRepo hash-object "texture_baker/setup.py") | Out-String).Trim()
$uvBlob = ((& git -C $sfRepo hash-object "uv_unwrapper/setup.py") | Out-String).Trim()
if ($textureBlob -ne $textureExpectedBlob) { throw "texture_baker/setup.py upstream blob drift: $textureBlob" }
if ($uvBlob -ne $uvExpectedBlob) { throw "uv_unwrapper/setup.py upstream blob drift: $uvBlob" }

$textureText = Get-Content -LiteralPath $textureSetup -Raw
$textureOld = @'
    extra_compile_args = {
        "cxx": [
            "-O3" if not debug_mode else "-O0",
            "-fdiagnostics-color=always",
            "-fopenmp",
        ]
        + ["-march=native"]
        if use_native_arch
        else [],
        "nvcc": [
            "-O3" if not debug_mode else "-O0",
        ],
    }
'@
$textureNew = @'
    if platform.system() == "Windows":
        extra_compile_args = {
            "cxx": ["/O2" if not debug_mode else "/Od", "/openmp"],
            "nvcc": ["-O3" if not debug_mode else "-O0"],
        }
    else:
        extra_compile_args = {
            "cxx": [
                "-O3" if not debug_mode else "-O0",
                "-fdiagnostics-color=always",
                "-fopenmp",
            ]
            + ["-march=native"]
            if use_native_arch
            else [],
            "nvcc": [
                "-O3" if not debug_mode else "-O0",
            ],
        }
'@
if (-not $textureText.Contains($textureOld)) { throw "texture_baker Windows shim anchor missing" }
$textureText = $textureText.Replace($textureOld,$textureNew)
[IO.File]::WriteAllText($textureSetup,$textureText,[Text.UTF8Encoding]::new($false))

$uvText = Get-Content -LiteralPath $uvSetup -Raw
$uvOld = @'
    extra_compile_args = {
        "cxx": [
            "-O3" if not debug_mode else "-O0",
            "-fdiagnostics-color=always",
            ("-Xclang " if is_mac else "") + "-fopenmp",
        ]
        + ["-march=native"]
        if use_native_arch
        else []
        + ["-mmacosx-version-min=10.15"] if is_mac else [],
    }
'@
$uvNew = @'
    if os.name == "nt":
        extra_compile_args = {"cxx": ["/O2" if not debug_mode else "/Od", "/openmp"]}
    else:
        extra_compile_args = {
            "cxx": [
                "-O3" if not debug_mode else "-O0",
                "-fdiagnostics-color=always",
                ("-Xclang " if is_mac else "") + "-fopenmp",
            ]
            + ["-march=native"]
            if use_native_arch
            else []
            + ["-mmacosx-version-min=10.15"] if is_mac else [],
        }
'@
if (-not $uvText.Contains($uvOld)) { throw "uv_unwrapper Windows shim anchor missing" }
$uvText = $uvText.Replace($uvOld,$uvNew)
[IO.File]::WriteAllText($uvSetup,$uvText,[Text.UTF8Encoding]::new($false))

$texturePatchedSha = (Get-FileHash -LiteralPath $textureSetup -Algorithm SHA256).Hash.ToLowerInvariant()
$uvPatchedSha = (Get-FileHash -LiteralPath $uvSetup -Algorithm SHA256).Hash.ToLowerInvariant()

$env:USE_CUDA = "0"
$env:USE_METAL = "0"
$env:USE_NATIVE_ARCH = "0"
Push-Location $sfRepo
try {
    & $python -m pip install --no-build-isolation --no-deps ".\texture_baker"
    if ($LASTEXITCODE -ne 0) { throw "texture_baker CPU extension build failed" }
    & $python -m pip install --no-build-isolation --no-deps ".\uv_unwrapper"
    if ($LASTEXITCODE -ne 0) { throw "uv_unwrapper CPU extension build failed" }
} finally {
    Pop-Location
}

$extensionQualCode = @'
import texture_baker, uv_unwrapper
print("texture_baker_import=PASS")
print("uv_unwrapper_import=PASS")
'@
$tmpExtQual = Join-Path $env:TEMP ("i2a_sf3d_ext_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpExtQual,$extensionQualCode,[Text.UTF8Encoding]::new($false))
    $extensionQual = ((& $python $tmpExtQual 2>&1) | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "SF3D CPU extension import qualification failed: $extensionQual" }
} finally {
    Remove-Item -LiteralPath $tmpExtQual -Force -ErrorAction SilentlyContinue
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
    windows_extension_build_shim = [ordered]@{
        texture_baker_upstream_blob = $textureExpectedBlob
        uv_unwrapper_upstream_blob = $uvExpectedBlob
        texture_baker_patched_sha256 = $texturePatchedSha
        uv_unwrapper_patched_sha256 = $uvPatchedSha
        build_isolation = $false
        use_cuda = $false
        use_metal = $false
        use_native_arch = $false
        msvc_flags = @("/O2", "/openmp")
        qualification = $extensionQual
    }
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
