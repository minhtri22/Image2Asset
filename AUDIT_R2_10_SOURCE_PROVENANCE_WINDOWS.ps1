param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [string]$OutFile = ".\\r2_10_a_source_provenance_audit.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
function Abs([string]$p){
  if([System.IO.Path]::IsPathRooted($p)){return [System.IO.Path]::GetFullPath($p)}
  return [System.IO.Path]::GetFullPath((Join-Path $root $p))
}
$dataset=Abs $DatasetRoot
$out=Abs $OutFile
if(!(Test-Path $dataset)){throw "DatasetRoot not found: $dataset"}
$images=Join-Path $dataset "staged500\\images"
if(!(Test-Path $images)){throw "staged500 images not found: $images"}

$pngs=Get-ChildItem $images -File -Filter *.png
$rows=@()
foreach($f in $pngs){
  if($f.BaseName -match '^(?<object>.+)__v(?<view>\d{2})$'){
    $rows += [pscustomobject]@{object_id=$Matches.object;view_id=("v"+$Matches.view);file=$f.Name}
  }
}
$objects=$rows | Group-Object object_id | Sort-Object Name
$viewIds=$rows.view_id | Sort-Object -Unique

Push-Location $root
try {
  $historySearch = @(git log --all -S"staged500" --oneline --decorate --no-color 2>$null)
  $allPaths = @(git log --all --name-only --pretty=format: --no-color 2>$null | Where-Object {$_ -match '(?i)(stage|dataset|camera|view|ycb)' } | Sort-Object -Unique)
} finally { Pop-Location }

$metadata = Get-ChildItem $dataset -Recurse -File -ErrorAction SilentlyContinue |
  Where-Object {$_.Extension -in @('.json','.csv','.yaml','.yml','.md','.txt','.py','.ps1')} |
  Select-Object -ExpandProperty FullName

$result=[ordered]@{
  stage="R2.10-A-SOURCE-PROVENANCE-AUDIT"
  dataset_root=$dataset
  staged500_images=$images
  png_count=$pngs.Count
  parsed_case_count=$rows.Count
  object_count=$objects.Count
  view_ids=@($viewIds)
  per_object=@($objects | ForEach-Object {[ordered]@{object_id=$_.Name;count=$_.Count;views=@($_.Group.view_id | Sort-Object)}})
  git_history_staged500_hits=@($historySearch)
  git_history_candidate_paths=@($allPaths)
  dataset_metadata_candidates=@($metadata)
  review_labels_accessed=$false
  holdout_accessed=$false
  generation_performed=$false
}
$result | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 $out
Write-Host "R2.10-A source provenance audit COMPLETE: $out" -ForegroundColor Green
Write-Host "staged500 PNGs=$($pngs.Count) objects=$($objects.Count) view_ids=$($viewIds -join ',')"
