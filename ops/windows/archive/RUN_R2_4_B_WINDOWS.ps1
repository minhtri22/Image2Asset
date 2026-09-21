param(
  [Parameter(Mandatory=$true)][string]$DatasetRoot,
  [string]$ArtifactRoot,
  [string]$CalibrationZip,
  [string]$ReplayZip,
  [string]$DinoModelDir,
  [string]$ExistingRendersDir,
  [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
  [string]$Python = "D:\I2A\r1-xpu\venv\Scripts\python.exe",
  [string]$OutDir = ".\r2_4_b_results",
  [switch]$AllowDownload
)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $MyInvocation.MyCommand.Path
if(!(Test-Path (Join-Path $DatasetRoot "staged500\images"))){throw "Dataset staged500 images not found: $DatasetRoot"}
if(!(Test-Path $Blender)){throw "Blender not found: $Blender"}
if(!$ArtifactRoot -and !$CalibrationZip -and !$ReplayZip){throw "Provide -ArtifactRoot and/or -CalibrationZip/-ReplayZip"}
if($ArtifactRoot -and !(Test-Path $ArtifactRoot)){throw "ArtifactRoot not found: $ArtifactRoot"}
if($CalibrationZip -and !(Test-Path $CalibrationZip)){throw "CalibrationZip not found: $CalibrationZip"}
if($ReplayZip -and !(Test-Path $ReplayZip)){throw "ReplayZip not found: $ReplayZip"}
if($DinoModelDir -and !(Test-Path $DinoModelDir)){throw "DinoModelDir not found: $DinoModelDir"}
if($ExistingRendersDir -and !(Test-Path $ExistingRendersDir)){throw "ExistingRendersDir not found: $ExistingRendersDir"}
if($DinoModelDir -and $AllowDownload){throw "-DinoModelDir and -AllowDownload are mutually exclusive"}
& $Python -c "import torch,transformers,numpy,PIL; print('python ok'); print('torch',torch.__version__); print('transformers',transformers.__version__); print('xpu', hasattr(torch,'xpu') and torch.xpu.is_available())"
if($LASTEXITCODE -ne 0){throw "Python preflight failed"}
$args=@("--repo-root",$root,"--dataset-root",$DatasetRoot,"--blender",$Blender,"--out-dir",$OutDir)
if($ArtifactRoot){$args += @("--artifact-root",$ArtifactRoot)}
if($CalibrationZip){$args += @("--calibration-zip",$CalibrationZip)}
if($ReplayZip){$args += @("--replay-zip",$ReplayZip)}
if($DinoModelDir){$args += @("--model-local-dir",$DinoModelDir)}
if($ExistingRendersDir){$args += @("--existing-renders-dir",$ExistingRendersDir)}
if($AllowDownload){$args += "--allow-download"}
& $Python (Join-Path $root "r2_4_b\scripts\run_r2_4_b.py") @args
if($LASTEXITCODE -ne 0){throw "R2.4-B failed rc=$LASTEXITCODE"}
Write-Host "R2.4-B COMPLETE: $OutDir" -ForegroundColor Green
