param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [Parameter(Mandatory=$true)][string]$DinoModelDir,
  [Parameter(Mandatory=$true)][string]$RendersRoot,
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$PerViewScores = ".\r2_4_b_fmd_results\PER_VIEW_SCORES.csv",
  [string]$ArchivedOof = ".\r2_4_b_results\po_dino_oof.csv",
  [string]$OutDir = ".\r2_5_a_scd_results"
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
$dinoAbs=Resolve-RepoPath $DinoModelDir
$rendersAbs=Resolve-RepoPath $RendersRoot
$pythonAbs=Resolve-RepoPath $Python
$perViewAbs=Resolve-RepoPath $PerViewScores
$archivedOofAbs=Resolve-RepoPath $ArchivedOof
$out=Resolve-RepoPath $OutDir

foreach($p in @($datasetAbs,$dinoAbs,$rendersAbs,$pythonAbs,$perViewAbs,$archivedOofAbs)){
  if(!(Test-Path $p)){throw "Required path not found: $p"}
}

$renderDirs=(Get-ChildItem $rendersAbs -Directory).Count
$renderPngs=(Get-ChildItem $rendersAbs -Recurse -Filter *.png).Count
if($renderDirs -ne 120 -or $renderPngs -ne 3120){
  throw "Frozen render set mismatch: dirs=$renderDirs pngs=$renderPngs expected 120/3120"
}

New-Item -ItemType Directory -Force -Path $out | Out-Null
$scd=Join-Path $out "SCD_CASES.csv"

Write-Host "SCD PATHS per_view=$perViewAbs archived_oof=$archivedOofAbs out=$out" -ForegroundColor DarkGray
Write-Host "=== R2.5-A-SCD LABEL-FREE EXTRACTION ===" -ForegroundColor Cyan

$extractArgs=@(
  "--dataset-root", $datasetAbs,
  "--renders-root", $rendersAbs,
  "--model-local-dir", $dinoAbs,
  "--per-view-scores", $perViewAbs,
  "--out", $scd
)
& $pythonAbs (Join-Path $root "r2_5_a_scd\extract_scd.py") @extractArgs
if($LASTEXITCODE -ne 0){throw "SCD extraction failed rc=$LASTEXITCODE"}

Write-Host "=== R2.5-A-SCD DIAGNOSTIC ANALYSIS (labels allowed only now) ===" -ForegroundColor Cyan

$analysisArgs=@(
  "--repo-root", $root,
  "--scd", $scd,
  "--archived-oof", $archivedOofAbs,
  "--out-dir", $out
)
& $pythonAbs (Join-Path $root "r2_5_a_scd\analyze_scd.py") @analysisArgs
if($LASTEXITCODE -ne 0){throw "SCD analysis failed rc=$LASTEXITCODE"}

Write-Host "R2.5-A-SCD COMPLETE: $out" -ForegroundColor Green
