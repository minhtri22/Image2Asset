param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [Parameter(Mandatory=$true)][string]$RendersRoot,
  [Parameter(Mandatory=$true)][string]$XFeatRepoDir,
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$CaseManifest = ".\r2_4_b_results\assets\case_manifest.csv",
  [string]$OutDir = ".\r2_6_xf0_results"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path

function Resolve-RepoPath([string]$PathValue) {
  if([System.IO.Path]::IsPathRooted($PathValue)){
    return [System.IO.Path]::GetFullPath($PathValue)
  }
  return [System.IO.Path]::GetFullPath((Join-Path $root $PathValue))
}

$datasetAbs=Resolve-RepoPath $DatasetRoot
$rendersAbs=Resolve-RepoPath $RendersRoot
$xfeatAbs=Resolve-RepoPath $XFeatRepoDir
$pythonAbs=Resolve-RepoPath $Python
$caseManifestAbs=Resolve-RepoPath $CaseManifest
$out=Resolve-RepoPath $OutDir

foreach($p in @($datasetAbs,$rendersAbs,$xfeatAbs,$pythonAbs,$caseManifestAbs)){
  if(!(Test-Path $p)){throw "Required path not found: $p"}
}

$renderDirs=(Get-ChildItem $rendersAbs -Directory).Count
$renderPngs=(Get-ChildItem $rendersAbs -Recurse -Filter *.png).Count
if($renderDirs -ne 120 -or $renderPngs -ne 3120){
  throw "Frozen render set mismatch: dirs=$renderDirs pngs=$renderPngs expected 120/3120"
}

$expectedCommit="e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
$expectedBlob="9da942e9c7406b8add3746bf98d4b1840233cd92"

$head=(git -C $xfeatAbs rev-parse HEAD).Trim()
if($LASTEXITCODE -ne 0 -or $head -ne $expectedCommit){
  throw "XFeat HEAD mismatch: expected=$expectedCommit got=$head"
}

$blob=(git -C $xfeatAbs hash-object "weights/xfeat.pt").Trim()
if($LASTEXITCODE -ne 0 -or $blob -ne $expectedBlob){
  throw "XFeat weights blob mismatch: expected=$expectedBlob got=$blob"
}

& $pythonAbs -c "import torch,numpy,PIL,tqdm; print('python ok'); print('torch',torch.__version__)"
if($LASTEXITCODE -ne 0){throw "Python dependency preflight failed"}

New-Item -ItemType Directory -Force -Path $out | Out-Null

Write-Host "XF0 PATHS case_manifest=$caseManifestAbs xfeat=$xfeatAbs out=$out" -ForegroundColor DarkGray
Write-Host "=== R2.6-XF0 LABEL-FREE XFEAT FEASIBILITY ===" -ForegroundColor Cyan

$args=@(
  "--case-manifest",$caseManifestAbs,
  "--dataset-root",$datasetAbs,
  "--renders-root",$rendersAbs,
  "--xfeat-repo",$xfeatAbs,
  "--out-dir",$out
)

& $pythonAbs (Join-Path $root "r2_6_xf0\run_xf0.py") @args
if($LASTEXITCODE -ne 0){throw "R2.6-XF0 failed rc=$LASTEXITCODE"}

Write-Host "R2.6-XF0 COMPLETE: $out" -ForegroundColor Green
