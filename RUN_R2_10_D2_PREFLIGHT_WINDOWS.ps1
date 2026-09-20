param(
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$DinoModelDir = "D:\I2A\models\dino-vitb16-f010b059",
  [string]$XFeatRepoDir = $env:I2A_XFEAT_REPO,
  [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
  [string]$Manifest = "D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json"
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
if([string]::IsNullOrWhiteSpace($XFeatRepoDir)){
  $candidates=@(
    "D:\I2A\models\xfeat-e92685f",
    "D:\I2A\accelerated_features",
    "D:\I2A\xfeat\accelerated_features",
    "D:\I2A\models\accelerated_features"
  )
  foreach($c in $candidates){
    Write-Host ("Probe XFeat candidate: " + $c) -ForegroundColor DarkGray
    if((Test-Path (Join-Path $c ".git")) -and (Test-Path (Join-Path $c "weights\xfeat.pt"))){
      $XFeatRepoDir=$c
      Write-Host ("Resolved XFeat repo: " + $XFeatRepoDir) -ForegroundColor Green
      break
    }
  }
}
if([string]::IsNullOrWhiteSpace($XFeatRepoDir)){
  throw "XFeat repo path not resolved. Set I2A_XFEAT_REPO or rerun with -XFeatRepoDir <path>. The required repo must be exact commit e92685f57f8318b18725c5c8c0bd28c7fe188d9a."
}
$preflight=Join-Path $root "r2_10_d2\preflight_d2.py"
$tests=Join-Path $root "r2_10_d2\test_d2_preflight.py"
$audit=Join-Path $root "r2_10_d1_complete_evidence_audit.json"
$aggregate=Join-Path $root "r2_10_d1_resume95_result.json"
$contract=Join-Path $root "contracts\r2_10_d2_label_free_scoring_freeze.json"
$out=Join-Path $root "r2_10_d2_preflight_result.json"

Write-Host "=== R2.10-D2 preflight compile ===" -ForegroundColor Cyan
& $Python -m py_compile $preflight $tests
if($LASTEXITCODE -ne 0){throw "D2 preflight compile FAIL rc=$LASTEXITCODE"}
Write-Host "=== R2.10-D2 preflight contract tests ===" -ForegroundColor Cyan
& $Python $tests
if($LASTEXITCODE -ne 0){throw "D2 preflight tests FAIL rc=$LASTEXITCODE"}
Write-Host "=== R2.10-D2 ZERO-EXECUTION exact-reuse preflight ===" -ForegroundColor Cyan
Write-Host ("XFeat repo: " + $XFeatRepoDir)
& $Python $preflight --audit $audit --aggregate $aggregate --d2-contract $contract --manifest $Manifest --dino-model-dir $DinoModelDir --xfeat-repo $XFeatRepoDir --blender $Blender --python $Python --out $out
$rc=$LASTEXITCODE
if(Test-Path $out){
  Write-Host ("Report: " + $out)
  Write-Host ("SHA256: " + (Get-FileHash $out -Algorithm SHA256).Hash.ToLowerInvariant())
  Get-Content $out -Raw | ConvertFrom-Json |
    Select-Object stage,status,verdict,d2_contract_sha256,d1_audit_sha256,artifact_set_sha256,checks_passed,checks_failed,d2_a_authorized |
    ConvertTo-Json -Depth 5
}
if($rc -ne 0){throw "D2 preflight FAIL. No rendering/scoring is authorized."}
Write-Host "D2 PREFLIGHT PASS. D2-A is still NOT authorized until independent adjudication." -ForegroundColor Green
