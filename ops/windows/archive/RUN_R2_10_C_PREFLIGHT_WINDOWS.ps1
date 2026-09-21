param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [string]$OutFile = ".\\r2_10_c_preflight.json"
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

$dataset=Abs $DatasetRoot
$out=Abs $OutFile
if(!(Test-Path -LiteralPath $dataset)){throw "DatasetRoot not found: $dataset"}

$objects=@(
  "022_windex_bottle",
  "028_skillet_lid",
  "030_fork",
  "031_spoon",
  "032_knife",
  "033_spatula",
  "038_padlock",
  "040_large_marker",
  "042_adjustable_wrench",
  "043_phillips_screwdriver"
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

$cases=@()
$missing=@()
foreach($obj in $objects){
  $objRoot=Join-Path $dataset ("raw\\"+$obj+"\\"+$obj)
  foreach($v in $views){
    $stem=$v.camera+"_"+$v.angle
    $rgb=Join-Path $objRoot ($stem+".jpg")
    $mask=Join-Path (Join-Path $objRoot "masks") ($stem+"_mask.pbm")
    if(!(Test-Path -LiteralPath $rgb)){$missing += $rgb}
    if(!(Test-Path -LiteralPath $mask)){$missing += $mask}
    $cases += [ordered]@{
      case_id=($obj+"__"+$v.view_id)
      object_id=$obj
      view_id=$v.view_id
      camera=$v.camera
      angle=$v.angle
      source_rgb=$rgb
      source_rgb_exists=(Test-Path -LiteralPath $rgb)
      source_rgb_sha256=$(if(Test-Path -LiteralPath $rgb){Sha256 $rgb}else{$null})
      source_mask=$mask
      source_mask_exists=(Test-Path -LiteralPath $mask)
      source_mask_sha256=$(if(Test-Path -LiteralPath $mask){Sha256 $mask}else{$null})
    }
  }
}

$pass=($missing.Count -eq 0 -and $cases.Count -eq 100)
$result=[ordered]@{
  stage="R2.10-C"
  status="COMPLETE"
  verdict=$(if($pass){"SOURCE_COHORT_PREFLIGHT_PASS"}else{"SOURCE_COHORT_PREFLIGHT_FAIL"})
  dataset_root=$dataset
  identities=@($objects)
  frozen_views=@($views)
  planned_cases=100
  enumerated_cases=$cases.Count
  existing_rgb_count=@($cases | Where-Object {$_.source_rgb_exists}).Count
  existing_mask_count=@($cases | Where-Object {$_.source_mask_exists}).Count
  missing_paths=@($missing)
  cases=@($cases)
  review_labels_accessed=$false
  gt_utility_metrics_accessed=$false
  holdout_accessed=$false
  generation_performed=$false
  substitution_performed=$false
}
$result | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 $out
Write-Host ($result | ConvertTo-Json -Depth 4)
if(!$pass){throw "R2.10-C preflight FAIL: $($missing.Count) required source paths missing"}
Write-Host "R2.10-C SOURCE_COHORT_PREFLIGHT_PASS: $out" -ForegroundColor Green
