param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [string]$OutFile = ".\\r2_10_b_source_contract_reconstruction.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
function Abs([string]$p){
  if([System.IO.Path]::IsPathRooted($p)){return [System.IO.Path]::GetFullPath($p)}
  return [System.IO.Path]::GetFullPath((Join-Path $root $p))
}
function Sha256([string]$p){
  return (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLowerInvariant()
}
function ReadJson([string]$p){
  if(!(Test-Path -LiteralPath $p)){throw "Required provenance file not found: $p"}
  return (Get-Content -Raw -LiteralPath $p | ConvertFrom-Json)
}
function Rel([string]$base,[string]$path){
  # Windows PowerShell 5.1 / older .NET compatibility:
  # System.IO.Path.GetRelativePath is not available there.
  $baseFull=[System.IO.Path]::GetFullPath($base)
  $pathFull=[System.IO.Path]::GetFullPath($path)
  $sep=[System.IO.Path]::DirectorySeparatorChar
  if(!$baseFull.EndsWith([string]$sep)){
    $baseFull=$baseFull+[string]$sep
  }
  $baseUri=New-Object System.Uri($baseFull)
  $pathUri=New-Object System.Uri($pathFull)
  $relUri=$baseUri.MakeRelativeUri($pathUri)
  $rel=[System.Uri]::UnescapeDataString($relUri.ToString())
  return $rel.Replace('/',[string]$sep)
}

$dataset=Abs $DatasetRoot
$out=Abs $OutFile
$stagedRoot=Join-Path $dataset "staged500"
$manifestPath=Join-Path $stagedRoot "manifest.json"
$downloadPath=Join-Path $dataset "DOWNLOAD_PROVENANCE.json"
$imagesPath=Join-Path $stagedRoot "images"

if(!(Test-Path -LiteralPath $imagesPath)){throw "staged500 images not found: $imagesPath"}
$manifest=ReadJson $manifestPath
$download=ReadJson $downloadPath

$fresh=@(
  "010_potted_meat_can",
  "014_lemon",
  "015_peach",
  "017_orange",
  "021_bleach_cleanser",
  "022_windex_bottle",
  "028_skillet_lid",
  "030_fork",
  "031_spoon",
  "032_knife"
)

$staged=Get-ChildItem -LiteralPath $imagesPath -File -Filter *.png | Sort-Object Name
$parsed=@()
foreach($f in $staged){
  if($f.BaseName -match '^(?<object>.+)__v(?<view>\d{2})$'){
    $parsed += [pscustomobject]@{
      object_id=$Matches.object
      view_id=("v"+$Matches.view)
      staged_file=$f.Name
      staged_sha256=(Sha256 $f.FullName)
    }
  }
}

$rawMeta=@()
$rawInventory=@()
foreach($obj in $fresh){
  $rawRoot=Join-Path $dataset "raw"
  $objDir=Join-Path $rawRoot $obj
  $processed=Join-Path $objDir ".berkeley_processed.complete.json"
  $rgbd=Join-Path $objDir ".berkeley_rgbd.complete.json"
  $rawMeta += [ordered]@{
    object_id=$obj
    object_dir_exists=(Test-Path -LiteralPath $objDir)
    processed_metadata_path=$processed
    processed_metadata_exists=(Test-Path -LiteralPath $processed)
    processed_metadata_sha256=$(if(Test-Path -LiteralPath $processed){Sha256 $processed}else{$null})
    processed_metadata=$(if(Test-Path -LiteralPath $processed){ReadJson $processed}else{$null})
    rgbd_metadata_path=$rgbd
    rgbd_metadata_exists=(Test-Path -LiteralPath $rgbd)
    rgbd_metadata_sha256=$(if(Test-Path -LiteralPath $rgbd){Sha256 $rgbd}else{$null})
    rgbd_metadata=$(if(Test-Path -LiteralPath $rgbd){ReadJson $rgbd}else{$null})
  }
  if(Test-Path -LiteralPath $objDir){
    $files=Get-ChildItem -LiteralPath $objDir -Recurse -File -ErrorAction SilentlyContinue | Sort-Object FullName
    $candidate=$files | Where-Object {
      $_.Name -match '(?i)(rgb|color|pose|frame|image|mask)' -or
      $_.Extension -match '(?i)\.(png|jpg|jpeg|tif|tiff)$'
    }
    $rawInventory += [ordered]@{
      object_id=$obj
      total_files=$files.Count
      candidate_source_files_count=$candidate.Count
      candidate_source_relative_paths=@($candidate | Select-Object -First 500 | ForEach-Object {Rel $objDir $_.FullName})
      inventory_truncated=($candidate.Count -gt 500)
    }
  }
}

# Preserve manifest/provenance as structured JSON objects and also expose flattened string evidence
# useful for discovering frame/path keys without modifying source files.
$manifestText=Get-Content -Raw -LiteralPath $manifestPath
$downloadText=Get-Content -Raw -LiteralPath $downloadPath
$manifestTokens=[regex]::Matches($manifestText,'(?i)[^"\r\n]{0,80}(frame|rgb|image|source|path|view|camera)[^"\r\n]{0,160}') |
  ForEach-Object {$_.Value.Trim()} | Sort-Object -Unique
$downloadTokens=[regex]::Matches($downloadText,'(?i)[^"\r\n]{0,80}(url|source|version|commit|dataset|berkeley)[^"\r\n]{0,160}') |
  ForEach-Object {$_.Value.Trim()} | Sort-Object -Unique

$result=[ordered]@{
  stage="R2.10-B-SOURCE-VIEW-CONTRACT-RECONSTRUCTION"
  dataset_root=$dataset
  staged500_manifest_path=$manifestPath
  staged500_manifest_sha256=(Sha256 $manifestPath)
  staged500_manifest=$manifest
  download_provenance_path=$downloadPath
  download_provenance_sha256=(Sha256 $downloadPath)
  download_provenance=$download
  staged_png_count=$staged.Count
  parsed_staged_case_count=$parsed.Count
  staged_cases=@($parsed)
  manifest_keyword_evidence=@($manifestTokens)
  download_keyword_evidence=@($downloadTokens)
  fresh_identity_raw_completion_metadata=@($rawMeta)
  fresh_identity_raw_inventory=@($rawInventory)
  review_labels_accessed=$false
  gt_utility_metrics_accessed=$false
  holdout_accessed=$false
  generation_performed=$false
  adjudication="PENDING_CHATGPT_AUDIT"
}
$result | ConvertTo-Json -Depth 30 | Set-Content -Encoding UTF8 $out
Write-Host "R2.10-B reconstruction evidence COMPLETE: $out" -ForegroundColor Green
Write-Host "staged PNGs=$($staged.Count) parsed=$($parsed.Count)"
Write-Host "NO images generated. NO labels/holdout accessed."
