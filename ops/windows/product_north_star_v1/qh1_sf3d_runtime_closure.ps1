[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$Sf3dRoot = "D:\I2A\product_ns_v1\sf3d"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ExpectedBranch = "research/product-north-star-v1"
$SmokeLockRel = "research\current\product_north_star_v1\QH1_SF3D_CPU_SMOKE_LOCK.json"
$ClosureLockRel = "research\current\product_north_star_v1\QH1_SF3D_RUNTIME_CLOSURE_LOCK.json"
$SetupEvidenceRel = "evidence\product_north_star_v1\qh1_sf3d_cpu_smoke_setup.json"
$ClosureEvidenceRel = "evidence\product_north_star_v1\qh1_sf3d_runtime_closure.json"

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\..\.."))
} else {
    $RepoRoot = [IO.Path]::GetFullPath($RepoRoot)
}

$smoke = Get-Content -LiteralPath (Join-Path $RepoRoot $SmokeLockRel) -Raw | ConvertFrom-Json
$closure = Get-Content -LiteralPath (Join-Path $RepoRoot $ClosureLockRel) -Raw | ConvertFrom-Json
$setup = Get-Content -LiteralPath (Join-Path $RepoRoot $SetupEvidenceRel) -Raw | ConvertFrom-Json
if ($setup.verdict -ne "QH1_SF3D_CPU_SMOKE_SETUP_PASS") { throw "Base SF3D setup evidence is not PASS." }
if ($setup.generation_attempted -ne $false) { throw "Base setup boundary drift." }
if ($closure.status -ne "STATIC_PACKAGE_REVIEW_PASS_LOCAL_EXECUTION_AUTHORIZED") { throw "Runtime closure package is not authorized." }
if ($closure.boundaries.holdout100 -ne "SEALED") { throw "Holdout boundary drift." }

$branch = ((& git -C $RepoRoot rev-parse --abbrev-ref HEAD) | Out-String).Trim()
if ($branch -ne $ExpectedBranch) { throw "Wrong branch: $branch" }

$sfRepo = Join-Path $Sf3dRoot "repo"
$python = Join-Path $Sf3dRoot "venv\Scripts\python.exe"
$sfModelDir = Join-Path $Sf3dRoot ("models\stable-fast-3d-" + [string]$smoke.candidate.model_revision)
$dinoDir = [string]$closure.dinov2.local_root
$openClipDir = [string]$closure.openclip.local_root
$openClipFile = [string]$closure.openclip.local_file
$evidencePath = Join-Path $RepoRoot $ClosureEvidenceRel

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw "SF3D venv Python missing." }
$sourceHead = ((& git -C $sfRepo rev-parse HEAD) | Out-String).Trim()
if ($sourceHead -ne [string]$closure.source_commit) { throw "SF3D source commit drift: $sourceHead" }

$sfWeights = Join-Path $sfModelDir "model.safetensors"
if (-not (Test-Path -LiteralPath $sfWeights -PathType Leaf)) { throw "Pinned SF3D checkpoint missing." }
$sfBytes = (Get-Item -LiteralPath $sfWeights).Length
if ([string]$sfBytes -ne [string]$smoke.candidate.model_checkpoint_bytes) { throw "SF3D checkpoint byte drift." }
$sfSha = (Get-FileHash -LiteralPath $sfWeights -Algorithm SHA256).Hash.ToLowerInvariant()
if ($sfSha -ne [string]$smoke.candidate.model_checkpoint_sha256) { throw "SF3D checkpoint SHA256 drift: $sfSha" }

$imagePy = Join-Path $sfRepo "sf3d\models\tokenizers\image.py"
$expectedImageBlob = [string]$closure.dinov2.image_tokenizer_upstream_blob
$imageText = Get-Content -LiteralPath $imagePy -Raw
$imageBlob = ((& git -C $sfRepo hash-object "sf3d/models/tokenizers/image.py") | Out-String).Trim()
$shimMarker = "SF3D_DINOV2_LOCAL_DIR"
if ($imageBlob -eq $expectedImageBlob) {
    $n = $imageText -replace "`r`n", "`n"
    if (-not $n.StartsWith("from dataclasses import dataclass`n")) { throw "image.py import anchor drift." }
    $n = $n.Replace("from dataclasses import dataclass`n", "import os`nfrom dataclasses import dataclass`n")
    $old = "    def configure(self) -> None:`n        self.model = Dinov2Model.from_pretrained(self.cfg.pretrained_model_name_or_path)"
    $new = "    def configure(self) -> None:`n        local_dir = os.environ.get(`"SF3D_DINOV2_LOCAL_DIR`")`n        source = local_dir or self.cfg.pretrained_model_name_or_path`n        self.model = Dinov2Model.from_pretrained(source, local_files_only=bool(local_dir))"
    if (-not $n.Contains($old)) { throw "image.py configure anchor drift." }
    $n = $n.Replace($old,$new)
    [IO.File]::WriteAllText($imagePy,$n,[Text.UTF8Encoding]::new($false))
} elseif (-not $imageText.Contains($shimMarker)) {
    throw "image.py is neither exact upstream nor the expected local-DINO shim."
}
$imagePatchedSha = (Get-FileHash -LiteralPath $imagePy -Algorithm SHA256).Hash.ToLowerInvariant()

$clipPy = Join-Path $sfRepo "sf3d\models\image_estimator\clip_based_estimator.py"
$expectedClipBlob = [string]$closure.openclip.clip_estimator_upstream_blob
$clipText = Get-Content -LiteralPath $clipPy -Raw
$clipBlob = ((& git -C $sfRepo hash-object "sf3d/models/image_estimator/clip_based_estimator.py") | Out-String).Trim()
$clipShimMarker = "SF3D_OPENCLIP_LOCAL_PATH"
if ($clipBlob -eq $expectedClipBlob) {
    $n = $clipText -replace "`r`n", "`n"
    if (-not $n.StartsWith("from dataclasses import dataclass, field`n")) { throw "clip_based_estimator.py import anchor drift." }
    $n = $n.Replace("from dataclasses import dataclass, field`n", "import os`nfrom dataclasses import dataclass, field`n")
    $old = "    def configure(self):`n        self.model, _, self.preprocess = open_clip.create_model_and_transforms(`n            self.cfg.model, pretrained=self.cfg.pretrain`n        )"
    $new = "    def configure(self):`n        local_checkpoint = os.environ.get(`"SF3D_OPENCLIP_LOCAL_PATH`")`n        pretrained = local_checkpoint or self.cfg.pretrain`n        self.model, _, self.preprocess = open_clip.create_model_and_transforms(`n            self.cfg.model, pretrained=pretrained`n        )"
    if (-not $n.Contains($old)) { throw "clip_based_estimator.py configure anchor drift." }
    $n = $n.Replace($old,$new)
    [IO.File]::WriteAllText($clipPy,$n,[Text.UTF8Encoding]::new($false))
} elseif (-not $clipText.Contains($clipShimMarker)) {
    throw "clip_based_estimator.py is neither exact upstream nor the expected local-OpenCLIP shim."
}
$clipPatchedSha = (Get-FileHash -LiteralPath $clipPy -Algorithm SHA256).Hash.ToLowerInvariant()

New-Item -ItemType Directory -Path $dinoDir -Force | Out-Null
$downloadCode = @'
import hashlib, json, sys, time
from pathlib import Path
from urllib.parse import quote
import requests
repo_id, revision, local_dir_s, expected_bytes_s, expected_sha = sys.argv[1:6]
local_dir = Path(local_dir_s); local_dir.mkdir(parents=True, exist_ok=True)
expected_bytes = int(expected_bytes_s); expected_sha = expected_sha.lower()
s = requests.Session(); s.headers.update({"User-Agent":"Image2Asset-QH1-Runtime-Closure"})
def url(name): return f"https://huggingface.co/{repo_id}/resolve/{revision}/{quote(name)}"
def dl(name, expected_size=None, attempts=12):
    final=local_dir/name; part=Path(str(final)+".part")
    if final.is_file():
        size=final.stat().st_size
        if (expected_size is None and size>0) or (expected_size is not None and size==expected_size):
            return {"file":name,"status":"reuse_final","bytes":size,"attempts":0}
        if part.exists(): part.unlink()
        if expected_size is not None and size<expected_size: final.replace(part)
        else: final.unlink()
    if part.exists() and expected_size is not None and part.stat().st_size>expected_size: part.unlink()
    last=None
    for a in range(1,attempts+1):
        off=part.stat().st_size if part.exists() else 0
        headers={"Range":f"bytes={off}-"} if off else {}
        try:
            with s.get(url(name),headers=headers,stream=True,allow_redirects=True,timeout=(30,120)) as r:
                if off and r.status_code==416 and expected_size is not None and off==expected_size:
                    part.replace(final); return {"file":name,"status":"resume_complete_416","bytes":expected_size,"attempts":a}
                if r.status_code not in (200,206): raise RuntimeError(f"HTTP {r.status_code} for {name}")
                mode="ab" if off and r.status_code==206 else "wb"
                with part.open(mode) as f:
                    for chunk in r.iter_content(chunk_size=8*1024*1024):
                        if chunk: f.write(chunk)
            size=part.stat().st_size
            if expected_size is not None and size!=expected_size: raise IOError(f"incomplete {name}: {size}/{expected_size}")
            if expected_size is None and size<=0: raise IOError(f"empty {name}")
            part.replace(final); return {"file":name,"status":"downloaded","bytes":size,"attempts":a}
        except RuntimeError: raise
        except (requests.RequestException,OSError) as e:
            last=repr(e); cur=part.stat().st_size if part.exists() else 0
            print(f"{name}: attempt {a}/{attempts} interrupted at {cur} bytes: {e}",file=sys.stderr,flush=True)
            if a<attempts: time.sleep(min(30,2**min(a,5)))
    raise RuntimeError(f"download exhausted for {name}: {last}")
cfg_r=dl("config.json",None)
w_r=dl("model.safetensors",expected_bytes)
cfg=json.loads((local_dir/"config.json").read_text(encoding="utf-8"))
expected={"model_type":"dinov2","hidden_size":1024,"num_hidden_layers":24,"patch_size":14,"image_size":518}
for k,v in expected.items():
    if cfg.get(k)!=v: raise RuntimeError(f"DINO config drift {k}: {cfg.get(k)} != {v}")
h=hashlib.sha256()
with (local_dir/"model.safetensors").open("rb") as f:
    for b in iter(lambda:f.read(16*1024*1024),b""): h.update(b)
actual=h.hexdigest()
if actual!=expected_sha: raise RuntimeError(f"DINO checkpoint SHA256 mismatch: {actual}")
ch=hashlib.sha256((local_dir/"config.json").read_bytes()).hexdigest()
print(json.dumps({"config":cfg_r,"weights":w_r,"config_sha256":ch,"weight_sha256":actual},sort_keys=True))
'@
$tmpDownload = Join-Path $env:TEMP ("i2a_dino_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpDownload,$downloadCode,[Text.UTF8Encoding]::new($false))
    $saved = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $downloadOut = ((& $python $tmpDownload $closure.dinov2.repository $closure.dinov2.revision $dinoDir $closure.dinov2.weight_bytes $closure.dinov2.weight_sha256 2>&1) | Out-String).Trim()
        $downloadExit = $LASTEXITCODE
    } finally { $ErrorActionPreference = $saved }
    if ($downloadExit -ne 0) { throw "DINOv2 exact-file download/verification failed (exit=$downloadExit): $downloadOut" }
} finally { Remove-Item -LiteralPath $tmpDownload -Force -ErrorAction SilentlyContinue }

$dinoConfig = Join-Path $dinoDir "config.json"
$dinoWeights = Join-Path $dinoDir "model.safetensors"
$dinoConfigSha = (Get-FileHash -LiteralPath $dinoConfig -Algorithm SHA256).Hash.ToLowerInvariant()
$dinoWeightSha = (Get-FileHash -LiteralPath $dinoWeights -Algorithm SHA256).Hash.ToLowerInvariant()
$dinoWeightBytes = (Get-Item -LiteralPath $dinoWeights).Length
if ($dinoWeightSha -ne [string]$closure.dinov2.weight_sha256) { throw "DINOv2 SHA drift after download." }
if ([string]$dinoWeightBytes -ne [string]$closure.dinov2.weight_bytes) { throw "DINOv2 byte drift after download." }

New-Item -ItemType Directory -Path $openClipDir -Force | Out-Null
$clipDownloadCode = @'
import hashlib, json, sys, time
from pathlib import Path
from urllib.parse import quote
import requests
repo_id, revision, filename, local_file_s, expected_bytes_s, expected_sha = sys.argv[1:7]
local_file=Path(local_file_s); local_file.parent.mkdir(parents=True,exist_ok=True)
expected_bytes=int(expected_bytes_s); expected_sha=expected_sha.lower()
part=Path(str(local_file)+".part")
def url(): return f"https://huggingface.co/{repo_id}/resolve/{revision}/{quote(filename)}"
if local_file.is_file() and local_file.stat().st_size!=expected_bytes:
    if part.exists(): part.unlink()
    if local_file.stat().st_size<expected_bytes: local_file.replace(part)
    else: local_file.unlink()
last=None
status="reuse_final" if local_file.is_file() else "pending"
attempt_used=0
if not local_file.is_file():
    s=requests.Session(); s.headers.update({"User-Agent":"Image2Asset-QH1-Runtime-Closure-OpenCLIP"})
    for a in range(1,13):
        attempt_used=a; off=part.stat().st_size if part.exists() else 0
        headers={"Range":f"bytes={off}-"} if off else {}
        try:
            with s.get(url(),headers=headers,stream=True,allow_redirects=True,timeout=(30,120)) as r:
                if off and r.status_code==416 and off==expected_bytes:
                    part.replace(local_file); status="resume_complete_416"; break
                if r.status_code not in (200,206): raise RuntimeError(f"HTTP {r.status_code}")
                mode="ab" if off and r.status_code==206 else "wb"
                with part.open(mode) as fh:
                    for chunk in r.iter_content(chunk_size=8*1024*1024):
                        if chunk: fh.write(chunk)
            size=part.stat().st_size
            if size!=expected_bytes: raise IOError(f"incomplete {size}/{expected_bytes}")
            part.replace(local_file); status="downloaded"; break
        except RuntimeError: raise
        except (requests.RequestException,OSError) as e:
            last=repr(e); cur=part.stat().st_size if part.exists() else 0
            print(f"{filename}: attempt {a}/12 interrupted at {cur} bytes: {e}",file=sys.stderr,flush=True)
            if a<12: time.sleep(min(30,2**min(a,5)))
    else: raise RuntimeError(f"OpenCLIP download exhausted: {last}")
if local_file.stat().st_size!=expected_bytes: raise RuntimeError(f"OpenCLIP byte mismatch: {local_file.stat().st_size}")
h=hashlib.sha256()
with local_file.open("rb") as fh:
    for b in iter(lambda:fh.read(16*1024*1024),b""): h.update(b)
actual=h.hexdigest()
if actual!=expected_sha: raise RuntimeError(f"OpenCLIP SHA256 mismatch: {actual}")
print(json.dumps({"status":status,"attempts":attempt_used,"bytes":local_file.stat().st_size,"sha256":actual},sort_keys=True))
'@
$tmpClipDownload = Join-Path $env:TEMP ("i2a_openclip_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpClipDownload,$clipDownloadCode,[Text.UTF8Encoding]::new($false))
    $saved = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $clipDownloadOut = ((& $python $tmpClipDownload $closure.openclip.repository $closure.openclip.revision $closure.openclip.filename $openClipFile $closure.openclip.weight_bytes $closure.openclip.weight_sha256 2>&1) | Out-String).Trim()
        $clipDownloadExit = $LASTEXITCODE
    } finally { $ErrorActionPreference = $saved }
    if ($clipDownloadExit -ne 0) { throw "OpenCLIP exact-file download/verification failed (exit=$clipDownloadExit): $clipDownloadOut" }
} finally { Remove-Item -LiteralPath $tmpClipDownload -Force -ErrorAction SilentlyContinue }
$openClipSha = (Get-FileHash -LiteralPath $openClipFile -Algorithm SHA256).Hash.ToLowerInvariant()
$openClipBytes = (Get-Item -LiteralPath $openClipFile).Length
if ($openClipSha -ne [string]$closure.openclip.weight_sha256) { throw "OpenCLIP SHA drift after download." }
if ([string]$openClipBytes -ne [string]$closure.openclip.weight_bytes) { throw "OpenCLIP byte drift after download." }

$env:SF3D_USE_CPU = "1"
$env:CUDA_VISIBLE_DEVICES = ""
$env:SF3D_DINOV2_LOCAL_DIR = $dinoDir
$env:SF3D_OPENCLIP_LOCAL_PATH = $openClipFile
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$qualCode = @'
import gc, json, os, sys, time
from pathlib import Path
repo=Path(sys.argv[1]); model_dir=Path(sys.argv[2]); dino=Path(sys.argv[3]); openclip=Path(sys.argv[4])
assert os.environ.get("HF_HUB_OFFLINE")=="1"
assert os.environ.get("TRANSFORMERS_OFFLINE")=="1"
assert os.environ.get("SF3D_DINOV2_LOCAL_DIR")==str(dino)
assert os.environ.get("SF3D_OPENCLIP_LOCAL_PATH")==str(openclip)
assert openclip.is_file()
sys.path.insert(0,str(repo))
import torch
from sf3d.system import SF3D
t0=time.perf_counter()
model=SF3D.from_pretrained(str(model_dir),config_name="config.yaml",weight_name="model.safetensors")
model.to("cpu"); model.eval()
elapsed=time.perf_counter()-t0
device=next(model.parameters()).device.type
assert device=="cpu", device
print(json.dumps({"full_model_constructed":True,"model_to_cpu":True,"eval_mode":not model.training,"device":device,"load_seconds":elapsed,"run_image_called":False},sort_keys=True))
del model; gc.collect()
'@
$tmpQual = Join-Path $env:TEMP ("i2a_sf3d_runtime_closure_" + [Guid]::NewGuid().ToString("N") + ".py")
try {
    [IO.File]::WriteAllText($tmpQual,$qualCode,[Text.UTF8Encoding]::new($false))
    $saved = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $qualOut = ((& $python $tmpQual $sfRepo $sfModelDir $dinoDir $openClipFile 2>&1) | Out-String).Trim()
        $qualExit = $LASTEXITCODE
    } finally { $ErrorActionPreference = $saved }
    if ($qualExit -ne 0) { throw "Offline full SF3D model-load qualification failed (exit=$qualExit): $qualOut" }
} finally { Remove-Item -LiteralPath $tmpQual -Force -ErrorAction SilentlyContinue }

$result = [ordered]@{
    schema_version = 1
    stage = "QH1_SF3D_RUNTIME_CLOSURE"
    verdict = "QH1_SF3D_RUNTIME_CLOSURE_PASS"
    timestamp_utc = [DateTime]::UtcNow.ToString("o")
    branch = $branch
    source_commit = $sourceHead
    sf3d_checkpoint_sha256 = $sfSha
    image_tokenizer_shim = [ordered]@{ upstream_blob=$expectedImageBlob; patched_sha256=$imagePatchedSha; env="SF3D_DINOV2_LOCAL_DIR" }
    clip_estimator_shim = [ordered]@{ upstream_blob=$expectedClipBlob; patched_sha256=$clipPatchedSha; env="SF3D_OPENCLIP_LOCAL_PATH" }
    dino = [ordered]@{ repository=[string]$closure.dinov2.repository; revision=[string]$closure.dinov2.revision; local_dir=$dinoDir; config_sha256=$dinoConfigSha; weight_sha256=$dinoWeightSha; weight_bytes=$dinoWeightBytes; download_output=$downloadOut }
    openclip = [ordered]@{ repository=[string]$closure.openclip.repository; revision=[string]$closure.openclip.revision; local_file=$openClipFile; weight_sha256=$openClipSha; weight_bytes=$openClipBytes; download_output=$clipDownloadOut; model_name=[string]$closure.openclip.model_name; upstream_pretrain_tag=[string]$closure.openclip.upstream_pretrain_tag }
    offline = [ordered]@{ hf_hub_offline=$true; transformers_offline=$true; dinov2_local_files_only=$true; openclip_local_checkpoint=$true }
    full_model_load_qualification = $qualOut
    full_model_constructed = $true
    model_to_cpu = $true
    generation_attempted = $false
    case_execution_attempted = $false
    holdout100 = "SEALED"
}
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $evidencePath -Encoding UTF8

Write-Host ""
Write-Host "VERDICT=QH1_SF3D_RUNTIME_CLOSURE_PASS"
Write-Host "EVIDENCE=$evidencePath"
Write-Host "FULL_MODEL_CONSTRUCTED=true"
Write-Host "GENERATION_ATTEMPTED=false"
Write-Host "STOP: runtime closure passed; do not rerun exact-six until this evidence is adjudicated."
