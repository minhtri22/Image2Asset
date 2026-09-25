[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$Sf3dRoot = "D:\I2A\product_ns_v1\sf3d"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ExpectedBranch = "research/product-north-star-v1"
$SourceRepo = "https://github.com/Stability-AI/stable-fast-3d"
$SourceCommit = "ff21fc491b4dc5314bf6734c7c0dabd86b5f5bb2"
$ModelRepo = "stabilityai/stable-fast-3d"
$CohortRelative = "research\current\product_north_star_v1\QH1_SF3D_COHORT.json"
$EvidenceRelative = "evidence\product_north_star_v1\qh1_sf3d_preflight.json"
$MinDiskGb = 12.0
$MinRamGb = 16.0

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\..\.."))
} else {
    $RepoRoot = [IO.Path]::GetFullPath($RepoRoot)
}

$Checks = @()
$InputEvidence = @()

function Add-Check {
    param(
        [string]$Name,
        [bool]$Passed,
        [bool]$Blocking,
        [string]$Detail,
        [object]$Data = $null
    )
    $script:Checks += [pscustomobject]@{
        name = $Name
        passed = $Passed
        blocking = $Blocking
        detail = $Detail
        data = $Data
    }
}

function Get-StringSha256 {
    param([string]$Text)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [Text.Encoding]::UTF8.GetBytes($Text)
        return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace("-", "").ToLowerInvariant()
    } finally {
        $sha.Dispose()
    }
}

function Get-WebText {
    param([string]$Uri, [hashtable]$Headers = @{})
    $response = Invoke-WebRequest -Uri $Uri -Headers $Headers -UseBasicParsing
    return [string]$response.Content
}

function Enable-Tls12 {
    try {
        [Net.ServicePointManager]::SecurityProtocol =
            [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch {
        # Best-effort only. A curl fallback below is used for authenticated HF GETs.
    }
}

function Get-HfResolveStatus {
    param(
        [string]$Uri,
        [hashtable]$Headers
    )

    Enable-Tls12
    $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
    if ($null -eq $curl) {
        return [pscustomobject]@{ status=$null; ok=$false; detail="curl.exe unavailable for no-follow authorization probe" }
    }

    $headerPayload = (($Headers.GetEnumerator() | ForEach-Object {
        "$($_.Key): $($_.Value)"
    }) -join "`n") + "`n"

    $savedErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $probe = (($headerPayload | & $curl.Source --silent --show-error --output NUL --dump-header - --max-redirs 0 --http1.1 --tlsv1.2 --ssl-no-revoke --header "@-" $Uri 2>&1) | Out-String)
        $exitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $savedErrorActionPreference
    }

    $status = $null
    foreach ($line in ($probe -split "`r?`n")) {
        if ($line -match '^HTTP/\S+\s+(\d{3})') {
            $status = [int]$Matches[1]
            break
        }
    }

    return [pscustomobject]@{
        status = $status
        ok = ($exitCode -eq 0 -and $null -ne $status)
        detail = ("exit={0} status={1}" -f $exitCode, $status)
    }
}

function Get-AuthenticatedWebText {
    param(
        [string]$Uri,
        [hashtable]$Headers
    )

    Enable-Tls12

    $powerShellError = $null
    try {
        $response = Invoke-WebRequest -Uri $Uri -Headers $Headers -UseBasicParsing
        return [string]$response.Content
    } catch {
        $powerShellError = $_.Exception.Message
    }

    $curlError = $null
    $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
    if ($null -ne $curl) {
        $headerPayload = (($Headers.GetEnumerator() | ForEach-Object {
            "$($_.Key): $($_.Value)"
        }) -join "`n") + "`n"

        $savedErrorActionPreference = $ErrorActionPreference
        try {
            # Native stderr must be captured as evidence, not promoted to a terminating
            # PowerShell error before the Python fallback gets a chance to run.
            $ErrorActionPreference = "Continue"
            $curlOutput = (($headerPayload | & $curl.Source --silent --show-error --fail --location --http1.1 --tlsv1.2 --ssl-no-revoke --retry 2 --retry-delay 1 --retry-all-errors --header "@-" $Uri 2>&1) | Out-String)
            $curlExit = $LASTEXITCODE
        } finally {
            $ErrorActionPreference = $savedErrorActionPreference
        }
        if ($curlExit -eq 0) {
            return $curlOutput
        }
        $curlError = "curl.exe exit=$curlExit detail=$($curlOutput.Trim())"
    } else {
        $curlError = "curl.exe unavailable"
    }

    $pythonError = $null
    if (-not [string]::IsNullOrWhiteSpace($pythonExe) -and (Test-Path -LiteralPath $pythonExe)) {
        $pythonCode = @'
import os, ssl, sys, urllib.request, urllib.error
uri = sys.argv[1]
token = os.environ.get("HF_TOKEN", "")
req = urllib.request.Request(uri)
if token:
    req.add_header("Authorization", "Bearer " + token)
req.add_header("User-Agent", "Image2Asset-QH1-SF3D-Preflight")
ctx = ssl.create_default_context()
ctx.minimum_version = ssl.TLSVersion.TLSv1_2
try:
    with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
        sys.stdout.buffer.write(r.read())
except urllib.error.HTTPError as e:
    sys.stderr.write("HTTP %s %s" % (e.code, e.reason))
    sys.exit(22)
except Exception as e:
    sys.stderr.write("%s: %s" % (type(e).__name__, e))
    sys.exit(35)
'@
        $tmpPy = Join-Path ([IO.Path]::GetTempPath()) ("i2a_qh1_hf_" + [Guid]::NewGuid().ToString("N") + ".py")
        $savedErrorActionPreference = $ErrorActionPreference
        try {
            [IO.File]::WriteAllText($tmpPy, $pythonCode, [Text.UTF8Encoding]::new($false))
            $ErrorActionPreference = "Continue"
            $pythonOutput = ((& $pythonExe $tmpPy $Uri 2>&1) | Out-String)
            $pythonExit = $LASTEXITCODE
        } finally {
            $ErrorActionPreference = $savedErrorActionPreference
            Remove-Item -LiteralPath $tmpPy -Force -ErrorAction SilentlyContinue
        }
        if ($pythonExit -eq 0) {
            return $pythonOutput
        }
        $pythonError = "python urllib exit=$pythonExit detail=$($pythonOutput.Trim())"
    } else {
        $pythonError = "python fallback unavailable"
    }

    throw "Authenticated HTTPS exhausted local transports. PowerShell=$powerShellError ; curl=$curlError ; python=$pythonError"
}

Write-Host "=== Image2Asset QH1 SF3D ZERO-GENERATION PREFLIGHT ==="
Write-Host "RepoRoot: $RepoRoot"
Write-Host "SF3D root: $Sf3dRoot"
Write-Host "No model load or generation is permitted in this script."

try {
    $gitCommand = Get-Command git -ErrorAction Stop
    Add-Check "git_available" $true $true "git found at $($gitCommand.Source)"
    $branch = ((& git -C $RepoRoot rev-parse --abbrev-ref HEAD 2>$null) | Out-String).Trim()
    $head = ((& git -C $RepoRoot rev-parse HEAD 2>$null) | Out-String).Trim()
    Add-Check "image2asset_branch" ($branch -eq $ExpectedBranch) $true "current=$branch expected=$ExpectedBranch" @{ head = $head }
} catch {
    $branch = $null
    $head = $null
    Add-Check "git_available" $false $true $_.Exception.Message
    Add-Check "image2asset_branch" $false $true "Could not resolve repository branch."
}

$isWindows = ($env:OS -eq "Windows_NT")
Add-Check "windows_host" $isWindows $true "OS=$($env:OS)"

try {
    $ramBytes = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory
    $ramGb = [Math]::Round($ramBytes / 1GB, 2)
    Add-Check "physical_ram_budget" ($ramGb -ge $MinRamGb) $true "physical_ram_gb=$ramGb project_floor_gb=$MinRamGb" @{ physical_ram_gb = $ramGb; project_floor_gb = $MinRamGb; upstream_guarantee = $false }
} catch {
    Add-Check "physical_ram_budget" $false $true "Unable to query physical RAM: $($_.Exception.Message)"
}

try {
    $rootPath = [IO.Path]::GetPathRoot([IO.Path]::GetFullPath($Sf3dRoot))
    $driveName = $rootPath.Substring(0, 1)
    $drive = Get-PSDrive -Name $driveName -ErrorAction Stop
    $freeGb = [Math]::Round($drive.Free / 1GB, 2)
    Add-Check "disk_working_budget" ($freeGb -ge $MinDiskGb) $true "drive=$driveName free_gb=$freeGb project_floor_gb=$MinDiskGb" @{ free_gb = $freeGb; project_floor_gb = $MinDiskGb; upstream_guarantee = $false }
} catch {
    Add-Check "disk_working_budget" $false $true "Unable to query target-drive free space: $($_.Exception.Message)"
}

try {
    $target = [IO.Path]::GetFullPath($Sf3dRoot).TrimEnd("\")
    $preserved = @(
        "D:\I2A\r1-xpu",
        "D:\I2A\product_ns_v1\bgremove",
        "D:\I2A\product_ns_v1\web"
    ) | ForEach-Object { [IO.Path]::GetFullPath($_).TrimEnd("\") }
    $collision = @($preserved | Where-Object { $_ -ieq $target })
    Add-Check "runtime_isolation" ($collision.Count -eq 0) $true "target=$target; preserved roots remain separate" @{ target = $target; preserved = $preserved }
} catch {
    Add-Check "runtime_isolation" $false $true $_.Exception.Message
}

try {
    $vsInstall = $null
    $programFilesX86 = [Environment]::GetEnvironmentVariable("ProgramFiles(x86)")
    if (-not [string]::IsNullOrWhiteSpace($programFilesX86)) {
        $vswhere = Join-Path $programFilesX86 "Microsoft Visual Studio\Installer\vswhere.exe"
        if (Test-Path -LiteralPath $vswhere) {
            $vsInstall = ((& $vswhere -latest -version "[17.0,18.0)" -products "*" -requires "Microsoft.VisualStudio.Component.VC.Tools.x86.x64" -property installationPath 2>$null) | Out-String).Trim()
        }
    }
    if ([string]::IsNullOrWhiteSpace($vsInstall)) {
        $fallbacks = @(
            "$env:ProgramFiles\Microsoft Visual Studio\2022\BuildTools",
            "$env:ProgramFiles\Microsoft Visual Studio\2022\Community",
            "$env:ProgramFiles\Microsoft Visual Studio\2022\Professional",
            "$env:ProgramFiles\Microsoft Visual Studio\2022\Enterprise"
        )
        foreach ($candidate in $fallbacks) {
            if (Test-Path -LiteralPath (Join-Path $candidate "VC\Tools\MSVC")) {
                $vsInstall = $candidate
                break
            }
        }
    }
    Add-Check "visual_studio_2022_cpp" (-not [string]::IsNullOrWhiteSpace($vsInstall)) $true "installation=$vsInstall"
} catch {
    Add-Check "visual_studio_2022_cpp" $false $true $_.Exception.Message
}

try {
    $pythonExe = $null
    $pythonVersionText = $null
    $candidateCommands = @("python", "py")
    foreach ($cmdName in $candidateCommands) {
        $cmd = Get-Command $cmdName -ErrorAction SilentlyContinue
        if ($null -eq $cmd) { continue }
        if ($cmdName -eq "py") {
            $v = ((& $cmd.Source -3 -c "import sys; print('.'.join(map(str,sys.version_info[:3])))" 2>$null) | Out-String).Trim()
        } else {
            $v = ((& $cmd.Source -c "import sys; print('.'.join(map(str,sys.version_info[:3])))" 2>$null) | Out-String).Trim()
        }
        if ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace($v)) {
            $pythonExe = $cmd.Source
            $pythonVersionText = $v
            break
        }
    }
    if ($null -eq $pythonExe) {
        $knownPreservedPython = "D:\I2A\r1-xpu\venv\Scripts\python.exe"
        if (Test-Path -LiteralPath $knownPreservedPython) {
            $v = ((& $knownPreservedPython -c "import sys; print('.'.join(map(str,sys.version_info[:3])))" 2>$null) | Out-String).Trim()
            if ($LASTEXITCODE -eq 0) {
                $pythonExe = $knownPreservedPython
                $pythonVersionText = $v
            }
        }
    }
    $pythonOk = $false
    if ($pythonVersionText) {
        $ver = [version]$pythonVersionText
        $pythonOk = ($ver -ge [version]"3.8")
    }
    Add-Check "python_requirement" $pythonOk $true "python=$pythonExe version=$pythonVersionText upstream_min=3.8; interpreter is inspected only, not reused as the SF3D environment"
} catch {
    Add-Check "python_requirement" $false $true $_.Exception.Message
}

$cohortPath = Join-Path $RepoRoot $CohortRelative
try {
    $cohort = Get-Content -LiteralPath $cohortPath -Raw | ConvertFrom-Json
    $cases = @($cohort.cases)
    Add-Check "cohort_manifest" ($cases.Count -eq 6) $true "case_count=$($cases.Count) expected=6" @{ path = $cohortPath }
    foreach ($case in $cases) {
        $path = [string]$case.source_path
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            Add-Check "input_$($case.slot_id)" $false $true "missing: $path"
            $InputEvidence += [pscustomobject]@{ slot_id=$case.slot_id; path=$path; exists=$false; sha256=$null; bytes=$null; extension=[IO.Path]::GetExtension($path) }
            continue
        }
        try {
            $item = Get-Item -LiteralPath $path
            $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
            Add-Check "input_$($case.slot_id)" (-not [string]::IsNullOrWhiteSpace($hash)) $true "exists and SHA256 computed" @{ sha256=$hash; bytes=$item.Length }
            $InputEvidence += [pscustomobject]@{ slot_id=$case.slot_id; path=$path; exists=$true; sha256=$hash; bytes=$item.Length; extension=$item.Extension }
        } catch {
            Add-Check "input_$($case.slot_id)" $false $true "hash failure: $($_.Exception.Message)"
        }
    }
} catch {
    Add-Check "cohort_manifest" $false $true "Unable to read cohort manifest: $($_.Exception.Message)"
}

$upstreamFiles = @{}
try {
    foreach ($name in @("README.md", "requirements.txt", "run.py", "LICENSE.md", "sf3d/utils.py")) {
        $uri = "https://raw.githubusercontent.com/Stability-AI/stable-fast-3d/$SourceCommit/$name"
        $text = Get-WebText -Uri $uri
        $upstreamFiles[$name] = [pscustomobject]@{
            uri = $uri
            sha256 = Get-StringSha256 -Text $text
            bytes = [Text.Encoding]::UTF8.GetByteCount($text)
            content = $text
        }
    }
    Add-Check "official_source_pin_accessible" $true $true "official source text reachable at immutable commit $SourceCommit" @{ repository=$SourceRepo; commit=$SourceCommit }
} catch {
    Add-Check "official_source_pin_accessible" $false $true $_.Exception.Message @{ repository=$SourceRepo; commit=$SourceCommit }
}

if ($upstreamFiles.ContainsKey("sf3d/utils.py") -and $upstreamFiles.ContainsKey("README.md")) {
    $cpuCode = [string]$upstreamFiles["sf3d/utils.py"].content
    $readmeText = [string]$upstreamFiles["README.md"].content
    $cpuContract = ($cpuCode -match "SF3D_USE_CPU") -and ($cpuCode -match 'return "cpu"') -and ($readmeText -match "CPU Support")
    Add-Check "cpu_contract_static" $cpuContract $true "pinned utils.py + README expose CPU backend and SF3D_USE_CPU"
} else {
    Add-Check "cpu_contract_static" $false $true "Pinned CPU contract files were not available."
}

if ($upstreamFiles.ContainsKey("run.py")) {
    $runText = [string]$upstreamFiles["run.py"].content
    $glbContract = ($runText -match "mesh\.glb") -and ($runText -match "mesh\.export")
    $inputContract = ($runText -match "\.png") -and ($runText -match "\.jpg") -and ($runText -match "\.jpeg")
    Add-Check "glb_output_contract_static" $glbContract $true "pinned run.py exports mesh.glb"
    Add-Check "image_input_contract_static" $inputContract $true "pinned run.py accepts PNG/JPG/JPEG paths"
} else {
    Add-Check "glb_output_contract_static" $false $true "Pinned run.py was not available."
    Add-Check "image_input_contract_static" $false $true "Pinned run.py was not available."
}

$requirementsEvidence = $null
if ($upstreamFiles.ContainsKey("requirements.txt")) {
    $req = $upstreamFiles["requirements.txt"]
    $requirementsEvidence = [pscustomobject]@{ sha256=$req.sha256; bytes=$req.bytes }
    Add-Check "dependency_contract_static" $true $true "Pinned requirements.txt retrieved; no packages installed." $requirementsEvidence
} else {
    Add-Check "dependency_contract_static" $false $true "Pinned requirements.txt was not available."
}

if ($upstreamFiles.ContainsKey("LICENSE.md")) {
    $licenseText = [string]$upstreamFiles["LICENSE.md"].content
    $licenseExpected = ($licenseText -match "STABILITY AI COMMUNITY LICENSE AGREEMENT") -and ($licenseText -match "1,000,000") -and ($licenseText -match "Research")
    Add-Check "license_contract_static" $licenseExpected $true "CONDITIONAL_PASS_FOR_CURRENT_RESEARCH_EVALUATION; product/commercial use must follow Community License terms." @{ license="Stability AI Community License Agreement"; source_commit=$SourceCommit }
} else {
    Add-Check "license_contract_static" $false $true "Pinned LICENSE.md was not available."
}

$hfToken = $env:HF_TOKEN
$tokenSource = "HF_TOKEN"
if ([string]::IsNullOrWhiteSpace($hfToken)) {
    $cacheTokenPath = Join-Path $env:USERPROFILE ".cache\huggingface\token"
    if (Test-Path -LiteralPath $cacheTokenPath) {
        $hfToken = (Get-Content -LiteralPath $cacheTokenPath -Raw).Trim()
        $tokenSource = "huggingface_cache"
    }
}
$hasToken = -not [string]::IsNullOrWhiteSpace($hfToken)
Add-Check "huggingface_auth_present" $hasToken $true "token_source=$tokenSource; token value is never emitted"

$modelRevision = $null
$modelFiles = @()
$modelHeadEvidence = $null
if ($hasToken) {
    $headers = @{
        Authorization = "Bearer $hfToken"
        "User-Agent" = "Image2Asset-QH1-SF3D-Preflight"
    }

    $metadataOk = $false
    try {
        $infoUri = "https://huggingface.co/api/models/$ModelRepo/revision/main"
        $infoText = Get-AuthenticatedWebText -Uri $infoUri -Headers $headers
        $info = $infoText | ConvertFrom-Json
        $modelRevision = [string]$info.sha
        $modelFiles = @($info.siblings | ForEach-Object { [string]$_.rfilename })
        $revisionOk = -not [string]::IsNullOrWhiteSpace($modelRevision)
        Add-Check "hf_immutable_revision" $revisionOk $true "resolved main to immutable revision=$modelRevision" @{ model_repo=$ModelRepo; revision=$modelRevision }

        $hasConfig = ($modelFiles -contains "config.yaml")
        $hasWeights = ($modelFiles -contains "model.safetensors")
        $listingOk = ($hasConfig -and $hasWeights)
        Add-Check "hf_checkpoint_listing" $listingOk $true "config.yaml=$hasConfig model.safetensors=$hasWeights; public listing is ~4.02 GB"
        $metadataOk = $revisionOk -and $listingOk
    } catch {
        Add-Check "hf_immutable_revision" $false $true "Authenticated model metadata transport/access failed. HTTP 401/403 means auth/gating; connection/send errors mean transport. $($_.Exception.Message)"
        Add-Check "hf_checkpoint_listing" $false $true "Could not inspect checkpoint listing because metadata retrieval failed."
    }

    if ($metadataOk) {
        $configUri = "https://huggingface.co/$ModelRepo/resolve/$modelRevision/config.yaml"
        $weightsUri = "https://huggingface.co/$ModelRepo/resolve/$modelRevision/model.safetensors"

        # Diagnostic only: a no-follow curl probe can fail at the local TLS/Schannel
        # layer before any HTTP status is observed. It must not by itself decide
        # gated authorization.
        $resolveProbe = Get-HfResolveStatus -Uri $configUri -Headers $headers
        $gateStatus = $resolveProbe.status
        $resolveAuthorized = ($gateStatus -eq 200 -or $gateStatus -eq 301 -or $gateStatus -eq 302 -or $gateStatus -eq 303 -or $gateStatus -eq 307 -or $gateStatus -eq 308)
        $explicitGateDenied = ($gateStatus -eq 401 -or $gateStatus -eq 403)

        $configHeadEvidence = $null
        $configHeadAuthorized = $false
        try {
            Enable-Tls12
            $configHead = Invoke-WebRequest -Uri $configUri -Headers $headers -Method Head -UseBasicParsing
            $configHeadEvidence = [pscustomobject]@{
                status_code = [int]$configHead.StatusCode
                content_length = [string]$configHead.Headers["Content-Length"]
                etag = [string]$configHead.Headers["ETag"]
            }
            $configHeadAuthorized = ($configHead.StatusCode -ge 200 -and $configHead.StatusCode -lt 400)
            Add-Check "hf_config_head_access" $configHeadAuthorized $false "Authenticated HEAD probe for config.yaml; advisory transport evidence." $configHeadEvidence
        } catch {
            Add-Check "hf_config_head_access" $false $false "Advisory only: config.yaml HEAD probe failed. $($_.Exception.Message)"
        }

        $checkpointHeadAuthorized = $false
        try {
            Enable-Tls12
            $headResp = Invoke-WebRequest -Uri $weightsUri -Headers $headers -Method Head -UseBasicParsing
            $modelHeadEvidence = [pscustomobject]@{
                status_code = [int]$headResp.StatusCode
                content_length = [string]$headResp.Headers["Content-Length"]
                etag = [string]$headResp.Headers["ETag"]
            }
            $checkpointHeadAuthorized = ($headResp.StatusCode -ge 200 -and $headResp.StatusCode -lt 400)
            Add-Check "hf_checkpoint_head_access" $checkpointHeadAuthorized $false "HEAD access to model.safetensors succeeded without downloading checkpoint." $modelHeadEvidence
        } catch {
            Add-Check "hf_checkpoint_head_access" $false $false "Advisory only: checkpoint HEAD probe failed; no checkpoint was downloaded. $($_.Exception.Message)"
        }

        $gateAuthorized = ($resolveAuthorized -or $configHeadAuthorized -or $checkpointHeadAuthorized)
        if ($gateAuthorized) {
            Add-Check "hf_gate_authorization" $true $true "Gated artifact authorization established by at least one authenticated artifact probe. no-follow_status=$gateStatus config_head=$configHeadAuthorized checkpoint_head=$checkpointHeadAuthorized" @{
                no_follow = $resolveProbe
                config_head = $configHeadEvidence
                checkpoint_head = $modelHeadEvidence
            }
        } elseif ($explicitGateDenied) {
            Add-Check "hf_gate_authorization" $false $true "Hub explicitly denied the no-follow gated-file request with HTTP $gateStatus and no authenticated artifact HEAD succeeded." $resolveProbe
        } else {
            Add-Check "hf_gate_authorization" $false $true "Gated authorization could not be established because all artifact probes were transport-indeterminate. no-follow_status=$gateStatus config_head=$configHeadAuthorized checkpoint_head=$checkpointHeadAuthorized" @{
                no_follow = $resolveProbe
                config_head = $configHeadEvidence
                checkpoint_head = $modelHeadEvidence
            }
        }

        if ($gateAuthorized) {
            try {
                $configText = Get-AuthenticatedWebText -Uri $configUri -Headers $headers
                Add-Check "hf_gated_config_transfer" (-not [string]::IsNullOrWhiteSpace($configText)) $false "Small config.yaml transfer succeeded at immutable revision; advisory because official smoke setup will use Hugging Face Hub download APIs."
            } catch {
                Add-Check "hf_gated_config_transfer" $false $false "Advisory only: direct small-file transfer failed after gated artifact access was already established. Official smoke setup must use Hugging Face Hub download APIs. $($_.Exception.Message)"
            }
        } else {
            Add-Check "hf_gated_config_transfer" $false $false "Not attempted because gated authorization was not established."
        }
    } else {
        Add-Check "hf_gate_authorization" $false $true "Model metadata did not pass, so gated authorization probe was not attempted."
        Add-Check "hf_gated_config_access" $false $false "Not attempted because model metadata did not pass."
    }
} else {
    Add-Check "hf_immutable_revision" $false $true "No HF token/cache authentication available."
    Add-Check "hf_checkpoint_listing" $false $true "No authenticated model metadata access."
    Add-Check "hf_gate_authorization" $false $true "No HF token/cache authentication available for gated authorization probe."
    Add-Check "hf_gated_config_access" $false $false "Not attempted because no authentication token is available."
}

$blockingFailures = @($Checks | Where-Object { $_.blocking -and -not $_.passed })
$verdict = if ($blockingFailures.Count -eq 0) { "QH1_SF3D_PREFLIGHT_PASS" } else { "QH1_SF3D_PREFLIGHT_BLOCKED" }

$result = [ordered]@{
    schema_version = 1
    project = "Image2Asset"
    stage = "QH1_CORE_RECONSTRUCTION_UPLIFT"
    candidate = "Stable Fast 3D"
    timestamp_utc = [DateTime]::UtcNow.ToString("o")
    verdict = $verdict
    zero_generation = $true
    generation_attempted = $false
    model_loaded = $false
    full_checkpoint_downloaded_by_preflight = $false
    source = [ordered]@{
        repository = $SourceRepo
        pinned_commit = $SourceCommit
        static_file_digests = @(
            $upstreamFiles.GetEnumerator() | ForEach-Object {
                [pscustomobject]@{ path=$_.Key; sha256=$_.Value.sha256; bytes=$_.Value.bytes }
            }
        )
    }
    model = [ordered]@{
        repository = $ModelRepo
        gated = $true
        resolved_revision = $modelRevision
        required_files = @("config.yaml", "model.safetensors")
        approx_checkpoint_size_gb_public_listing = 4.02
        head_probe = $modelHeadEvidence
    }
    license = [ordered]@{
        name = "Stability AI Community License Agreement"
        suitability = "CONDITIONAL_PASS_FOR_CURRENT_RESEARCH_EVALUATION"
        unrestricted_permissive_oss = $false
    }
    resource_budget = [ordered]@{
        min_free_disk_gb_project_estimate = $MinDiskGb
        min_physical_ram_gb_project_estimate = $MinRamGb
        upstream_cpu_ram_guarantee = $false
    }
    runtime_isolation = [ordered]@{
        sf3d_root = $Sf3dRoot
        repo = (Join-Path $Sf3dRoot "repo")
        venv = (Join-Path $Sf3dRoot "venv")
        models = (Join-Path $Sf3dRoot "models")
        preserve = @("D:\I2A\r1-xpu\", "D:\I2A\product_ns_v1\bgremove\", "D:\I2A\product_ns_v1\web\")
    }
    image2asset = [ordered]@{
        repo_root = $RepoRoot
        branch = $branch
        head = $head
    }
    inputs = $InputEvidence
    checks = $Checks
    blockers = @($blockingFailures | ForEach-Object { [pscustomobject]@{ name=$_.name; detail=$_.detail } })
    next_step_if_pass = "Prepare bounded exact-six-case SF3D CPU quality smoke; do not generate until that smoke package is reviewed."
    next_step_if_blocked = "Resolve only the listed preflight blockers, rerun this zero-generation preflight, and do not generate."
}

$evidencePath = Join-Path $RepoRoot $EvidenceRelative
$evidenceDir = Split-Path -Parent $evidencePath
if (-not (Test-Path -LiteralPath $evidenceDir)) {
    New-Item -ItemType Directory -Path $evidenceDir -Force | Out-Null
}
$result | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $evidencePath -Encoding UTF8

Write-Host ""
Write-Host "VERDICT=$verdict"
Write-Host "BLOCKERS=$($blockingFailures.Count)"
Write-Host "EVIDENCE=$evidencePath"
Write-Host "GENERATION_ATTEMPTED=false"

if ($verdict -eq "QH1_SF3D_PREFLIGHT_BLOCKED") {
    foreach ($b in $blockingFailures) {
        Write-Host ("BLOCKED|{0}|{1}" -f $b.name, $b.detail)
    }
    exit 3
}

Write-Host "QH1 SF3D preflight passed. STOP: do not run generation yet."
exit 0
