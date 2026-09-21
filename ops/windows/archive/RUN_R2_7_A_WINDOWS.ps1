param(
  [string]$XF0Dir = ".\\r2_6_xf0_results",
  [string]$Python = "D:\\I2A\\r1-xpu\\venv\\Scripts\\python.exe",
  [string]$FrozenTable = ".\\inputs\\FROZEN_REVIEW_LABELS_METRICS.csv",
  [string]$OutDir = ".\\r2_7_a_results"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
function Resolve-RepoPath([string]$PathValue) {
  if([System.IO.Path]::IsPathRooted($PathValue)){return [System.IO.Path]::GetFullPath($PathValue)}
  return [System.IO.Path]::GetFullPath((Join-Path $root $PathValue))
}
$xf0=Resolve-RepoPath $XF0Dir
$pythonAbs=Resolve-RepoPath $Python
$frozen=Resolve-RepoPath $FrozenTable
$out=Resolve-RepoPath $OutDir
$pair=Join-Path $xf0 "XFEAT_PAIR_FEASIBILITY.csv"
$xf0Result=Join-Path $xf0 "XF0_RESULT.json"
$xf0Prov=Join-Path $xf0 "XF0_PROVENANCE.json"
$contract=Join-Path $root "contracts\\po_xfeat_mvc_v1.json"
$qgContract=Join-Path $root "contracts\\quality_gate_target_evaluation_v1.json"
foreach($p in @($pythonAbs,$frozen,$pair,$xf0Result,$xf0Prov,$contract,$qgContract)){if(!(Test-Path $p)){throw "Required path not found: $p"}}
if(Test-Path $out){Remove-Item -Recurse -Force $out}
New-Item -ItemType Directory -Force -Path $out | Out-Null
$raw=Join-Path $out "po_xfeat_scores_unlabeled.csv"
$pairOut=Join-Path $out "po_xfeat_pair_scores_unlabeled.csv"
$oof=Join-Path $out "po_xfeat_oof.csv"
$evalDir=Join-Path $out "evaluation"
$resultOut=Join-Path $out "R2_7_A_RESULT.json"
Write-Host "=== R2.7-A PO-XFEAT-MVC-v1 LABEL-FREE SCORE ===" -ForegroundColor Cyan
& $pythonAbs (Join-Path $root "r2_7_a\\score_from_xf0.py") --pair-csv $pair --xf0-result $xf0Result --xf0-provenance $xf0Prov --candidate-contract $contract --out $raw --pair-out $pairOut
if($LASTEXITCODE -ne 0){throw "R2.7-A scoring failed rc=$LASTEXITCODE"}
Write-Host "=== R2.7-A LABEL ATTACH (only after score freeze) ===" -ForegroundColor Cyan
& $pythonAbs (Join-Path $root "r2_4_b\\scripts\\attach_labels.py") --scores $raw --frozen-table $frozen --out $oof
if($LASTEXITCODE -ne 0){throw "R2.7-A label attach failed rc=$LASTEXITCODE"}
Write-Host "=== R2.7-A FROZEN QUALITY-GATE EVALUATION ===" -ForegroundColor Cyan
& $pythonAbs (Join-Path $root "analysis\\quality_gate_eval\\evaluate_selective_gate.py") --predictions $oof --contract $qgContract --out-dir $evalDir
if($LASTEXITCODE -ne 0){throw "R2.7-A evaluation failed rc=$LASTEXITCODE"}
Write-Host "=== R2.7-A ADJUDICATION ===" -ForegroundColor Cyan
& $pythonAbs (Join-Path $root "r2_7_a\\adjudicate_po_xfeat.py") --evaluation (Join-Path $evalDir "QUALITY_GATE_EVAL.json") --provenance ($raw + ".provenance.json") --out $resultOut
if($LASTEXITCODE -ne 0){throw "R2.7-A adjudication failed rc=$LASTEXITCODE"}
Write-Host "R2.7-A COMPLETE: $out" -ForegroundColor Green
