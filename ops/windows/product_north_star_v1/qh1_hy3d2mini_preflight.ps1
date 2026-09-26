[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$HyRoot = "D:\I2A\product_ns_v1\hy3d2mini"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\..\.."))
} else {
    $RepoRoot = [IO.Path]::GetFullPath($RepoRoot)
}

$ExpectedBranch = "research/product-north-star-v1"
$LockPath = Join-Path $RepoRoot "research\current\product_north_star_v1\QH1_HY3D2MINI_PREFLIGHT_LOCK.json"
$ReqPath = Join-Path $RepoRoot "research\current\product_north_star_v1\QH1_HY3D2MINI_PREFLIGHT_REQUIREMENTS.txt"
$Probe = Join-Path $RepoRoot "research\current\product_north_star_v1\qh1_hy3d2mini_preflight_probe.py"
$EvidencePath = Join-Path $RepoRoot "evidence\product_north_star_v1\qh1_hy3d2mini_preflight.json"

$lock = Get-Content -LiteralPath $LockPath -Raw | ConvertFrom-Json
if ($lock.status -ne "STATIC_PACKAGE_REVIEW_PASS_LOCAL_EXECUTION_AUTHORIZED") { throw "Preflight package not authorized." }
if ([bool]$lock.boundaries.exact_six_authorized) { throw "Exact-six must remain unauthorized during preflight." }
if ($lock.boundaries.holdout100 -ne "SEALED") { throw "Holdout boundary drift." }

$branch = ((& git -C $RepoRoot rev-parse --abbrev-ref HEAD) | Out-String).Trim()
if ($branch -ne $ExpectedBranch) { throw "Wrong branch: $branch" }
$repoHead = ((& git -C $RepoRoot rev-parse HEAD) | Out-String).Trim()

$sourceRepo = Join-Path $HyRoot "repo"
$venv = Join-Path $HyRoot "venv"
$modelsRoot = Join-Path $HyRoot "models"
$metaRoot = Join-Path $HyRoot "preflight_meta"
$operatorOut = Join-Path $metaRoot "operator_qual.json"
$downloadOut = Join-Path $metaRoot "model_materialization.json"
$runtimeOut = Join-Path $metaRoot "runtime_probe.json"

New-Item -ItemType Directory -Path $HyRoot,$modelsRoot,$metaRoot -Force | Out-Null

function Get-HostSnapshot {
    $driveLetter = ([IO.Path]::GetPathRoot($HyRoot)).Substring(0,1)
    $drive = Get-PSDrive -Name $driveLetter
    $os = Get-CimInstance Win32_OperatingSystem
    return [ordered]@{
        disk_free_bytes = [int64]$drive.Free
        disk_used_bytes = [int64]$drive.Used
        total_ram_bytes = [int64]$os.TotalVisibleMemorySize * 1KB
        available_ram_bytes = [int64]$os.FreePhysicalMemory * 1KB
    }
}

function Write-FinalAndExit(
    [string]$Verdict,
    [string]$Classification,
    [string]$Detail,
    [bool]$KillCandidate,
    [int]$ExitCode
) {
    $final = [ordered]@{
        schema_version = 1
        project = "Image2Asset"
        stage = "QH1_HY3D2MINI_ZERO_GENERATION_PREFLIGHT"
        timestamp_utc = [DateTime]::UtcNow.ToString("o")
        verdict = $Verdict
        classification = $Classification
        detail = $Detail
        kill_candidate = $KillCandidate
        repo_head = $repoHead
        branch = $branch
        candidate = $lock.candidate
        host_initial = $script:hostInitial
        host_final = Get-HostSnapshot
        source = $script:sourceEvidence
        environment = $script:environmentEvidence
        operator_qualification = $script:operatorEvidence
        model_materialization = $script:downloadEvidence
        runtime_probe = $script:runtimeEvidence
        exact_six_eligible = ($Verdict -eq $lock.decision.pass_verdict)
        exact_six_authorized = $false
        exact_six_requires_formal_close = $true
        exact_six_generation_attempted = $false
        quality_generation_attempted = $false
        noncohort_runtime_microprobe_attempted = ($null -ne $script:runtimeEvidence)
        glb_materialized = $false
        qh2_qh3_qh4_opened = $false
        holdout100 = "SEALED"
    }
    $final | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $EvidencePath -Encoding UTF8
    Write-Host ""
    Write-Host ("VERDICT={0}" -f $Verdict)
    Write-Host ("CLASSIFICATION={0}" -f $Classification)
    Write-Host ("KILL_CANDIDATE={0}" -f $KillCandidate.ToString().ToLowerInvariant())
    Write-Host ("EVIDENCE={0}" -f $EvidencePath)
    Write-Host "EXACT_SIX_AUTHORIZED=false"
    Write-Host "HOLDOUT100=SEALED"
    exit $ExitCode
}

function Invoke-NativeChecked([scriptblock]$Command,[string]$Failure) {
    $saved = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        & $Command
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $saved
    }
    if ($code -ne 0) { throw $Failure }
}

$script:sourceEvidence = $null
$script:environmentEvidence = $null
$script:operatorEvidence = $null
$script:downloadEvidence = $null
$script:runtimeEvidence = $null
$script:hostInitial = Get-HostSnapshot

if ($script:hostInitial.total_ram_bytes -lt [int64]$lock.resource_gates.min_total_ram_bytes) {
    Write-FinalAndExit $lock.decision.kill_verdict "KILL_RESOURCE_TOTAL_RAM" "Total physical RAM is below the prelocked 24 GiB boundary." $true 20
}
if ($script:hostInitial.disk_free_bytes -lt [int64]$lock.resource_gates.min_free_disk_before_setup_bytes) {
    Write-FinalAndExit $lock.decision.kill_verdict "KILL_RESOURCE_DISK_BEFORE_SETUP" "Free disk is below the prelocked 8 GiB setup boundary." $true 21
}

# Source acquisition is infrastructure. Transport failure blocks the preflight but does not adjudicate the candidate.
try {
    if (-not (Test-Path -LiteralPath (Join-Path $sourceRepo ".git") -PathType Container)) {
        if (Test-Path -LiteralPath $sourceRepo) { Remove-Item -LiteralPath $sourceRepo -Recurse -Force }
        Invoke-NativeChecked { git clone --filter=blob:none --no-checkout "https://github.com/Tencent-Hunyuan/Hunyuan3D-2.git" $sourceRepo } "source clone failed"
    }
    Invoke-NativeChecked { git -C $sourceRepo fetch --depth 1 origin $lock.candidate.source_commit } "source fetch failed"
    Invoke-NativeChecked { git -C $sourceRepo checkout --detach $lock.candidate.source_commit } "source checkout failed"
    Invoke-NativeChecked { git -C $sourceRepo reset --hard $lock.candidate.source_commit } "source reset failed"
    Invoke-NativeChecked { git -C $sourceRepo clean -fdx } "source clean failed"
} catch {
    Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_SOURCE_TRANSPORT" $_.Exception.Message $false 30
}

$sourceHead = ((& git -C $sourceRepo rev-parse HEAD) | Out-String).Trim()
if ($sourceHead -ne [string]$lock.candidate.source_commit) {
    Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_SOURCE_PROVENANCE" "Source commit drift: $sourceHead" $false 31
}

$blobChecks = [ordered]@{}
foreach ($prop in $lock.source_blob_guards.PSObject.Properties) {
    $path = [string]$prop.Name
    $expected = [string]$prop.Value
    $actual = ((& git -C $sourceRepo hash-object $path) | Out-String).Trim()
    $blobChecks[$path] = [ordered]@{ expected=$expected; actual=$actual; pass=($actual -eq $expected) }
    if ($actual -ne $expected) {
        $script:sourceEvidence = [ordered]@{ source_commit=$sourceHead; blob_checks=$blobChecks }
        Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_SOURCE_BLOB_DRIFT" "Source blob drift: $path" $false 32
    }
}
$status = ((& git -C $sourceRepo status --porcelain) | Out-String).Trim()
if (-not [string]::IsNullOrWhiteSpace($status)) {
    Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_SOURCE_DIRTY" "Dedicated source checkout is not clean." $false 33
}
$demoBlob = ((& git -C $sourceRepo rev-parse "HEAD:assets/demo.png") | Out-String).Trim()
$script:sourceEvidence = [ordered]@{
    source_commit = $sourceHead
    clean = $true
    blob_checks = $blobChecks
    upstream_demo_git_blob = $demoBlob
}

# Isolated Python 3.12 environment.
if (-not (Test-Path -LiteralPath (Join-Path $venv "Scripts\python.exe") -PathType Leaf)) {
    $bootstrap = $null
    $pyCmd = Get-Command py -ErrorAction SilentlyContinue
    if ($null -ne $pyCmd) {
        $saved = $ErrorActionPreference
        try {
            $ErrorActionPreference = "Continue"
            & py -3.12 -c "import sys; print(sys.version)"
            if ($LASTEXITCODE -eq 0) { $bootstrap = @("py","-3.12") }
        } finally { $ErrorActionPreference = $saved }
    }
    if ($null -eq $bootstrap) {
        $preserved = "D:\I2A\product_ns_v1\sf3d\venv\Scripts\python.exe"
        if (-not (Test-Path -LiteralPath $preserved -PathType Leaf)) {
            Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_PYTHON_BOOTSTRAP" "Python 3.12 bootstrap unavailable." $false 40
        }
        $v = ((& $preserved -c "import sys; print('.'.join(map(str,sys.version_info[:3])))") | Out-String).Trim()
        if (-not $v.StartsWith("3.12.")) {
            Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_PYTHON_BOOTSTRAP" "Preserved Python is not 3.12: $v" $false 41
        }
        $bootstrap = @($preserved)
    }
    try {
        if ($bootstrap.Count -eq 2) {
            Invoke-NativeChecked { & $bootstrap[0] $bootstrap[1] -m venv $venv } "venv creation failed"
        } else {
            Invoke-NativeChecked { & $bootstrap[0] -m venv $venv } "venv creation failed"
        }
    } catch {
        Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_VENV_CREATION" $_.Exception.Message $false 42
    }
}

$python = Join-Path $venv "Scripts\python.exe"
try {
    Invoke-NativeChecked { & $python -m pip install --disable-pip-version-check --retries 5 --timeout 60 --no-cache-dir "pip==24.3.1" "setuptools==75.1.0" "wheel==0.44.0" } "pip bootstrap failed"

    $saved = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        & $python -m pip install --disable-pip-version-check --retries 5 --timeout 60 --no-cache-dir "torch==2.4.0" "torchvision==0.19.0" --index-url "https://download.pytorch.org/whl/cpu"
        $torchExit = $LASTEXITCODE
    } finally { $ErrorActionPreference = $saved }
    if ($torchExit -ne 0) {
        Write-Host "Official CPU index failed; trying exact-version PyPI Windows wheel fallback." -ForegroundColor Yellow
        Invoke-NativeChecked { & $python -m pip install --disable-pip-version-check --retries 5 --timeout 60 --no-cache-dir "torch==2.4.0" "torchvision==0.19.0" --index-url "https://pypi.org/simple" } "torch install failed"
    }

    Invoke-NativeChecked { & $python -m pip install --disable-pip-version-check --retries 5 --timeout 60 --no-cache-dir -r $ReqPath } "shape-only dependency install failed"
    Invoke-NativeChecked { & $python -m pip check } "pip dependency check failed"
} catch {
    Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_DEPENDENCY_INSTALL" $_.Exception.Message $false 43
}

$pythonVersion = ((& $python -c "import sys; print('.'.join(map(str,sys.version_info[:3])))") | Out-String).Trim()
$script:environmentEvidence = [ordered]@{
    python = $pythonVersion
    venv = $venv
    requirements = $lock.dependency_lock.requirements_file
    torch_target = "2.4.0+cpu semantics"
    shape_only = $true
    texture_stack_installed = $false
}

# Operator/import qualification happens before the 3.82 GB model download.
$saved = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    & $python $Probe operator --source-repo $sourceRepo --output $operatorOut
    $operatorExit = $LASTEXITCODE
} finally { $ErrorActionPreference = $saved }
if (Test-Path -LiteralPath $operatorOut) {
    $script:operatorEvidence = Get-Content -LiteralPath $operatorOut -Raw | ConvertFrom-Json
}
if ($operatorExit -ne 0 -or $null -eq $script:operatorEvidence -or $script:operatorEvidence.verdict -ne "PASS") {
    Write-FinalAndExit $lock.decision.kill_verdict "KILL_WINDOWS_CPU_OPERATOR_OR_DEPENDENCY_CLOSURE" "Shape import/operator qualification failed." $true 50
}

$beforeModel = Get-HostSnapshot
if ($beforeModel.disk_free_bytes -lt [int64]$lock.resource_gates.min_free_disk_before_model_download_bytes) {
    Write-FinalAndExit $lock.decision.kill_verdict "KILL_RESOURCE_DISK_BEFORE_MODEL" "Free disk is below the prelocked 6 GiB model-materialization boundary." $true 51
}

# Exact immutable model acquisition; direct file download only, no snapshot repo checkout.
$saved = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    & $python $Probe download --lock $LockPath --models-root $modelsRoot --output $downloadOut
    $downloadExit = $LASTEXITCODE
} finally { $ErrorActionPreference = $saved }
if (Test-Path -LiteralPath $downloadOut) {
    $script:downloadEvidence = Get-Content -LiteralPath $downloadOut -Raw | ConvertFrom-Json
}
if ($downloadExit -ne 0 -or $null -eq $script:downloadEvidence -or $script:downloadEvidence.verdict -ne "PASS") {
    $detail = if ($null -ne $script:downloadEvidence) { [string]$script:downloadEvidence.error } else { "model materialization failed without evidence" }
    Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_MODEL_TRANSPORT_OR_PROVENANCE" $detail $false 60
}

$afterModel = Get-HostSnapshot
if ($afterModel.disk_free_bytes -lt [int64]$lock.resource_gates.min_free_disk_after_model_download_bytes) {
    Write-FinalAndExit $lock.decision.kill_verdict "KILL_RESOURCE_DISK_AFTER_MODEL" "Less than 2 GiB free remains after model materialization." $true 61
}
if ($afterModel.available_ram_bytes -lt [int64]$lock.resource_gates.min_available_ram_before_runtime_bytes) {
    Write-FinalAndExit $lock.decision.blocked_verdict "BLOCKED_HOST_MEMORY_PRESSURE" "Available RAM is below 12 GiB before runtime qualification; close other workloads and rerun." $false 62
}

# Deep offline runtime qualification. The probe itself hard-denies socket connections.
$saved = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    & $python $Probe runtime --lock $LockPath --source-repo $sourceRepo --models-root $modelsRoot --output $runtimeOut
    $runtimeExit = $LASTEXITCODE
} finally { $ErrorActionPreference = $saved }
if (Test-Path -LiteralPath $runtimeOut) {
    $script:runtimeEvidence = Get-Content -LiteralPath $runtimeOut -Raw | ConvertFrom-Json
}

if ($runtimeExit -eq 124) {
    Write-FinalAndExit $lock.decision.kill_verdict "KILL_RUNTIME_WATCHDOG_TIMEOUT" "Offline runtime qualification exceeded the hard watchdog." $true 70
}
if ($runtimeExit -ne 0 -or $null -eq $script:runtimeEvidence -or $script:runtimeEvidence.verdict -ne "PASS") {
    $detail = if ($null -ne $script:runtimeEvidence) {
        if ($null -ne $script:runtimeEvidence.failed_checks) { "Failed checks: " + (($script:runtimeEvidence.failed_checks) -join ", ") }
        elseif ($null -ne $script:runtimeEvidence.error) { [string]$script:runtimeEvidence.error }
        else { "runtime qualification failed" }
    } else { "runtime qualification failed without evidence" }
    Write-FinalAndExit $lock.decision.kill_verdict "KILL_LOCAL_CPU_RUNTIME_FEASIBILITY" $detail $true 71
}

Write-FinalAndExit $lock.decision.pass_verdict "PASS_LOCAL_CPU_RUNTIME_FEASIBILITY" "All prelocked blocking checks passed. Exact-six is eligible only after formal close." $false 0
