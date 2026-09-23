param(
  [ValidateSet("baseline","tripo","both")][string]$Lane = "both",
  [string]$Cases = "all",
  [string]$OutputRoot = "D:\I2A\product_ns_v1\smoke_p0",
  [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
  [string]$TripoModel = "v3.1-20260211",
  [switch]$WithTexture,
  [switch]$SkipStandardizedRender
)
$ErrorActionPreference="Stop";Set-StrictMode -Version Latest
$RepoRoot=(& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)){throw "Cannot resolve repository root."}
Set-Location $RepoRoot
$Branch=(& git branch --show-current).Trim()
if($Branch -ne "research/product-north-star-v1"){throw "Expected branch research/product-north-star-v1, found $Branch"}
$Python="D:\I2A\r1-xpu\venv\Scripts\python.exe";if(-not(Test-Path -LiteralPath $Python)){$Python=(Get-Command python -ErrorAction Stop).Source}
$Runner=Join-Path $RepoRoot "research\current\product_north_star_v1\src\run_product_smoke.py"
$Tests=Join-Path $RepoRoot "research\current\product_north_star_v1\src\test_product_smoke.py"
$Config=Join-Path $RepoRoot "research\current\product_north_star_v1\smoke_cases.json"
$Lib=Join-Path $RepoRoot "research\current\product_north_star_v1\src\product_smoke_lib.py"
$Renderer=Join-Path $RepoRoot "research\archive\r2_4_b\blender\render_neutral_multiview.py"
foreach($p in @($Runner,$Tests,$Config,$Lib,$Renderer)){if(-not(Test-Path -LiteralPath $p)){throw "Required file missing: $p"}}
if($Lane -in @("tripo","both") -and [string]::IsNullOrWhiteSpace($env:TRIPO_API_KEY)){throw "TRIPO_API_KEY is not set. Keep it in environment only."}
Write-Host ""
Write-Host "========================================================================"
Write-Host "IMAGE2ASSET PRODUCT NORTH STAR - P0 SMOKE"
Write-Host "REPO ROOT         : $RepoRoot"
Write-Host "LANE              : $Lane"
Write-Host "CASES             : $Cases"
Write-Host "OUTPUT ROOT       : $OutputRoot"
Write-Host "TRIPO MODEL       : $TripoModel"
Write-Host "TRIPO P0 MODE     : $(if($WithTexture){'TEXTURED_PBR'}else{'GEOMETRY_ONLY'})"
Write-Host "BASELINE POLICY   : REUSE ONLY"
Write-Host "HOLDOUT100        : SEALED"
Write-Host "========================================================================"
& $Python -m py_compile $Lib $Runner $Tests
if($LASTEXITCODE -ne 0){throw "Python compile failed rc=$LASTEXITCODE"}
& $Python $Tests
if($LASTEXITCODE -ne 0){throw "Smoke harness tests failed rc=$LASTEXITCODE"}
$argsList=@($Runner,"--config",$Config,"--cases",$Cases,"--lane",$Lane,"--output-root",$OutputRoot,"--blender",$Blender,"--renderer",$Renderer,"--tripo-model",$TripoModel)
if($WithTexture){$argsList+="--with-texture"}
if($SkipStandardizedRender){$argsList+="--skip-standardized-render"}
& $Python @argsList
$RunExit=$LASTEXITCODE
$Summary=Join-Path $OutputRoot "smoke_summary.json"
if($RunExit -eq 4){
  if(-not(Test-Path -LiteralPath $Summary)){throw "Blocked smoke summary missing: $Summary"}
  $Sha=(Get-FileHash -Algorithm SHA256 -LiteralPath $Summary).Hash.ToLowerInvariant()
  Write-Host ""
  Write-Host "========================================================================"
  Write-Host "RUN/RETURN BLOCKED"
  Write-Host "REASON            : INSUFFICIENT_PROVIDER_CREDIT"
  Write-Host "OUTPUT ROOT       : $OutputRoot"
  Write-Host "PRIMARY ARTIFACT  : $Summary"
  Write-Host "SHA256            : $Sha"
  Write-Host "UPLOAD THIS FILE  : $Summary"
  Write-Host "========================================================================"
  exit 4
}
if($RunExit -ne 0){throw "Product smoke failed rc=$RunExit"}
if(-not(Test-Path -LiteralPath $Summary)){throw "Smoke summary missing: $Summary"}
$Sha=(Get-FileHash -Algorithm SHA256 -LiteralPath $Summary).Hash.ToLowerInvariant()
Write-Host ""
Write-Host "========================================================================"
Write-Host "RUN/RETURN COMPLETE"
Write-Host "OUTPUT ROOT       : $OutputRoot"
Write-Host "PRIMARY ARTIFACT  : $Summary"
Write-Host "SHA256            : $Sha"
Write-Host "UPLOAD THIS FILE  : $Summary"
Write-Host "========================================================================"