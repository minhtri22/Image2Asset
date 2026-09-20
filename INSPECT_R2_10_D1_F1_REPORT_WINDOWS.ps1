param(
  [string]$Report = ".\r2_10_d1_f1_failure_forensics.json"
)
$ErrorActionPreference="Stop"
$path=(Resolve-Path -LiteralPath $Report).Path
$sha=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
$r=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
Write-Host "=== R2.10-D1-F1 existing report inspection ===" -ForegroundColor Cyan
Write-Host ("Report: " + $path)
Write-Host ("SHA256: " + $sha)
Write-Host ("Verdict: " + $r.verdict)
Write-Host "=== Non-PASS gating checks ===" -ForegroundColor Yellow
$bad=@($r.checks | Where-Object { $_.status -ne "PASS" })
if($bad.Count -eq 0){
  Write-Host "(none)"
}else{
  $bad | ConvertTo-Json -Depth 12
}
Write-Host "=== Failed D1_CASE summary ===" -ForegroundColor Cyan
$r.failed_case | ConvertTo-Json -Depth 12
Write-Host "=== Failed reconstruction files ===" -ForegroundColor Cyan
$r.failed_files | ConvertTo-Json -Depth 12
Write-Host "=== Post-failure runtime probe ===" -ForegroundColor Cyan
$r.post_failure_runtime_probe | ConvertTo-Json -Depth 12
Write-Host "=== Windows events ===" -ForegroundColor Cyan
$r.windows_events | ConvertTo-Json -Depth 12
Write-Host "=== Governance ===" -ForegroundColor Cyan
$r.governance | ConvertTo-Json -Depth 8
Write-Host ("Retry authorized: " + $r.retry_authorized)
