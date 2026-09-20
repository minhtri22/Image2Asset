param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [string]$OutFile = ".\\r2_10_c1_availability_audit.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
function Abs([string]$p){
  if([System.IO.Path]::IsPathRooted($p)){return [System.IO.Path]::GetFullPath($p)}
  return [System.IO.Path]::GetFullPath((Join-Path $root $p))
}
$dataset=Abs $DatasetRoot
$out=Abs $OutFile
if(!(Test-Path -LiteralPath $dataset)){throw "DatasetRoot not found: $dataset"}

$objects=@(
"022_windex_bottle","028_skillet_lid","030_fork","031_spoon","032_knife","033_spatula",
"038_padlock","040_large_marker","042_adjustable_wrench","043_phillips_screwdriver",
"044_flat_screwdriver","051_large_clamp","052_extra_large_clamp","054_softball","055_baseball",
"056_tennis_ball","057_racquetball","058_golf_ball","059_chain","061_foam_brick",
"062_dice","071_nine_hole_peg_test","077_rubiks_cube"
)
$views=@(
  [pscustomobject]@{view_id="v00";camera="NP1";angle=0},
  [pscustomobject]@{view_id="v02";camera="NP1";angle=180},
  [pscustomobject]@{view_id="v04";camera="NP2";angle=0},
  [pscustomobject]@{view_id="v06";camera="NP2";angle=180},
  [pscustomobject]@{view_id="v08";camera="NP3";angle=0},
  [pscustomobject]@{view_id="v10";camera="NP3";angle=180},
  [pscustomobject]@{view_id="v12";camera="NP4";angle=0},
  [pscustomobject]@{view_id="v14";camera="NP4";angle=180},
  [pscustomobject]@{view_id="v16";camera="NP5";angle=0},
  [pscustomobject]@{view_id="v18";camera="NP5";angle=180}
)

$rawRoot=Join-Path $dataset "raw"
$actualTopDirs=@()
if(Test-Path -LiteralPath $rawRoot){
  $actualTopDirs=@(Get-ChildItem -LiteralPath $rawRoot -Directory -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -ExpandProperty Name)
}

$rows=@()
foreach($obj in $objects){
  $parent=Join-Path $rawRoot $obj
  $nested=Join-Path $parent $obj
  $rgbCount=0
  $maskCount=0
  $missing=@()
  foreach($v in $views){
    $stem=$v.camera+"_"+$v.angle
    $rgb=Join-Path $nested ($stem+".jpg")
    $mask=Join-Path (Join-Path $nested "masks") ($stem+"_mask.pbm")
    if(Test-Path -LiteralPath $rgb){$rgbCount++}else{$missing += $rgb}
    if(Test-Path -LiteralPath $mask){$maskCount++}else{$missing += $mask}
  }
  $childDirs=@()
  if(Test-Path -LiteralPath $parent){
    $childDirs=@(Get-ChildItem -LiteralPath $parent -Directory -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -ExpandProperty Name)
  }
  $rows += [ordered]@{
    object_id=$obj
    parent_dir_exists=(Test-Path -LiteralPath $parent)
    nested_object_dir_exists=(Test-Path -LiteralPath $nested)
    parent_child_dirs=@($childDirs)
    rgb_present=$rgbCount
    masks_present=$maskCount
    fully_available=($rgbCount -eq 10 -and $maskCount -eq 10)
    missing_path_count=$missing.Count
    missing_paths=@($missing)
    processed_completion_exists=(Test-Path -LiteralPath (Join-Path $parent ".berkeley_processed.complete.json"))
    rgbd_completion_exists=(Test-Path -LiteralPath (Join-Path $parent ".berkeley_rgbd.complete.json"))
  }
}

$available=@($rows | Where-Object {$_.fully_available} | Select-Object -ExpandProperty object_id)
$selected=@()
if($available.Count -ge 10){$selected=@($available | Select-Object -First 10)}
$verdict=$(if($available.Count -ge 10){"AVAILABILITY_SUFFICIENT_FOR_DETERMINISTIC_REALLOCATION"}else{"AVAILABILITY_INSUFFICIENT_DATA_ACQUISITION_REQUIRED"})

$result=[ordered]@{
  stage="R2.10-C1"
  status="COMPLETE"
  verdict=$verdict
  dataset_root=$dataset
  raw_root=$rawRoot
  actual_raw_top_level_directories=@($actualTopDirs)
  eligible_identity_count=$objects.Count
  frozen_views=@($views)
  identity_availability=@($rows)
  fully_available_identities=@($available)
  fully_available_count=$available.Count
  deterministic_selection_if_authorized=@($selected)
  generation_performed=$false
  downloads_performed=$false
  substitutions_performed=$false
  review_labels_accessed=$false
  gt_utility_metrics_accessed=$false
  holdout_accessed=$false
  reallocation_performed=$false
}
$result | ConvertTo-Json -Depth 12 | Set-Content -Encoding UTF8 $out
Write-Host ($result | Select-Object stage,status,verdict,eligible_identity_count,fully_available_count,deterministic_selection_if_authorized | ConvertTo-Json -Depth 4)
Write-Host "R2.10-C1 audit COMPLETE: $out" -ForegroundColor Green
