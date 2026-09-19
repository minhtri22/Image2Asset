param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [Parameter(Mandatory=$true)][string]$DinoModelDir,
  [Parameter(Mandatory=$true)][string]$RendersRoot,
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$CaseManifest = ".\r2_4_b_results\assets\case_manifest.csv",
  [string]$ArchivedOof = ".\r2_4_b_results\po_dino_oof.csv",
  [string]$OutDir = ".\r2_4_b_fmd_results"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path

foreach($p in @($DatasetRoot,$DinoModelDir,$RendersRoot,$CaseManifest,$ArchivedOof,$Python)){
  if(!(Test-Path $p)){throw "Required path not found: $p"}
}

$renderDirs=(Get-ChildItem $RendersRoot -Directory).Count
$renderPngs=(Get-ChildItem $RendersRoot -Recurse -Filter *.png).Count
if($renderDirs -ne 120 -or $renderPngs -ne 3120){
  throw "Frozen render set mismatch: dirs=$renderDirs pngs=$renderPngs expected 120/3120"
}

$out=[System.IO.Path]::GetFullPath($OutDir)
New-Item -ItemType Directory -Force -Path $out | Out-Null
$perView=Join-Path $out "PER_VIEW_SCORES.csv"

Write-Host "=== R2.4-B-FMD LABEL-FREE EXTRACTION ===" -ForegroundColor Cyan
$extractArgs=@(
  "--case-manifest", [System.IO.Path]::GetFullPath($CaseManifest),
  "--dataset-root", [System.IO.Path]::GetFullPath($DatasetRoot),
  "--renders-root", [System.IO.Path]::GetFullPath($RendersRoot),
  "--model-local-dir", [System.IO.Path]::GetFullPath($DinoModelDir),
  "--out", $perView
)
& $Python (Join-Path $root "r2_4_b\diagnostics\extract_per_view_scores.py") @extractArgs
if($LASTEXITCODE -ne 0){throw "FMD extraction failed rc=$LASTEXITCODE"}

Write-Host "=== R2.4-B-FMD DIAGNOSTIC ANALYSIS (labels allowed only now) ===" -ForegroundColor Cyan
$analysisArgs=@(
  "--repo-root", $root,
  "--per-view", $perView,
  "--archived-oof", [System.IO.Path]::GetFullPath($ArchivedOof),
  "--out-dir", $out
)
& $Python (Join-Path $root "r2_4_b\diagnostics\analyze_fmd.py") @analysisArgs
if($LASTEXITCODE -ne 0){throw "FMD analysis failed rc=$LASTEXITCODE"}

Write-Host "R2.4-B-FMD COMPLETE: $out" -ForegroundColor Green
