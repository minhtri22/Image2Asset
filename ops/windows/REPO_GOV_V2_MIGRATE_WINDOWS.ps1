param(
    [switch]$Execute,
    [switch]$Push,
    [string]$BranchName = "repo-gov-v2-migration"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($RepoRoot)) { throw "Cannot resolve Git repository root." }
Set-Location $RepoRoot

$ScientificHead = "f1b43aeb6681a179d8e2a383f9c1962b851ce3fb"
$AllowedPrepFiles = @(
    "GOVERNANCE.md",
    "PROJECT_STATE.json",
    "governance/REPO_GOV_V2_MIGRATION_SPEC.md",
    "ops/windows/REPO_GOV_V2_MIGRATE_WINDOWS.ps1"
)
$QaLocalRel = "r2_10_d3_a3_zero_review_qa_workstation.json"
$QaLocal = Join-Path $RepoRoot $QaLocalRel
$QaTargetRel = "evidence/r2_10/d3/a3/zero_review_qa_workstation.json"
$ActiveSrcRel = "research/current/r2_10_d3_a3/src"
$ActiveQaRel = "$ActiveSrcRel/qa_d3_a3_zero_review.py"
$ActiveQaTestRel = "$ActiveSrcRel/test_d3_a3_zero_review_qa.py"
$ActiveSourceTestRel = "$ActiveSrcRel/test_d3_a3_source_acquisition.py"
$ActiveLauncherRel = "ops/windows/r2_10_d3_a3/zero_review_qa.ps1"
$ActiveWorkflowRel = ".github/workflows/r2_10_d3_a3_zero_review_qa.yml"
$SpecLockRel = "governance/contracts/r2_10_d3_a3_spec_lock.json"
$LocalLegacyRel = "evidence/local/legacy-root"
$LocalInventoryRel = "governance/migrations/repo_gov_v2_local_artifacts.json"

function Invoke-Git {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Args)
    & git @Args
    if ($LASTEXITCODE -ne 0) { throw "git failed: git $($Args -join ' ')" }
}

function Git-Text {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Args)
    $v = (& git @Args)
    if ($LASTEXITCODE -ne 0) { throw "git failed: git $($Args -join ' ')" }
    return ($v -join [Environment]::NewLine).Trim()
}

function Ensure-Parent([string]$Path) {
    $parent = Split-Path -Parent $Path
    if ($parent -and -not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
}

function Write-Utf8NoBom([string]$Path,[string]$Content) {
    Ensure-Parent $Path
    [System.IO.File]::WriteAllText($Path,$Content,[System.Text.UTF8Encoding]::new($false))
}

function Replace-LiteralInFile([string]$Path,[hashtable]$Replacements) {
    $text = [System.IO.File]::ReadAllText($Path)
    foreach ($k in $Replacements.Keys) { $text = $text.Replace([string]$k,[string]$Replacements[$k]) }
    Write-Utf8NoBom $Path $text
}

function Get-UntrackedTopEntries {
    $lines = @(& git status --porcelain --untracked-files=normal)
    if ($LASTEXITCODE -ne 0) { throw "git status failed" }
    $entries = @()
    foreach ($line in $lines) {
        if ($line.StartsWith("?? ")) {
            $p = $line.Substring(3).Trim()
            if ($p) { $entries += $p }
        }
    }
    return @($entries | Sort-Object -Unique)
}

function Test-LegacyLocalEntry([string]$Rel) {
    $p = $Rel.TrimEnd("/")
    if ($p -eq $QaLocalRel) { return $false }
    if ($p -match '^r2_.+\.(json|csv|zip)    if ($Rel -match '^(?:\.github|evidence|governance|ops|research|tools)/') { return $Rel }
    if ($Rel -like "contracts/*") { return "governance/$Rel" }
    if ($Rel -like "docs/*") { return "governance/$Rel" }
    if ($Rel -eq "lineage.md") { return "governance/lineage/lineage.md" }
    if ($Rel -eq "MANIFEST.json") { return "governance/legacy/MANIFEST.json" }
    if ($Rel -like "inputs/*") { return "research/$Rel" }
    if ($Rel -like "analysis/*") { return "research/archive/$Rel" }
    if ($Rel -like "r2_10_d3/*") { return "research/current/r2_10_d3_a3/src/" + $Rel.Substring("r2_10_d3/".Length) }
    if ($Rel -match '^(r2_[^/]+)/(.+)$') { return "research/archive/$($Matches[1])/$($Matches[2])" }
    if ($Rel -eq "RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1") { return "ops/windows/r2_10_d3_a3/zero_review_qa.ps1" }
    if ($Rel -match '^(RUN_|AUDIT_|INSPECT_).+\.ps1$') { return "ops/windows/archive/$Rel" }
    if ($Rel -match '^r2_.+\.(json|csv|zip)$') { return "evidence/legacy-root/$Rel" }
    if ($Rel -in @(".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json")) { return $Rel }
    throw "Unclassified tracked path: $Rel"
}

Write-Host "=== REPO-GOV-V2 migration preflight ==="
$currentHead = Git-Text rev-parse HEAD
Invoke-Git merge-base --is-ancestor $ScientificHead $currentHead

$prepDiffRaw = @(& git diff --name-only "$ScientificHead..$currentHead")
if ($LASTEXITCODE -ne 0) { throw "git diff preflight failed" }
$prepDiff = @($prepDiffRaw | Where-Object { $_ })
$unexpectedPrep = @($prepDiff | Where-Object { $_ -notin $AllowedPrepFiles })
if ($unexpectedPrep.Count -ne 0) { throw "Unexpected changes after scientific checkpoint: $($unexpectedPrep -join ', ')" }

& git diff --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked unstaged modifications exist. Commit/stash them before migration." }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw "Tracked staged modifications exist. Commit/stash them before migration." }

$tracked = @(& git ls-files)
if ($LASTEXITCODE -ne 0) { throw "git ls-files failed" }

$untracked = @(Get-UntrackedTopEntries)
$statusLegacyEntries = @($untracked | Where-Object { Test-LegacyLocalEntry $_ })
$ignoredLegacyEntries = @(Get-LegacyLocalRootEntries $tracked)
$legacyLocalEntries = @(($statusLegacyEntries + $ignoredLegacyEntries) | ForEach-Object { $_.TrimEnd("/") } | Sort-Object -Unique)
$unknownUntracked = @($untracked | Where-Object { $_ -ne $QaLocalRel -and -not (Test-LegacyLocalEntry $_) })
if ($unknownUntracked.Count -ne 0) {
    throw ("Unknown untracked content requires classification before migration:" + [Environment]::NewLine + ($unknownUntracked -join [Environment]::NewLine))
}

$localArtifactInventory = @(Get-LocalArtifactInventory $legacyLocalEntries)
$localArtifactBytes = [int64](($localArtifactInventory | Measure-Object -Property bytes -Sum).Sum)

$qa = $null
if (Test-Path -LiteralPath $QaLocal) {
    $qa = Assert-QaPass $QaLocal
}

$plan = @()
foreach ($rel in $tracked) {
    $target = Get-TargetPath $rel
    if ($target -ne $rel) {
        $plan += [pscustomobject]@{
            old_path = $rel
            new_path = $target
            blob_before = (Git-Text hash-object -- $rel)
        }
    }
}

Write-Host "Scientific checkpoint :" $ScientificHead
Write-Host "Current prep HEAD      :" $currentHead
if ($qa) { Write-Host "Pre-migration QA       : PASS 15/15" } else { Write-Host "Pre-migration QA       : MISSING - frozen QA will run before -Execute migration" }
Write-Host "Tracked moves planned  :" $plan.Count
Write-Host "Local legacy entries   :" $legacyLocalEntries.Count
Write-Host "Local legacy files     :" $localArtifactInventory.Count
Write-Host "Local legacy bytes     :" $localArtifactBytes
if ($legacyLocalEntries.Count -gt 0) {
    Write-Host "Local artifacts will be preserved under evidence/local/legacy-root and ignored by Git."
    $legacyLocalEntries | Select-Object -First 25 | ForEach-Object { Write-Host "  LOCAL:" $_ }
    if ($legacyLocalEntries.Count -gt 25) { Write-Host "  ... plus" ($legacyLocalEntries.Count - 25) "entries." }
}
$plan | Select-Object -First 35 old_path,new_path | Format-Table -AutoSize
if ($plan.Count -gt 35) { Write-Host "... plus" ($plan.Count - 35) "additional tracked moves." }

if (-not $Execute) {
    Write-Host ""
    Write-Host "DRY RUN ONLY. No files changed."
    Write-Host "Run with -Execute to migrate on branch '$BranchName'."
    Write-Host "Add -Push if you want that migration branch pushed to origin."
    exit 0
}

if (-not $qa) {
    Write-Host ""
    Write-Host "=== Generate frozen pre-migration A3.5 QA artifact ==="
    $preQaLauncher = Join-Path $RepoRoot "RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1"
    if (-not (Test-Path -LiteralPath $preQaLauncher)) { throw "Frozen A3.5 QA launcher missing: $preQaLauncher" }
    & $preQaLauncher
    if ($LASTEXITCODE -ne 0) { throw "Frozen pre-migration A3.5 QA execution failed." }
    $qa = Assert-QaPass $QaLocal
    Write-Host "Pre-migration QA       : PASS 15/15"
}

if ((& git branch --list $BranchName).Trim()) { throw "Local migration branch already exists: $BranchName" }
Invoke-Git switch -c $BranchName
$migrationBaseHead = Git-Text rev-parse HEAD

try {
    Write-Host "=== Install local-evidence ignore rule ==="
    $gitignorePath = Join-Path $RepoRoot ".gitignore"
    $gitignoreText = [System.IO.File]::ReadAllText($gitignorePath)
    if ($gitignoreText -notmatch '(?m)^/evidence/local/        $dst = Join-Path $RepoRoot ($item.new_path -replace "/", "\")
        Ensure-Parent $dst
        Invoke-Git mv -- $item.old_path $item.new_path
        $after = Git-Text hash-object -- $item.new_path
        if ($after -ne $item.blob_before) { throw "Blob changed during move before rebinding: $($item.old_path)" }
        Add-Member -InputObject $item -NotePropertyName blob_after_move -NotePropertyValue $after
    }

    $qaTarget = Join-Path $RepoRoot ($QaTargetRel -replace "/", "\")
    Ensure-Parent $qaTarget
    Move-Item -LiteralPath $QaLocal -Destination $qaTarget
    Invoke-Git add -- $QaTargetRel

    Write-Host "=== Preserve local legacy runtime artifacts ==="
    foreach ($entry in $legacyLocalEntries) {
        $clean = $entry.TrimEnd("/")
        $src = Join-Path $RepoRoot ($clean -replace "/", "\")
        $dstRel = "$LocalLegacyRel/$clean"
        $dst = Join-Path $RepoRoot ($dstRel -replace "/", "\")
        if (Test-Path -LiteralPath $dst) { throw "Local legacy destination already exists: $dstRel" }
        Ensure-Parent $dst
        Move-Item -LiteralPath $src -Destination $dst
    }
    foreach ($row in $localArtifactInventory) {
        $p = Join-Path $RepoRoot ($row.target_path -replace "/", "\")
        if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { throw "Moved local artifact missing: $($row.target_path)" }
        $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower()
        if ($sha -ne $row.sha256) { throw "Moved local artifact hash mismatch: $($row.target_path)" }
    }
    $localInventoryPath = Join-Path $RepoRoot ($LocalInventoryRel -replace "/", "\")
    $localInventoryDoc = [ordered]@{
        governance = "REPO-GOV-V2"
        status = "PRESERVED_LOCAL_NOT_COMMITTED"
        source = "pre-migration untracked runtime artifacts"
        entry_count = $legacyLocalEntries.Count
        file_count = $localArtifactInventory.Count
        total_bytes = $localArtifactBytes
        local_root = $LocalLegacyRel
        files = @($localArtifactInventory)
    }
    Write-Utf8NoBom $localInventoryPath (($localInventoryDoc | ConvertTo-Json -Depth 8) + [Environment]::NewLine)

    $specLockPath = Join-Path $RepoRoot ($SpecLockRel -replace "/", "\")
    Replace-LiteralInFile $specLockPath @{
        '"contracts/' = '"governance/contracts/'
        '"docs/' = '"governance/docs/'
        '"r2_10_d3/' = '"research/current/r2_10_d3_a3/src/'
        '"RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1"' = '"ops/windows/r2_10_d3_a3/zero_review_qa.ps1"'
    }

    $qaPath = Join-Path $RepoRoot ($ActiveQaRel -replace "/", "\")
    $qaText = [System.IO.File]::ReadAllText($qaPath)
    $oldRoot = 'ROOT=Path(__file__).resolve().parent.parent'
    $newRoot = @'
def _repo_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / ".git").exists():
            return p
    raise RuntimeError("cannot locate repository root")

ROOT=_repo_root(Path(__file__).resolve())
'@.TrimEnd()
    $qaText = $qaText.Replace($oldRoot,$newRoot)
    $qaText = $qaText.Replace('LOCK=ROOT/"contracts"/"r2_10_d3_a3_spec_lock.json"','LOCK=ROOT/"governance"/"contracts"/"r2_10_d3_a3_spec_lock.json"')
    $qaText = $qaText.Replace('load_json("contracts/','load_json("governance/contracts/')
    $qaText = $qaText.Replace('acquire_path=ROOT/"r2_10_d3"/"acquire_d3_a3_fresh_sources.py"','acquire_path=ROOT/"research"/"current"/"r2_10_d3_a3"/"src"/"acquire_d3_a3_fresh_sources.py"')
    Write-Utf8NoBom $qaPath $qaText

    $qaTestPath = Join-Path $RepoRoot ($ActiveQaTestRel -replace "/", "\")
    $qaTestText = [System.IO.File]::ReadAllText($qaTestPath)
    $oldQaTest = 'ROOT=Path(__file__).resolve().parent.parent' + [Environment]::NewLine + 'QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"'
    $qaTestText = $qaTestText.Replace('QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"','QA=Path(__file__).with_name("qa_d3_a3_zero_review.py")')
    Write-Utf8NoBom $qaTestPath $qaTestText

    $workflowPath = Join-Path $RepoRoot ($ActiveWorkflowRel -replace "/", "\")
    Replace-LiteralInFile $workflowPath @{
        "'contracts/r2_10_d3_a3_*.json'" = "'governance/contracts/r2_10_d3_a3_*.json'"
        "'docs/R2_10_D3_A3_*.md'" = "'governance/docs/R2_10_D3_A3_*.md'"
        "'r2_10_d3/*d3_a3*.py'" = "'research/current/r2_10_d3_a3/src/*d3_a3*.py'"
        "r2_10_d3/test_d3_a3_source_acquisition.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_source_acquisition.py"
        "r2_10_d3/test_d3_a3_zero_review_qa.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_zero_review_qa.py"
        "r2_10_d3/qa_d3_a3_zero_review.py" = "research/current/r2_10_d3_a3/src/qa_d3_a3_zero_review.py"
    }

    $launcherPath = Join-Path $RepoRoot ($ActiveLauncherRel -replace "/", "\")
    $launcher = @'
param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot
Write-Host "=== R2.10-D3-A3.5 zero-review QA ==="
Write-Host "STATIC REPO QA ONLY - no dataset access, no network, no review, holdout sealed."
python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_source_acquisition.py .\research\current\r2_10_d3_a3\src\test_d3_a3_zero_review_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python .\research\current\r2_10_d3_a3\src\qa_d3_a3_zero_review.py --out .\evidence\r2_10\d3\a3\post_migration_zero_review_qa.json
exit $LASTEXITCODE
'@
    Write-Utf8NoBom $launcherPath $launcher

    $allowedContentChange = @($SpecLockRel,$ActiveQaRel,$ActiveQaTestRel,$ActiveWorkflowRel,$ActiveLauncherRel,"PROJECT_STATE.json")
    foreach ($item in $plan) {
        $now = Git-Text hash-object -- $item.new_path
        $changed = ($now -ne $item.blob_before)
        Add-Member -InputObject $item -NotePropertyName blob_after_rebind -NotePropertyValue $now
        Add-Member -InputObject $item -NotePropertyName content_changed -NotePropertyValue $changed
        if ($changed -and $item.new_path -notin $allowedContentChange) { throw "Unexpected content change: $($item.new_path)" }
    }

    $allowedRoot = @(".github",".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json","evidence","governance","ops","research","tools")
    $postTracked = @(& git ls-files)
    $rootEntries = @($postTracked | ForEach-Object { if ($_ -match '^([^/]+)/') { $Matches[1] } else { $_ } } | Sort-Object -Unique)
    $badRoot = @($rootEntries | Where-Object { $_ -notin $allowedRoot })
    if ($badRoot.Count -ne 0) { throw "Tracked root cleanliness FAIL: $($badRoot -join ', ')" }

    $statePath = Join-Path $RepoRoot "PROJECT_STATE.json"
    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "MIGRATION_EXECUTED_POST_QA_PENDING"
    $state.next_governance_action = "post-migration zero-review QA and migration commit"
    $state.scientific_execution_authorized = $false
    $state.holdout100 = "SEALED"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $mapRel = "governance/migrations/repo_gov_v2_path_map.json"
    $mapPath = Join-Path $RepoRoot ($mapRel -replace "/", "\")
    $mapObj = [ordered]@{
        governance = "REPO-GOV-V2"
        migration_base_head = $migrationBaseHead
        scientific_checkpoint_head = $ScientificHead
        moved_file_count = $plan.Count
        path_map = @($plan)
    }
    Write-Utf8NoBom $mapPath (($mapObj | ConvertTo-Json -Depth 8) + [Environment]::NewLine)

    python -m pytest ".\$ActiveSourceTestRel" ".\$ActiveQaTestRel" -q
    if ($LASTEXITCODE -ne 0) { throw "Post-migration contract/QA tests failed." }

    $postQaRel = "evidence/r2_10/d3/a3/post_migration_zero_review_qa.json"
    python ".\$ActiveQaRel" --out ".\$postQaRel"
    if ($LASTEXITCODE -ne 0) { throw "Post-migration zero-review QA failed." }
    $postQaPath = Join-Path $RepoRoot ($postQaRel -replace "/", "\")
    $postQa = Get-Content -Raw -LiteralPath $postQaPath | ConvertFrom-Json
    if ($postQa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS" -or [int]$postQa.checks_passed -ne 15 -or [int]$postQa.checks_failed -ne 0) {
        throw "Post-migration QA did not reproduce PASS 15/15."
    }

    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "REPO_GOV_V2_MIGRATION_COMPLETE_A3_5_REVALIDATED"
    $state.next_governance_action = "review and merge migration branch"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $reportRel = "governance/migrations/repo_gov_v2_report.json"
    $reportPath = Join-Path $RepoRoot ($reportRel -replace "/", "\")
    $report = [ordered]@{
        governance = "REPO-GOV-V2"
        status = "COMPLETE"
        verdict = "REPO_GOV_V2_MIGRATION_PASS"
        scientific_checkpoint_head = $ScientificHead
        migration_base_head = $migrationBaseHead
        migration_branch = $BranchName
        pre_migration_zero_review_qa = [ordered]@{ verdict=$qa.verdict; checks_passed=[int]$qa.checks_passed; checks_failed=[int]$qa.checks_failed }
        post_migration_zero_review_qa = [ordered]@{ verdict=$postQa.verdict; checks_passed=[int]$postQa.checks_passed; checks_failed=[int]$postQa.checks_failed }
        tracked_moves = $plan.Count
        local_legacy_entries_preserved = $legacyLocalEntries.Count
        local_legacy_files_preserved = $localArtifactInventory.Count
        local_legacy_bytes_preserved = $localArtifactBytes
        local_legacy_inventory = $LocalInventoryRel
        tracked_root_entries = $rootEntries
        unexpected_root_entries = $badRoot
        scientific_execution_performed = $false
        dataset_access_performed = $false
        source_acquisition_performed = $false
        reconstruction_performed = $false
        scoring_performed = $false
        review_performed = $false
        holdout_accessed = $false
        holdout100 = "SEALED"
    }
    Write-Utf8NoBom $reportPath (($report | ConvertTo-Json -Depth 10) + [Environment]::NewLine)

    Invoke-Git add -A
    Invoke-Git commit -m "governance: migrate repository to REPO-GOV-V2 layout"
    $migrationCommit = Git-Text rev-parse HEAD

    Write-Host ""
    Write-Host "=== REPO-GOV-V2 MIGRATION PASS ==="
    Write-Host "branch           =" $BranchName
    Write-Host "migration_commit =" $migrationCommit
    Write-Host "pre-QA           = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "post-QA          = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "holdout100       = SEALED"
    Write-Host "Main remains untouched until review/merge."

    if ($Push) {
        Invoke-Git push -u origin $BranchName
        Write-Host "Migration branch pushed to origin."
    }
}
catch {
    Write-Host ""
    Write-Host "MIGRATION STOPPED:" $_.Exception.Message
    Write-Host "Main remains untouched. To abandon partial migration: git switch main"
    throw
}
) { return $true }
    if ($p -match '^r2_.+(_results|_evidence|_object_evidence)    if ($Rel -match '^(?:\.github|evidence|governance|ops|research|tools)/') { return $Rel }
    if ($Rel -like "contracts/*") { return "governance/$Rel" }
    if ($Rel -like "docs/*") { return "governance/$Rel" }
    if ($Rel -eq "lineage.md") { return "governance/lineage/lineage.md" }
    if ($Rel -eq "MANIFEST.json") { return "governance/legacy/MANIFEST.json" }
    if ($Rel -like "inputs/*") { return "research/$Rel" }
    if ($Rel -like "analysis/*") { return "research/archive/$Rel" }
    if ($Rel -like "r2_10_d3/*") { return "research/current/r2_10_d3_a3/src/" + $Rel.Substring("r2_10_d3/".Length) }
    if ($Rel -match '^(r2_[^/]+)/(.+)$') { return "research/archive/$($Matches[1])/$($Matches[2])" }
    if ($Rel -eq "RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1") { return "ops/windows/r2_10_d3_a3/zero_review_qa.ps1" }
    if ($Rel -match '^(RUN_|AUDIT_|INSPECT_).+\.ps1$') { return "ops/windows/archive/$Rel" }
    if ($Rel -match '^r2_.+\.(json|csv|zip)$') { return "evidence/legacy-root/$Rel" }
    if ($Rel -in @(".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json")) { return $Rel }
    throw "Unclassified tracked path: $Rel"
}

Write-Host "=== REPO-GOV-V2 migration preflight ==="
$currentHead = Git-Text rev-parse HEAD
Invoke-Git merge-base --is-ancestor $ScientificHead $currentHead

$prepDiffRaw = @(& git diff --name-only "$ScientificHead..$currentHead")
if ($LASTEXITCODE -ne 0) { throw "git diff preflight failed" }
$prepDiff = @($prepDiffRaw | Where-Object { $_ })
$unexpectedPrep = @($prepDiff | Where-Object { $_ -notin $AllowedPrepFiles })
if ($unexpectedPrep.Count -ne 0) { throw "Unexpected changes after scientific checkpoint: $($unexpectedPrep -join ', ')" }

$statusLines = @(& git status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0) { throw "git status failed" }
$badStatus = @()
foreach ($line in $statusLines) {
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    if ($line -eq "?? $QaLocalRel") { continue }
    $badStatus += $line
}
if ($badStatus.Count -ne 0) { throw ("Worktree is not clean enough for migration:" + [Environment]::NewLine + ($badStatus -join [Environment]::NewLine)) }

if (-not (Test-Path -LiteralPath $QaLocal)) { throw "Required workstation QA artifact missing: $QaLocal" }
$qa = Get-Content -Raw -LiteralPath $QaLocal | ConvertFrom-Json
if ($qa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS") { throw "Pre-migration QA verdict is not PASS: $($qa.verdict)" }
if ([int]$qa.checks_passed -ne 15 -or [int]$qa.checks_failed -ne 0) { throw "Pre-migration QA counts are not 15/0." }
foreach ($field in @("fresh_image_access_performed","source_acquisition_performed","reconstruction_performed","scoring_performed","review_performed","holdout_accessed")) {
    if ($qa.$field -ne $false) { throw "Pre-migration QA boundary violation: $field=$($qa.$field)" }
}

$tracked = @(& git ls-files)
if ($LASTEXITCODE -ne 0) { throw "git ls-files failed" }
$plan = @()
foreach ($rel in $tracked) {
    $target = Get-TargetPath $rel
    if ($target -ne $rel) {
        $plan += [pscustomobject]@{
            old_path = $rel
            new_path = $target
            blob_before = (Git-Text hash-object -- $rel)
        }
    }
}

Write-Host "Scientific checkpoint :" $ScientificHead
Write-Host "Current prep HEAD      :" $currentHead
Write-Host "Pre-migration QA       : PASS 15/15"
Write-Host "Tracked moves planned  :" $plan.Count
$plan | Select-Object -First 35 old_path,new_path | Format-Table -AutoSize
if ($plan.Count -gt 35) { Write-Host "... plus" ($plan.Count - 35) "additional tracked moves." }

if (-not $Execute) {
    Write-Host ""
    Write-Host "DRY RUN ONLY. No files changed."
    Write-Host "Run with -Execute to migrate on branch '$BranchName'."
    Write-Host "Add -Push if you want that migration branch pushed to origin."
    exit 0
}

if ((& git branch --list $BranchName).Trim()) { throw "Local migration branch already exists: $BranchName" }
Invoke-Git switch -c $BranchName
$migrationBaseHead = Git-Text rev-parse HEAD

try {
    foreach ($item in $plan) {
        $dst = Join-Path $RepoRoot ($item.new_path -replace "/", "\")
        Ensure-Parent $dst
        Invoke-Git mv -- $item.old_path $item.new_path
        $after = Git-Text hash-object -- $item.new_path
        if ($after -ne $item.blob_before) { throw "Blob changed during move before rebinding: $($item.old_path)" }
        Add-Member -InputObject $item -NotePropertyName blob_after_move -NotePropertyValue $after
    }

    $qaTarget = Join-Path $RepoRoot ($QaTargetRel -replace "/", "\")
    Ensure-Parent $qaTarget
    Move-Item -LiteralPath $QaLocal -Destination $qaTarget
    Invoke-Git add -- $QaTargetRel

    $specLockPath = Join-Path $RepoRoot ($SpecLockRel -replace "/", "\")
    Replace-LiteralInFile $specLockPath @{
        '"contracts/' = '"governance/contracts/'
        '"docs/' = '"governance/docs/'
        '"r2_10_d3/' = '"research/current/r2_10_d3_a3/src/'
        '"RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1"' = '"ops/windows/r2_10_d3_a3/zero_review_qa.ps1"'
    }

    $qaPath = Join-Path $RepoRoot ($ActiveQaRel -replace "/", "\")
    $qaText = [System.IO.File]::ReadAllText($qaPath)
    $oldRoot = 'ROOT=Path(__file__).resolve().parent.parent'
    $newRoot = @'
def _repo_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / ".git").exists():
            return p
    raise RuntimeError("cannot locate repository root")

ROOT=_repo_root(Path(__file__).resolve())
'@.TrimEnd()
    $qaText = $qaText.Replace($oldRoot,$newRoot)
    $qaText = $qaText.Replace('LOCK=ROOT/"contracts"/"r2_10_d3_a3_spec_lock.json"','LOCK=ROOT/"governance"/"contracts"/"r2_10_d3_a3_spec_lock.json"')
    $qaText = $qaText.Replace('load_json("contracts/','load_json("governance/contracts/')
    $qaText = $qaText.Replace('acquire_path=ROOT/"r2_10_d3"/"acquire_d3_a3_fresh_sources.py"','acquire_path=ROOT/"research"/"current"/"r2_10_d3_a3"/"src"/"acquire_d3_a3_fresh_sources.py"')
    Write-Utf8NoBom $qaPath $qaText

    $qaTestPath = Join-Path $RepoRoot ($ActiveQaTestRel -replace "/", "\")
    $qaTestText = [System.IO.File]::ReadAllText($qaTestPath)
    $oldQaTest = 'ROOT=Path(__file__).resolve().parent.parent' + [Environment]::NewLine + 'QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"'
    $qaTestText = $qaTestText.Replace('QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"','QA=Path(__file__).with_name("qa_d3_a3_zero_review.py")')
    Write-Utf8NoBom $qaTestPath $qaTestText

    $workflowPath = Join-Path $RepoRoot ($ActiveWorkflowRel -replace "/", "\")
    Replace-LiteralInFile $workflowPath @{
        "'contracts/r2_10_d3_a3_*.json'" = "'governance/contracts/r2_10_d3_a3_*.json'"
        "'docs/R2_10_D3_A3_*.md'" = "'governance/docs/R2_10_D3_A3_*.md'"
        "'r2_10_d3/*d3_a3*.py'" = "'research/current/r2_10_d3_a3/src/*d3_a3*.py'"
        "r2_10_d3/test_d3_a3_source_acquisition.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_source_acquisition.py"
        "r2_10_d3/test_d3_a3_zero_review_qa.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_zero_review_qa.py"
        "r2_10_d3/qa_d3_a3_zero_review.py" = "research/current/r2_10_d3_a3/src/qa_d3_a3_zero_review.py"
    }

    $launcherPath = Join-Path $RepoRoot ($ActiveLauncherRel -replace "/", "\")
    $launcher = @'
param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot
Write-Host "=== R2.10-D3-A3.5 zero-review QA ==="
Write-Host "STATIC REPO QA ONLY - no dataset access, no network, no review, holdout sealed."
python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_source_acquisition.py .\research\current\r2_10_d3_a3\src\test_d3_a3_zero_review_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python .\research\current\r2_10_d3_a3\src\qa_d3_a3_zero_review.py --out .\evidence\r2_10\d3\a3\post_migration_zero_review_qa.json
exit $LASTEXITCODE
'@
    Write-Utf8NoBom $launcherPath $launcher

    $allowedContentChange = @($SpecLockRel,$ActiveQaRel,$ActiveQaTestRel,$ActiveWorkflowRel,$ActiveLauncherRel,"PROJECT_STATE.json")
    foreach ($item in $plan) {
        $now = Git-Text hash-object -- $item.new_path
        $changed = ($now -ne $item.blob_before)
        Add-Member -InputObject $item -NotePropertyName blob_after_rebind -NotePropertyValue $now
        Add-Member -InputObject $item -NotePropertyName content_changed -NotePropertyValue $changed
        if ($changed -and $item.new_path -notin $allowedContentChange) { throw "Unexpected content change: $($item.new_path)" }
    }

    $allowedRoot = @(".github",".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json","evidence","governance","ops","research","tools")
    $postTracked = @(& git ls-files)
    $rootEntries = @($postTracked | ForEach-Object { if ($_ -match '^([^/]+)/') { $Matches[1] } else { $_ } } | Sort-Object -Unique)
    $badRoot = @($rootEntries | Where-Object { $_ -notin $allowedRoot })
    if ($badRoot.Count -ne 0) { throw "Tracked root cleanliness FAIL: $($badRoot -join ', ')" }

    $statePath = Join-Path $RepoRoot "PROJECT_STATE.json"
    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "MIGRATION_EXECUTED_POST_QA_PENDING"
    $state.next_governance_action = "post-migration zero-review QA and migration commit"
    $state.scientific_execution_authorized = $false
    $state.holdout100 = "SEALED"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $mapRel = "governance/migrations/repo_gov_v2_path_map.json"
    $mapPath = Join-Path $RepoRoot ($mapRel -replace "/", "\")
    $mapObj = [ordered]@{
        governance = "REPO-GOV-V2"
        migration_base_head = $migrationBaseHead
        scientific_checkpoint_head = $ScientificHead
        moved_file_count = $plan.Count
        path_map = @($plan)
    }
    Write-Utf8NoBom $mapPath (($mapObj | ConvertTo-Json -Depth 8) + [Environment]::NewLine)

    python -m pytest ".\$ActiveSourceTestRel" ".\$ActiveQaTestRel" -q
    if ($LASTEXITCODE -ne 0) { throw "Post-migration contract/QA tests failed." }

    $postQaRel = "evidence/r2_10/d3/a3/post_migration_zero_review_qa.json"
    python ".\$ActiveQaRel" --out ".\$postQaRel"
    if ($LASTEXITCODE -ne 0) { throw "Post-migration zero-review QA failed." }
    $postQaPath = Join-Path $RepoRoot ($postQaRel -replace "/", "\")
    $postQa = Get-Content -Raw -LiteralPath $postQaPath | ConvertFrom-Json
    if ($postQa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS" -or [int]$postQa.checks_passed -ne 15 -or [int]$postQa.checks_failed -ne 0) {
        throw "Post-migration QA did not reproduce PASS 15/15."
    }

    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "REPO_GOV_V2_MIGRATION_COMPLETE_A3_5_REVALIDATED"
    $state.next_governance_action = "review and merge migration branch"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $reportRel = "governance/migrations/repo_gov_v2_report.json"
    $reportPath = Join-Path $RepoRoot ($reportRel -replace "/", "\")
    $report = [ordered]@{
        governance = "REPO-GOV-V2"
        status = "COMPLETE"
        verdict = "REPO_GOV_V2_MIGRATION_PASS"
        scientific_checkpoint_head = $ScientificHead
        migration_base_head = $migrationBaseHead
        migration_branch = $BranchName
        pre_migration_zero_review_qa = [ordered]@{ verdict=$qa.verdict; checks_passed=[int]$qa.checks_passed; checks_failed=[int]$qa.checks_failed }
        post_migration_zero_review_qa = [ordered]@{ verdict=$postQa.verdict; checks_passed=[int]$postQa.checks_passed; checks_failed=[int]$postQa.checks_failed }
        tracked_moves = $plan.Count
        tracked_root_entries = $rootEntries
        unexpected_root_entries = $badRoot
        scientific_execution_performed = $false
        dataset_access_performed = $false
        source_acquisition_performed = $false
        reconstruction_performed = $false
        scoring_performed = $false
        review_performed = $false
        holdout_accessed = $false
        holdout100 = "SEALED"
    }
    Write-Utf8NoBom $reportPath (($report | ConvertTo-Json -Depth 10) + [Environment]::NewLine)

    Invoke-Git add -A
    Invoke-Git commit -m "governance: migrate repository to REPO-GOV-V2 layout"
    $migrationCommit = Git-Text rev-parse HEAD

    Write-Host ""
    Write-Host "=== REPO-GOV-V2 MIGRATION PASS ==="
    Write-Host "branch           =" $BranchName
    Write-Host "migration_commit =" $migrationCommit
    Write-Host "pre-QA           = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "post-QA          = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "holdout100       = SEALED"
    Write-Host "Main remains untouched until review/merge."

    if ($Push) {
        Invoke-Git push -u origin $BranchName
        Write-Host "Migration branch pushed to origin."
    }
}
catch {
    Write-Host ""
    Write-Host "MIGRATION STOPPED:" $_.Exception.Message
    Write-Host "Main remains untouched. To abandon partial migration: git switch main"
    throw
}
) { return $true }
    return $false
}

function Get-LegacyLocalRootEntries([string[]]$TrackedPaths) {
    $rows = @()
    foreach ($item in @(Get-ChildItem -LiteralPath $RepoRoot -Force)) {
        if ($item.Name -eq ".git") { continue }
        $rel = $item.Name
        if ($rel -eq $QaLocalRel) { continue }
        if (-not (Test-LegacyLocalEntry $rel)) { continue }
        $trackedHere = @($TrackedPaths | Where-Object { $_ -eq $rel -or $_ -like "$rel/*" })
        if ($trackedHere.Count -eq 0) { $rows += $rel }
    }
    return @($rows | Sort-Object -Unique)
}

function Get-LocalArtifactInventory([string[]]$Entries) {
    $rows = @()
    foreach ($entry in $Entries) {
        $clean = $entry.TrimEnd("/")
        $src = Join-Path $RepoRoot ($clean -replace "/", "\")
        if (-not (Test-Path -LiteralPath $src)) { throw "Local artifact vanished during inventory: $clean" }
        $files = @()
        if (Test-Path -LiteralPath $src -PathType Leaf) {
            $files = @(Get-Item -LiteralPath $src)
        } else {
            $files = @(Get-ChildItem -LiteralPath $src -Recurse -File | Sort-Object FullName)
        }
        foreach ($file in $files) {
            $relFile = $file.FullName.Substring($RepoRoot.Length).TrimStart("\").Replace("\","/")
            $targetRel = "$LocalLegacyRel/$relFile"
            $rows += [pscustomobject]@{
                source_path = $relFile
                target_path = $targetRel
                bytes = [int64]$file.Length
                sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName).Hash.ToLower()
            }
        }
    }
    return $rows
}

function Assert-QaPass([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { throw "Required workstation QA artifact missing: $Path" }
    $q = Get-Content -Raw -LiteralPath $Path | ConvertFrom-Json
    if ($q.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS") { throw "Pre-migration QA verdict is not PASS: $($q.verdict)" }
    if ([int]$q.checks_passed -ne 15 -or [int]$q.checks_failed -ne 0) { throw "Pre-migration QA counts are not 15/0." }
    foreach ($field in @("fresh_image_access_performed","source_acquisition_performed","reconstruction_performed","scoring_performed","review_performed","holdout_accessed")) {
        if ($q.$field -ne $false) { throw "Pre-migration QA boundary violation: $field=$($q.$field)" }
    }
    return $q
}

function Get-TargetPath([string]$Rel) {
    if ($Rel -match '^(?:\.github|evidence|governance|ops|research|tools)/') { return $Rel }
    if ($Rel -like "contracts/*") { return "governance/$Rel" }
    if ($Rel -like "docs/*") { return "governance/$Rel" }
    if ($Rel -eq "lineage.md") { return "governance/lineage/lineage.md" }
    if ($Rel -eq "MANIFEST.json") { return "governance/legacy/MANIFEST.json" }
    if ($Rel -like "inputs/*") { return "research/$Rel" }
    if ($Rel -like "analysis/*") { return "research/archive/$Rel" }
    if ($Rel -like "r2_10_d3/*") { return "research/current/r2_10_d3_a3/src/" + $Rel.Substring("r2_10_d3/".Length) }
    if ($Rel -match '^(r2_[^/]+)/(.+)$') { return "research/archive/$($Matches[1])/$($Matches[2])" }
    if ($Rel -eq "RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1") { return "ops/windows/r2_10_d3_a3/zero_review_qa.ps1" }
    if ($Rel -match '^(RUN_|AUDIT_|INSPECT_).+\.ps1$') { return "ops/windows/archive/$Rel" }
    if ($Rel -match '^r2_.+\.(json|csv|zip)$') { return "evidence/legacy-root/$Rel" }
    if ($Rel -in @(".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json")) { return $Rel }
    throw "Unclassified tracked path: $Rel"
}

Write-Host "=== REPO-GOV-V2 migration preflight ==="
$currentHead = Git-Text rev-parse HEAD
Invoke-Git merge-base --is-ancestor $ScientificHead $currentHead

$prepDiffRaw = @(& git diff --name-only "$ScientificHead..$currentHead")
if ($LASTEXITCODE -ne 0) { throw "git diff preflight failed" }
$prepDiff = @($prepDiffRaw | Where-Object { $_ })
$unexpectedPrep = @($prepDiff | Where-Object { $_ -notin $AllowedPrepFiles })
if ($unexpectedPrep.Count -ne 0) { throw "Unexpected changes after scientific checkpoint: $($unexpectedPrep -join ', ')" }

$statusLines = @(& git status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0) { throw "git status failed" }
$badStatus = @()
foreach ($line in $statusLines) {
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    if ($line -eq "?? $QaLocalRel") { continue }
    $badStatus += $line
}
if ($badStatus.Count -ne 0) { throw ("Worktree is not clean enough for migration:" + [Environment]::NewLine + ($badStatus -join [Environment]::NewLine)) }

if (-not (Test-Path -LiteralPath $QaLocal)) { throw "Required workstation QA artifact missing: $QaLocal" }
$qa = Get-Content -Raw -LiteralPath $QaLocal | ConvertFrom-Json
if ($qa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS") { throw "Pre-migration QA verdict is not PASS: $($qa.verdict)" }
if ([int]$qa.checks_passed -ne 15 -or [int]$qa.checks_failed -ne 0) { throw "Pre-migration QA counts are not 15/0." }
foreach ($field in @("fresh_image_access_performed","source_acquisition_performed","reconstruction_performed","scoring_performed","review_performed","holdout_accessed")) {
    if ($qa.$field -ne $false) { throw "Pre-migration QA boundary violation: $field=$($qa.$field)" }
}

$tracked = @(& git ls-files)
if ($LASTEXITCODE -ne 0) { throw "git ls-files failed" }
$plan = @()
foreach ($rel in $tracked) {
    $target = Get-TargetPath $rel
    if ($target -ne $rel) {
        $plan += [pscustomobject]@{
            old_path = $rel
            new_path = $target
            blob_before = (Git-Text hash-object -- $rel)
        }
    }
}

Write-Host "Scientific checkpoint :" $ScientificHead
Write-Host "Current prep HEAD      :" $currentHead
Write-Host "Pre-migration QA       : PASS 15/15"
Write-Host "Tracked moves planned  :" $plan.Count
$plan | Select-Object -First 35 old_path,new_path | Format-Table -AutoSize
if ($plan.Count -gt 35) { Write-Host "... plus" ($plan.Count - 35) "additional tracked moves." }

if (-not $Execute) {
    Write-Host ""
    Write-Host "DRY RUN ONLY. No files changed."
    Write-Host "Run with -Execute to migrate on branch '$BranchName'."
    Write-Host "Add -Push if you want that migration branch pushed to origin."
    exit 0
}

if ((& git branch --list $BranchName).Trim()) { throw "Local migration branch already exists: $BranchName" }
Invoke-Git switch -c $BranchName
$migrationBaseHead = Git-Text rev-parse HEAD

try {
    foreach ($item in $plan) {
        $dst = Join-Path $RepoRoot ($item.new_path -replace "/", "\")
        Ensure-Parent $dst
        Invoke-Git mv -- $item.old_path $item.new_path
        $after = Git-Text hash-object -- $item.new_path
        if ($after -ne $item.blob_before) { throw "Blob changed during move before rebinding: $($item.old_path)" }
        Add-Member -InputObject $item -NotePropertyName blob_after_move -NotePropertyValue $after
    }

    $qaTarget = Join-Path $RepoRoot ($QaTargetRel -replace "/", "\")
    Ensure-Parent $qaTarget
    Move-Item -LiteralPath $QaLocal -Destination $qaTarget
    Invoke-Git add -- $QaTargetRel

    $specLockPath = Join-Path $RepoRoot ($SpecLockRel -replace "/", "\")
    Replace-LiteralInFile $specLockPath @{
        '"contracts/' = '"governance/contracts/'
        '"docs/' = '"governance/docs/'
        '"r2_10_d3/' = '"research/current/r2_10_d3_a3/src/'
        '"RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1"' = '"ops/windows/r2_10_d3_a3/zero_review_qa.ps1"'
    }

    $qaPath = Join-Path $RepoRoot ($ActiveQaRel -replace "/", "\")
    $qaText = [System.IO.File]::ReadAllText($qaPath)
    $oldRoot = 'ROOT=Path(__file__).resolve().parent.parent'
    $newRoot = @'
def _repo_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / ".git").exists():
            return p
    raise RuntimeError("cannot locate repository root")

ROOT=_repo_root(Path(__file__).resolve())
'@.TrimEnd()
    $qaText = $qaText.Replace($oldRoot,$newRoot)
    $qaText = $qaText.Replace('LOCK=ROOT/"contracts"/"r2_10_d3_a3_spec_lock.json"','LOCK=ROOT/"governance"/"contracts"/"r2_10_d3_a3_spec_lock.json"')
    $qaText = $qaText.Replace('load_json("contracts/','load_json("governance/contracts/')
    $qaText = $qaText.Replace('acquire_path=ROOT/"r2_10_d3"/"acquire_d3_a3_fresh_sources.py"','acquire_path=ROOT/"research"/"current"/"r2_10_d3_a3"/"src"/"acquire_d3_a3_fresh_sources.py"')
    Write-Utf8NoBom $qaPath $qaText

    $qaTestPath = Join-Path $RepoRoot ($ActiveQaTestRel -replace "/", "\")
    $qaTestText = [System.IO.File]::ReadAllText($qaTestPath)
    $oldQaTest = 'ROOT=Path(__file__).resolve().parent.parent' + [Environment]::NewLine + 'QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"'
    $qaTestText = $qaTestText.Replace('QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"','QA=Path(__file__).with_name("qa_d3_a3_zero_review.py")')
    Write-Utf8NoBom $qaTestPath $qaTestText

    $workflowPath = Join-Path $RepoRoot ($ActiveWorkflowRel -replace "/", "\")
    Replace-LiteralInFile $workflowPath @{
        "'contracts/r2_10_d3_a3_*.json'" = "'governance/contracts/r2_10_d3_a3_*.json'"
        "'docs/R2_10_D3_A3_*.md'" = "'governance/docs/R2_10_D3_A3_*.md'"
        "'r2_10_d3/*d3_a3*.py'" = "'research/current/r2_10_d3_a3/src/*d3_a3*.py'"
        "r2_10_d3/test_d3_a3_source_acquisition.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_source_acquisition.py"
        "r2_10_d3/test_d3_a3_zero_review_qa.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_zero_review_qa.py"
        "r2_10_d3/qa_d3_a3_zero_review.py" = "research/current/r2_10_d3_a3/src/qa_d3_a3_zero_review.py"
    }

    $launcherPath = Join-Path $RepoRoot ($ActiveLauncherRel -replace "/", "\")
    $launcher = @'
param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot
Write-Host "=== R2.10-D3-A3.5 zero-review QA ==="
Write-Host "STATIC REPO QA ONLY - no dataset access, no network, no review, holdout sealed."
python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_source_acquisition.py .\research\current\r2_10_d3_a3\src\test_d3_a3_zero_review_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python .\research\current\r2_10_d3_a3\src\qa_d3_a3_zero_review.py --out .\evidence\r2_10\d3\a3\post_migration_zero_review_qa.json
exit $LASTEXITCODE
'@
    Write-Utf8NoBom $launcherPath $launcher

    $allowedContentChange = @($SpecLockRel,$ActiveQaRel,$ActiveQaTestRel,$ActiveWorkflowRel,$ActiveLauncherRel,"PROJECT_STATE.json")
    foreach ($item in $plan) {
        $now = Git-Text hash-object -- $item.new_path
        $changed = ($now -ne $item.blob_before)
        Add-Member -InputObject $item -NotePropertyName blob_after_rebind -NotePropertyValue $now
        Add-Member -InputObject $item -NotePropertyName content_changed -NotePropertyValue $changed
        if ($changed -and $item.new_path -notin $allowedContentChange) { throw "Unexpected content change: $($item.new_path)" }
    }

    $allowedRoot = @(".github",".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json","evidence","governance","ops","research","tools")
    $postTracked = @(& git ls-files)
    $rootEntries = @($postTracked | ForEach-Object { if ($_ -match '^([^/]+)/') { $Matches[1] } else { $_ } } | Sort-Object -Unique)
    $badRoot = @($rootEntries | Where-Object { $_ -notin $allowedRoot })
    if ($badRoot.Count -ne 0) { throw "Tracked root cleanliness FAIL: $($badRoot -join ', ')" }

    $statePath = Join-Path $RepoRoot "PROJECT_STATE.json"
    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "MIGRATION_EXECUTED_POST_QA_PENDING"
    $state.next_governance_action = "post-migration zero-review QA and migration commit"
    $state.scientific_execution_authorized = $false
    $state.holdout100 = "SEALED"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $mapRel = "governance/migrations/repo_gov_v2_path_map.json"
    $mapPath = Join-Path $RepoRoot ($mapRel -replace "/", "\")
    $mapObj = [ordered]@{
        governance = "REPO-GOV-V2"
        migration_base_head = $migrationBaseHead
        scientific_checkpoint_head = $ScientificHead
        moved_file_count = $plan.Count
        path_map = @($plan)
    }
    Write-Utf8NoBom $mapPath (($mapObj | ConvertTo-Json -Depth 8) + [Environment]::NewLine)

    python -m pytest ".\$ActiveSourceTestRel" ".\$ActiveQaTestRel" -q
    if ($LASTEXITCODE -ne 0) { throw "Post-migration contract/QA tests failed." }

    $postQaRel = "evidence/r2_10/d3/a3/post_migration_zero_review_qa.json"
    python ".\$ActiveQaRel" --out ".\$postQaRel"
    if ($LASTEXITCODE -ne 0) { throw "Post-migration zero-review QA failed." }
    $postQaPath = Join-Path $RepoRoot ($postQaRel -replace "/", "\")
    $postQa = Get-Content -Raw -LiteralPath $postQaPath | ConvertFrom-Json
    if ($postQa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS" -or [int]$postQa.checks_passed -ne 15 -or [int]$postQa.checks_failed -ne 0) {
        throw "Post-migration QA did not reproduce PASS 15/15."
    }

    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "REPO_GOV_V2_MIGRATION_COMPLETE_A3_5_REVALIDATED"
    $state.next_governance_action = "review and merge migration branch"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $reportRel = "governance/migrations/repo_gov_v2_report.json"
    $reportPath = Join-Path $RepoRoot ($reportRel -replace "/", "\")
    $report = [ordered]@{
        governance = "REPO-GOV-V2"
        status = "COMPLETE"
        verdict = "REPO_GOV_V2_MIGRATION_PASS"
        scientific_checkpoint_head = $ScientificHead
        migration_base_head = $migrationBaseHead
        migration_branch = $BranchName
        pre_migration_zero_review_qa = [ordered]@{ verdict=$qa.verdict; checks_passed=[int]$qa.checks_passed; checks_failed=[int]$qa.checks_failed }
        post_migration_zero_review_qa = [ordered]@{ verdict=$postQa.verdict; checks_passed=[int]$postQa.checks_passed; checks_failed=[int]$postQa.checks_failed }
        tracked_moves = $plan.Count
        tracked_root_entries = $rootEntries
        unexpected_root_entries = $badRoot
        scientific_execution_performed = $false
        dataset_access_performed = $false
        source_acquisition_performed = $false
        reconstruction_performed = $false
        scoring_performed = $false
        review_performed = $false
        holdout_accessed = $false
        holdout100 = "SEALED"
    }
    Write-Utf8NoBom $reportPath (($report | ConvertTo-Json -Depth 10) + [Environment]::NewLine)

    Invoke-Git add -A
    Invoke-Git commit -m "governance: migrate repository to REPO-GOV-V2 layout"
    $migrationCommit = Git-Text rev-parse HEAD

    Write-Host ""
    Write-Host "=== REPO-GOV-V2 MIGRATION PASS ==="
    Write-Host "branch           =" $BranchName
    Write-Host "migration_commit =" $migrationCommit
    Write-Host "pre-QA           = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "post-QA          = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "holdout100       = SEALED"
    Write-Host "Main remains untouched until review/merge."

    if ($Push) {
        Invoke-Git push -u origin $BranchName
        Write-Host "Migration branch pushed to origin."
    }
}
catch {
    Write-Host ""
    Write-Host "MIGRATION STOPPED:" $_.Exception.Message
    Write-Host "Main remains untouched. To abandon partial migration: git switch main"
    throw
}
) {
        if (-not $gitignoreText.EndsWith([Environment]::NewLine)) { $gitignoreText += [Environment]::NewLine }
        $gitignoreText += [Environment]::NewLine + "# REPO-GOV-V2 local runtime evidence (preserved locally, not committed)" + [Environment]::NewLine + "/evidence/local/" + [Environment]::NewLine
        Write-Utf8NoBom $gitignorePath $gitignoreText
    }

    foreach ($item in $plan) {
        $dst = Join-Path $RepoRoot ($item.new_path -replace "/", "\")
        Ensure-Parent $dst
        Invoke-Git mv -- $item.old_path $item.new_path
        $after = Git-Text hash-object -- $item.new_path
        if ($after -ne $item.blob_before) { throw "Blob changed during move before rebinding: $($item.old_path)" }
        Add-Member -InputObject $item -NotePropertyName blob_after_move -NotePropertyValue $after
    }

    $qaTarget = Join-Path $RepoRoot ($QaTargetRel -replace "/", "\")
    Ensure-Parent $qaTarget
    Move-Item -LiteralPath $QaLocal -Destination $qaTarget
    Invoke-Git add -- $QaTargetRel

    $specLockPath = Join-Path $RepoRoot ($SpecLockRel -replace "/", "\")
    Replace-LiteralInFile $specLockPath @{
        '"contracts/' = '"governance/contracts/'
        '"docs/' = '"governance/docs/'
        '"r2_10_d3/' = '"research/current/r2_10_d3_a3/src/'
        '"RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1"' = '"ops/windows/r2_10_d3_a3/zero_review_qa.ps1"'
    }

    $qaPath = Join-Path $RepoRoot ($ActiveQaRel -replace "/", "\")
    $qaText = [System.IO.File]::ReadAllText($qaPath)
    $oldRoot = 'ROOT=Path(__file__).resolve().parent.parent'
    $newRoot = @'
def _repo_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / ".git").exists():
            return p
    raise RuntimeError("cannot locate repository root")

ROOT=_repo_root(Path(__file__).resolve())
'@.TrimEnd()
    $qaText = $qaText.Replace($oldRoot,$newRoot)
    $qaText = $qaText.Replace('LOCK=ROOT/"contracts"/"r2_10_d3_a3_spec_lock.json"','LOCK=ROOT/"governance"/"contracts"/"r2_10_d3_a3_spec_lock.json"')
    $qaText = $qaText.Replace('load_json("contracts/','load_json("governance/contracts/')
    $qaText = $qaText.Replace('acquire_path=ROOT/"r2_10_d3"/"acquire_d3_a3_fresh_sources.py"','acquire_path=ROOT/"research"/"current"/"r2_10_d3_a3"/"src"/"acquire_d3_a3_fresh_sources.py"')
    Write-Utf8NoBom $qaPath $qaText

    $qaTestPath = Join-Path $RepoRoot ($ActiveQaTestRel -replace "/", "\")
    $qaTestText = [System.IO.File]::ReadAllText($qaTestPath)
    $oldQaTest = 'ROOT=Path(__file__).resolve().parent.parent' + [Environment]::NewLine + 'QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"'
    $qaTestText = $qaTestText.Replace('QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"','QA=Path(__file__).with_name("qa_d3_a3_zero_review.py")')
    Write-Utf8NoBom $qaTestPath $qaTestText

    $workflowPath = Join-Path $RepoRoot ($ActiveWorkflowRel -replace "/", "\")
    Replace-LiteralInFile $workflowPath @{
        "'contracts/r2_10_d3_a3_*.json'" = "'governance/contracts/r2_10_d3_a3_*.json'"
        "'docs/R2_10_D3_A3_*.md'" = "'governance/docs/R2_10_D3_A3_*.md'"
        "'r2_10_d3/*d3_a3*.py'" = "'research/current/r2_10_d3_a3/src/*d3_a3*.py'"
        "r2_10_d3/test_d3_a3_source_acquisition.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_source_acquisition.py"
        "r2_10_d3/test_d3_a3_zero_review_qa.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_zero_review_qa.py"
        "r2_10_d3/qa_d3_a3_zero_review.py" = "research/current/r2_10_d3_a3/src/qa_d3_a3_zero_review.py"
    }

    $launcherPath = Join-Path $RepoRoot ($ActiveLauncherRel -replace "/", "\")
    $launcher = @'
param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot
Write-Host "=== R2.10-D3-A3.5 zero-review QA ==="
Write-Host "STATIC REPO QA ONLY - no dataset access, no network, no review, holdout sealed."
python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_source_acquisition.py .\research\current\r2_10_d3_a3\src\test_d3_a3_zero_review_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python .\research\current\r2_10_d3_a3\src\qa_d3_a3_zero_review.py --out .\evidence\r2_10\d3\a3\post_migration_zero_review_qa.json
exit $LASTEXITCODE
'@
    Write-Utf8NoBom $launcherPath $launcher

    $allowedContentChange = @($SpecLockRel,$ActiveQaRel,$ActiveQaTestRel,$ActiveWorkflowRel,$ActiveLauncherRel,"PROJECT_STATE.json")
    foreach ($item in $plan) {
        $now = Git-Text hash-object -- $item.new_path
        $changed = ($now -ne $item.blob_before)
        Add-Member -InputObject $item -NotePropertyName blob_after_rebind -NotePropertyValue $now
        Add-Member -InputObject $item -NotePropertyName content_changed -NotePropertyValue $changed
        if ($changed -and $item.new_path -notin $allowedContentChange) { throw "Unexpected content change: $($item.new_path)" }
    }

    $allowedRoot = @(".github",".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json","evidence","governance","ops","research","tools")
    $postTracked = @(& git ls-files)
    $rootEntries = @($postTracked | ForEach-Object { if ($_ -match '^([^/]+)/') { $Matches[1] } else { $_ } } | Sort-Object -Unique)
    $badRoot = @($rootEntries | Where-Object { $_ -notin $allowedRoot })
    if ($badRoot.Count -ne 0) { throw "Tracked root cleanliness FAIL: $($badRoot -join ', ')" }

    $statePath = Join-Path $RepoRoot "PROJECT_STATE.json"
    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "MIGRATION_EXECUTED_POST_QA_PENDING"
    $state.next_governance_action = "post-migration zero-review QA and migration commit"
    $state.scientific_execution_authorized = $false
    $state.holdout100 = "SEALED"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $mapRel = "governance/migrations/repo_gov_v2_path_map.json"
    $mapPath = Join-Path $RepoRoot ($mapRel -replace "/", "\")
    $mapObj = [ordered]@{
        governance = "REPO-GOV-V2"
        migration_base_head = $migrationBaseHead
        scientific_checkpoint_head = $ScientificHead
        moved_file_count = $plan.Count
        path_map = @($plan)
    }
    Write-Utf8NoBom $mapPath (($mapObj | ConvertTo-Json -Depth 8) + [Environment]::NewLine)

    python -m pytest ".\$ActiveSourceTestRel" ".\$ActiveQaTestRel" -q
    if ($LASTEXITCODE -ne 0) { throw "Post-migration contract/QA tests failed." }

    $postQaRel = "evidence/r2_10/d3/a3/post_migration_zero_review_qa.json"
    python ".\$ActiveQaRel" --out ".\$postQaRel"
    if ($LASTEXITCODE -ne 0) { throw "Post-migration zero-review QA failed." }
    $postQaPath = Join-Path $RepoRoot ($postQaRel -replace "/", "\")
    $postQa = Get-Content -Raw -LiteralPath $postQaPath | ConvertFrom-Json
    if ($postQa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS" -or [int]$postQa.checks_passed -ne 15 -or [int]$postQa.checks_failed -ne 0) {
        throw "Post-migration QA did not reproduce PASS 15/15."
    }

    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "REPO_GOV_V2_MIGRATION_COMPLETE_A3_5_REVALIDATED"
    $state.next_governance_action = "review and merge migration branch"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $reportRel = "governance/migrations/repo_gov_v2_report.json"
    $reportPath = Join-Path $RepoRoot ($reportRel -replace "/", "\")
    $report = [ordered]@{
        governance = "REPO-GOV-V2"
        status = "COMPLETE"
        verdict = "REPO_GOV_V2_MIGRATION_PASS"
        scientific_checkpoint_head = $ScientificHead
        migration_base_head = $migrationBaseHead
        migration_branch = $BranchName
        pre_migration_zero_review_qa = [ordered]@{ verdict=$qa.verdict; checks_passed=[int]$qa.checks_passed; checks_failed=[int]$qa.checks_failed }
        post_migration_zero_review_qa = [ordered]@{ verdict=$postQa.verdict; checks_passed=[int]$postQa.checks_passed; checks_failed=[int]$postQa.checks_failed }
        tracked_moves = $plan.Count
        tracked_root_entries = $rootEntries
        unexpected_root_entries = $badRoot
        scientific_execution_performed = $false
        dataset_access_performed = $false
        source_acquisition_performed = $false
        reconstruction_performed = $false
        scoring_performed = $false
        review_performed = $false
        holdout_accessed = $false
        holdout100 = "SEALED"
    }
    Write-Utf8NoBom $reportPath (($report | ConvertTo-Json -Depth 10) + [Environment]::NewLine)

    Invoke-Git add -A
    Invoke-Git commit -m "governance: migrate repository to REPO-GOV-V2 layout"
    $migrationCommit = Git-Text rev-parse HEAD

    Write-Host ""
    Write-Host "=== REPO-GOV-V2 MIGRATION PASS ==="
    Write-Host "branch           =" $BranchName
    Write-Host "migration_commit =" $migrationCommit
    Write-Host "pre-QA           = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "post-QA          = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "holdout100       = SEALED"
    Write-Host "Main remains untouched until review/merge."

    if ($Push) {
        Invoke-Git push -u origin $BranchName
        Write-Host "Migration branch pushed to origin."
    }
}
catch {
    Write-Host ""
    Write-Host "MIGRATION STOPPED:" $_.Exception.Message
    Write-Host "Main remains untouched. To abandon partial migration: git switch main"
    throw
}
) { return $true }
    if ($p -match '^r2_.+(_results|_evidence|_object_evidence)    if ($Rel -match '^(?:\.github|evidence|governance|ops|research|tools)/') { return $Rel }
    if ($Rel -like "contracts/*") { return "governance/$Rel" }
    if ($Rel -like "docs/*") { return "governance/$Rel" }
    if ($Rel -eq "lineage.md") { return "governance/lineage/lineage.md" }
    if ($Rel -eq "MANIFEST.json") { return "governance/legacy/MANIFEST.json" }
    if ($Rel -like "inputs/*") { return "research/$Rel" }
    if ($Rel -like "analysis/*") { return "research/archive/$Rel" }
    if ($Rel -like "r2_10_d3/*") { return "research/current/r2_10_d3_a3/src/" + $Rel.Substring("r2_10_d3/".Length) }
    if ($Rel -match '^(r2_[^/]+)/(.+)$') { return "research/archive/$($Matches[1])/$($Matches[2])" }
    if ($Rel -eq "RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1") { return "ops/windows/r2_10_d3_a3/zero_review_qa.ps1" }
    if ($Rel -match '^(RUN_|AUDIT_|INSPECT_).+\.ps1$') { return "ops/windows/archive/$Rel" }
    if ($Rel -match '^r2_.+\.(json|csv|zip)$') { return "evidence/legacy-root/$Rel" }
    if ($Rel -in @(".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json")) { return $Rel }
    throw "Unclassified tracked path: $Rel"
}

Write-Host "=== REPO-GOV-V2 migration preflight ==="
$currentHead = Git-Text rev-parse HEAD
Invoke-Git merge-base --is-ancestor $ScientificHead $currentHead

$prepDiffRaw = @(& git diff --name-only "$ScientificHead..$currentHead")
if ($LASTEXITCODE -ne 0) { throw "git diff preflight failed" }
$prepDiff = @($prepDiffRaw | Where-Object { $_ })
$unexpectedPrep = @($prepDiff | Where-Object { $_ -notin $AllowedPrepFiles })
if ($unexpectedPrep.Count -ne 0) { throw "Unexpected changes after scientific checkpoint: $($unexpectedPrep -join ', ')" }

$statusLines = @(& git status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0) { throw "git status failed" }
$badStatus = @()
foreach ($line in $statusLines) {
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    if ($line -eq "?? $QaLocalRel") { continue }
    $badStatus += $line
}
if ($badStatus.Count -ne 0) { throw ("Worktree is not clean enough for migration:" + [Environment]::NewLine + ($badStatus -join [Environment]::NewLine)) }

if (-not (Test-Path -LiteralPath $QaLocal)) { throw "Required workstation QA artifact missing: $QaLocal" }
$qa = Get-Content -Raw -LiteralPath $QaLocal | ConvertFrom-Json
if ($qa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS") { throw "Pre-migration QA verdict is not PASS: $($qa.verdict)" }
if ([int]$qa.checks_passed -ne 15 -or [int]$qa.checks_failed -ne 0) { throw "Pre-migration QA counts are not 15/0." }
foreach ($field in @("fresh_image_access_performed","source_acquisition_performed","reconstruction_performed","scoring_performed","review_performed","holdout_accessed")) {
    if ($qa.$field -ne $false) { throw "Pre-migration QA boundary violation: $field=$($qa.$field)" }
}

$tracked = @(& git ls-files)
if ($LASTEXITCODE -ne 0) { throw "git ls-files failed" }
$plan = @()
foreach ($rel in $tracked) {
    $target = Get-TargetPath $rel
    if ($target -ne $rel) {
        $plan += [pscustomobject]@{
            old_path = $rel
            new_path = $target
            blob_before = (Git-Text hash-object -- $rel)
        }
    }
}

Write-Host "Scientific checkpoint :" $ScientificHead
Write-Host "Current prep HEAD      :" $currentHead
Write-Host "Pre-migration QA       : PASS 15/15"
Write-Host "Tracked moves planned  :" $plan.Count
$plan | Select-Object -First 35 old_path,new_path | Format-Table -AutoSize
if ($plan.Count -gt 35) { Write-Host "... plus" ($plan.Count - 35) "additional tracked moves." }

if (-not $Execute) {
    Write-Host ""
    Write-Host "DRY RUN ONLY. No files changed."
    Write-Host "Run with -Execute to migrate on branch '$BranchName'."
    Write-Host "Add -Push if you want that migration branch pushed to origin."
    exit 0
}

if ((& git branch --list $BranchName).Trim()) { throw "Local migration branch already exists: $BranchName" }
Invoke-Git switch -c $BranchName
$migrationBaseHead = Git-Text rev-parse HEAD

try {
    foreach ($item in $plan) {
        $dst = Join-Path $RepoRoot ($item.new_path -replace "/", "\")
        Ensure-Parent $dst
        Invoke-Git mv -- $item.old_path $item.new_path
        $after = Git-Text hash-object -- $item.new_path
        if ($after -ne $item.blob_before) { throw "Blob changed during move before rebinding: $($item.old_path)" }
        Add-Member -InputObject $item -NotePropertyName blob_after_move -NotePropertyValue $after
    }

    $qaTarget = Join-Path $RepoRoot ($QaTargetRel -replace "/", "\")
    Ensure-Parent $qaTarget
    Move-Item -LiteralPath $QaLocal -Destination $qaTarget
    Invoke-Git add -- $QaTargetRel

    $specLockPath = Join-Path $RepoRoot ($SpecLockRel -replace "/", "\")
    Replace-LiteralInFile $specLockPath @{
        '"contracts/' = '"governance/contracts/'
        '"docs/' = '"governance/docs/'
        '"r2_10_d3/' = '"research/current/r2_10_d3_a3/src/'
        '"RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1"' = '"ops/windows/r2_10_d3_a3/zero_review_qa.ps1"'
    }

    $qaPath = Join-Path $RepoRoot ($ActiveQaRel -replace "/", "\")
    $qaText = [System.IO.File]::ReadAllText($qaPath)
    $oldRoot = 'ROOT=Path(__file__).resolve().parent.parent'
    $newRoot = @'
def _repo_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / ".git").exists():
            return p
    raise RuntimeError("cannot locate repository root")

ROOT=_repo_root(Path(__file__).resolve())
'@.TrimEnd()
    $qaText = $qaText.Replace($oldRoot,$newRoot)
    $qaText = $qaText.Replace('LOCK=ROOT/"contracts"/"r2_10_d3_a3_spec_lock.json"','LOCK=ROOT/"governance"/"contracts"/"r2_10_d3_a3_spec_lock.json"')
    $qaText = $qaText.Replace('load_json("contracts/','load_json("governance/contracts/')
    $qaText = $qaText.Replace('acquire_path=ROOT/"r2_10_d3"/"acquire_d3_a3_fresh_sources.py"','acquire_path=ROOT/"research"/"current"/"r2_10_d3_a3"/"src"/"acquire_d3_a3_fresh_sources.py"')
    Write-Utf8NoBom $qaPath $qaText

    $qaTestPath = Join-Path $RepoRoot ($ActiveQaTestRel -replace "/", "\")
    $qaTestText = [System.IO.File]::ReadAllText($qaTestPath)
    $oldQaTest = 'ROOT=Path(__file__).resolve().parent.parent' + [Environment]::NewLine + 'QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"'
    $qaTestText = $qaTestText.Replace('QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"','QA=Path(__file__).with_name("qa_d3_a3_zero_review.py")')
    Write-Utf8NoBom $qaTestPath $qaTestText

    $workflowPath = Join-Path $RepoRoot ($ActiveWorkflowRel -replace "/", "\")
    Replace-LiteralInFile $workflowPath @{
        "'contracts/r2_10_d3_a3_*.json'" = "'governance/contracts/r2_10_d3_a3_*.json'"
        "'docs/R2_10_D3_A3_*.md'" = "'governance/docs/R2_10_D3_A3_*.md'"
        "'r2_10_d3/*d3_a3*.py'" = "'research/current/r2_10_d3_a3/src/*d3_a3*.py'"
        "r2_10_d3/test_d3_a3_source_acquisition.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_source_acquisition.py"
        "r2_10_d3/test_d3_a3_zero_review_qa.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_zero_review_qa.py"
        "r2_10_d3/qa_d3_a3_zero_review.py" = "research/current/r2_10_d3_a3/src/qa_d3_a3_zero_review.py"
    }

    $launcherPath = Join-Path $RepoRoot ($ActiveLauncherRel -replace "/", "\")
    $launcher = @'
param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot
Write-Host "=== R2.10-D3-A3.5 zero-review QA ==="
Write-Host "STATIC REPO QA ONLY - no dataset access, no network, no review, holdout sealed."
python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_source_acquisition.py .\research\current\r2_10_d3_a3\src\test_d3_a3_zero_review_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python .\research\current\r2_10_d3_a3\src\qa_d3_a3_zero_review.py --out .\evidence\r2_10\d3\a3\post_migration_zero_review_qa.json
exit $LASTEXITCODE
'@
    Write-Utf8NoBom $launcherPath $launcher

    $allowedContentChange = @($SpecLockRel,$ActiveQaRel,$ActiveQaTestRel,$ActiveWorkflowRel,$ActiveLauncherRel,"PROJECT_STATE.json")
    foreach ($item in $plan) {
        $now = Git-Text hash-object -- $item.new_path
        $changed = ($now -ne $item.blob_before)
        Add-Member -InputObject $item -NotePropertyName blob_after_rebind -NotePropertyValue $now
        Add-Member -InputObject $item -NotePropertyName content_changed -NotePropertyValue $changed
        if ($changed -and $item.new_path -notin $allowedContentChange) { throw "Unexpected content change: $($item.new_path)" }
    }

    $allowedRoot = @(".github",".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json","evidence","governance","ops","research","tools")
    $postTracked = @(& git ls-files)
    $rootEntries = @($postTracked | ForEach-Object { if ($_ -match '^([^/]+)/') { $Matches[1] } else { $_ } } | Sort-Object -Unique)
    $badRoot = @($rootEntries | Where-Object { $_ -notin $allowedRoot })
    if ($badRoot.Count -ne 0) { throw "Tracked root cleanliness FAIL: $($badRoot -join ', ')" }

    $statePath = Join-Path $RepoRoot "PROJECT_STATE.json"
    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "MIGRATION_EXECUTED_POST_QA_PENDING"
    $state.next_governance_action = "post-migration zero-review QA and migration commit"
    $state.scientific_execution_authorized = $false
    $state.holdout100 = "SEALED"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $mapRel = "governance/migrations/repo_gov_v2_path_map.json"
    $mapPath = Join-Path $RepoRoot ($mapRel -replace "/", "\")
    $mapObj = [ordered]@{
        governance = "REPO-GOV-V2"
        migration_base_head = $migrationBaseHead
        scientific_checkpoint_head = $ScientificHead
        moved_file_count = $plan.Count
        path_map = @($plan)
    }
    Write-Utf8NoBom $mapPath (($mapObj | ConvertTo-Json -Depth 8) + [Environment]::NewLine)

    python -m pytest ".\$ActiveSourceTestRel" ".\$ActiveQaTestRel" -q
    if ($LASTEXITCODE -ne 0) { throw "Post-migration contract/QA tests failed." }

    $postQaRel = "evidence/r2_10/d3/a3/post_migration_zero_review_qa.json"
    python ".\$ActiveQaRel" --out ".\$postQaRel"
    if ($LASTEXITCODE -ne 0) { throw "Post-migration zero-review QA failed." }
    $postQaPath = Join-Path $RepoRoot ($postQaRel -replace "/", "\")
    $postQa = Get-Content -Raw -LiteralPath $postQaPath | ConvertFrom-Json
    if ($postQa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS" -or [int]$postQa.checks_passed -ne 15 -or [int]$postQa.checks_failed -ne 0) {
        throw "Post-migration QA did not reproduce PASS 15/15."
    }

    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "REPO_GOV_V2_MIGRATION_COMPLETE_A3_5_REVALIDATED"
    $state.next_governance_action = "review and merge migration branch"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $reportRel = "governance/migrations/repo_gov_v2_report.json"
    $reportPath = Join-Path $RepoRoot ($reportRel -replace "/", "\")
    $report = [ordered]@{
        governance = "REPO-GOV-V2"
        status = "COMPLETE"
        verdict = "REPO_GOV_V2_MIGRATION_PASS"
        scientific_checkpoint_head = $ScientificHead
        migration_base_head = $migrationBaseHead
        migration_branch = $BranchName
        pre_migration_zero_review_qa = [ordered]@{ verdict=$qa.verdict; checks_passed=[int]$qa.checks_passed; checks_failed=[int]$qa.checks_failed }
        post_migration_zero_review_qa = [ordered]@{ verdict=$postQa.verdict; checks_passed=[int]$postQa.checks_passed; checks_failed=[int]$postQa.checks_failed }
        tracked_moves = $plan.Count
        tracked_root_entries = $rootEntries
        unexpected_root_entries = $badRoot
        scientific_execution_performed = $false
        dataset_access_performed = $false
        source_acquisition_performed = $false
        reconstruction_performed = $false
        scoring_performed = $false
        review_performed = $false
        holdout_accessed = $false
        holdout100 = "SEALED"
    }
    Write-Utf8NoBom $reportPath (($report | ConvertTo-Json -Depth 10) + [Environment]::NewLine)

    Invoke-Git add -A
    Invoke-Git commit -m "governance: migrate repository to REPO-GOV-V2 layout"
    $migrationCommit = Git-Text rev-parse HEAD

    Write-Host ""
    Write-Host "=== REPO-GOV-V2 MIGRATION PASS ==="
    Write-Host "branch           =" $BranchName
    Write-Host "migration_commit =" $migrationCommit
    Write-Host "pre-QA           = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "post-QA          = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "holdout100       = SEALED"
    Write-Host "Main remains untouched until review/merge."

    if ($Push) {
        Invoke-Git push -u origin $BranchName
        Write-Host "Migration branch pushed to origin."
    }
}
catch {
    Write-Host ""
    Write-Host "MIGRATION STOPPED:" $_.Exception.Message
    Write-Host "Main remains untouched. To abandon partial migration: git switch main"
    throw
}
) { return $true }
    return $false
}

function Get-LocalArtifactInventory([string[]]$Entries) {
    $rows = @()
    foreach ($entry in $Entries) {
        $clean = $entry.TrimEnd("/")
        $src = Join-Path $RepoRoot ($clean -replace "/", "\")
        if (-not (Test-Path -LiteralPath $src)) { throw "Local artifact vanished during inventory: $clean" }
        $files = @()
        if (Test-Path -LiteralPath $src -PathType Leaf) {
            $files = @(Get-Item -LiteralPath $src)
        } else {
            $files = @(Get-ChildItem -LiteralPath $src -Recurse -File | Sort-Object FullName)
        }
        foreach ($file in $files) {
            $relFile = $file.FullName.Substring($RepoRoot.Length).TrimStart("\").Replace("\","/")
            $targetRel = "$LocalLegacyRel/$relFile"
            $rows += [pscustomobject]@{
                source_path = $relFile
                target_path = $targetRel
                bytes = [int64]$file.Length
                sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName).Hash.ToLower()
            }
        }
    }
    return $rows
}

function Assert-QaPass([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { throw "Required workstation QA artifact missing: $Path" }
    $q = Get-Content -Raw -LiteralPath $Path | ConvertFrom-Json
    if ($q.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS") { throw "Pre-migration QA verdict is not PASS: $($q.verdict)" }
    if ([int]$q.checks_passed -ne 15 -or [int]$q.checks_failed -ne 0) { throw "Pre-migration QA counts are not 15/0." }
    foreach ($field in @("fresh_image_access_performed","source_acquisition_performed","reconstruction_performed","scoring_performed","review_performed","holdout_accessed")) {
        if ($q.$field -ne $false) { throw "Pre-migration QA boundary violation: $field=$($q.$field)" }
    }
    return $q
}

function Get-TargetPath([string]$Rel) {
    if ($Rel -match '^(?:\.github|evidence|governance|ops|research|tools)/') { return $Rel }
    if ($Rel -like "contracts/*") { return "governance/$Rel" }
    if ($Rel -like "docs/*") { return "governance/$Rel" }
    if ($Rel -eq "lineage.md") { return "governance/lineage/lineage.md" }
    if ($Rel -eq "MANIFEST.json") { return "governance/legacy/MANIFEST.json" }
    if ($Rel -like "inputs/*") { return "research/$Rel" }
    if ($Rel -like "analysis/*") { return "research/archive/$Rel" }
    if ($Rel -like "r2_10_d3/*") { return "research/current/r2_10_d3_a3/src/" + $Rel.Substring("r2_10_d3/".Length) }
    if ($Rel -match '^(r2_[^/]+)/(.+)$') { return "research/archive/$($Matches[1])/$($Matches[2])" }
    if ($Rel -eq "RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1") { return "ops/windows/r2_10_d3_a3/zero_review_qa.ps1" }
    if ($Rel -match '^(RUN_|AUDIT_|INSPECT_).+\.ps1$') { return "ops/windows/archive/$Rel" }
    if ($Rel -match '^r2_.+\.(json|csv|zip)$') { return "evidence/legacy-root/$Rel" }
    if ($Rel -in @(".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json")) { return $Rel }
    throw "Unclassified tracked path: $Rel"
}

Write-Host "=== REPO-GOV-V2 migration preflight ==="
$currentHead = Git-Text rev-parse HEAD
Invoke-Git merge-base --is-ancestor $ScientificHead $currentHead

$prepDiffRaw = @(& git diff --name-only "$ScientificHead..$currentHead")
if ($LASTEXITCODE -ne 0) { throw "git diff preflight failed" }
$prepDiff = @($prepDiffRaw | Where-Object { $_ })
$unexpectedPrep = @($prepDiff | Where-Object { $_ -notin $AllowedPrepFiles })
if ($unexpectedPrep.Count -ne 0) { throw "Unexpected changes after scientific checkpoint: $($unexpectedPrep -join ', ')" }

$statusLines = @(& git status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0) { throw "git status failed" }
$badStatus = @()
foreach ($line in $statusLines) {
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    if ($line -eq "?? $QaLocalRel") { continue }
    $badStatus += $line
}
if ($badStatus.Count -ne 0) { throw ("Worktree is not clean enough for migration:" + [Environment]::NewLine + ($badStatus -join [Environment]::NewLine)) }

if (-not (Test-Path -LiteralPath $QaLocal)) { throw "Required workstation QA artifact missing: $QaLocal" }
$qa = Get-Content -Raw -LiteralPath $QaLocal | ConvertFrom-Json
if ($qa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS") { throw "Pre-migration QA verdict is not PASS: $($qa.verdict)" }
if ([int]$qa.checks_passed -ne 15 -or [int]$qa.checks_failed -ne 0) { throw "Pre-migration QA counts are not 15/0." }
foreach ($field in @("fresh_image_access_performed","source_acquisition_performed","reconstruction_performed","scoring_performed","review_performed","holdout_accessed")) {
    if ($qa.$field -ne $false) { throw "Pre-migration QA boundary violation: $field=$($qa.$field)" }
}

$tracked = @(& git ls-files)
if ($LASTEXITCODE -ne 0) { throw "git ls-files failed" }
$plan = @()
foreach ($rel in $tracked) {
    $target = Get-TargetPath $rel
    if ($target -ne $rel) {
        $plan += [pscustomobject]@{
            old_path = $rel
            new_path = $target
            blob_before = (Git-Text hash-object -- $rel)
        }
    }
}

Write-Host "Scientific checkpoint :" $ScientificHead
Write-Host "Current prep HEAD      :" $currentHead
Write-Host "Pre-migration QA       : PASS 15/15"
Write-Host "Tracked moves planned  :" $plan.Count
$plan | Select-Object -First 35 old_path,new_path | Format-Table -AutoSize
if ($plan.Count -gt 35) { Write-Host "... plus" ($plan.Count - 35) "additional tracked moves." }

if (-not $Execute) {
    Write-Host ""
    Write-Host "DRY RUN ONLY. No files changed."
    Write-Host "Run with -Execute to migrate on branch '$BranchName'."
    Write-Host "Add -Push if you want that migration branch pushed to origin."
    exit 0
}

if ((& git branch --list $BranchName).Trim()) { throw "Local migration branch already exists: $BranchName" }
Invoke-Git switch -c $BranchName
$migrationBaseHead = Git-Text rev-parse HEAD

try {
    foreach ($item in $plan) {
        $dst = Join-Path $RepoRoot ($item.new_path -replace "/", "\")
        Ensure-Parent $dst
        Invoke-Git mv -- $item.old_path $item.new_path
        $after = Git-Text hash-object -- $item.new_path
        if ($after -ne $item.blob_before) { throw "Blob changed during move before rebinding: $($item.old_path)" }
        Add-Member -InputObject $item -NotePropertyName blob_after_move -NotePropertyValue $after
    }

    $qaTarget = Join-Path $RepoRoot ($QaTargetRel -replace "/", "\")
    Ensure-Parent $qaTarget
    Move-Item -LiteralPath $QaLocal -Destination $qaTarget
    Invoke-Git add -- $QaTargetRel

    $specLockPath = Join-Path $RepoRoot ($SpecLockRel -replace "/", "\")
    Replace-LiteralInFile $specLockPath @{
        '"contracts/' = '"governance/contracts/'
        '"docs/' = '"governance/docs/'
        '"r2_10_d3/' = '"research/current/r2_10_d3_a3/src/'
        '"RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1"' = '"ops/windows/r2_10_d3_a3/zero_review_qa.ps1"'
    }

    $qaPath = Join-Path $RepoRoot ($ActiveQaRel -replace "/", "\")
    $qaText = [System.IO.File]::ReadAllText($qaPath)
    $oldRoot = 'ROOT=Path(__file__).resolve().parent.parent'
    $newRoot = @'
def _repo_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / ".git").exists():
            return p
    raise RuntimeError("cannot locate repository root")

ROOT=_repo_root(Path(__file__).resolve())
'@.TrimEnd()
    $qaText = $qaText.Replace($oldRoot,$newRoot)
    $qaText = $qaText.Replace('LOCK=ROOT/"contracts"/"r2_10_d3_a3_spec_lock.json"','LOCK=ROOT/"governance"/"contracts"/"r2_10_d3_a3_spec_lock.json"')
    $qaText = $qaText.Replace('load_json("contracts/','load_json("governance/contracts/')
    $qaText = $qaText.Replace('acquire_path=ROOT/"r2_10_d3"/"acquire_d3_a3_fresh_sources.py"','acquire_path=ROOT/"research"/"current"/"r2_10_d3_a3"/"src"/"acquire_d3_a3_fresh_sources.py"')
    Write-Utf8NoBom $qaPath $qaText

    $qaTestPath = Join-Path $RepoRoot ($ActiveQaTestRel -replace "/", "\")
    $qaTestText = [System.IO.File]::ReadAllText($qaTestPath)
    $oldQaTest = 'ROOT=Path(__file__).resolve().parent.parent' + [Environment]::NewLine + 'QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"'
    $qaTestText = $qaTestText.Replace('QA=ROOT/"r2_10_d3"/"qa_d3_a3_zero_review.py"','QA=Path(__file__).with_name("qa_d3_a3_zero_review.py")')
    Write-Utf8NoBom $qaTestPath $qaTestText

    $workflowPath = Join-Path $RepoRoot ($ActiveWorkflowRel -replace "/", "\")
    Replace-LiteralInFile $workflowPath @{
        "'contracts/r2_10_d3_a3_*.json'" = "'governance/contracts/r2_10_d3_a3_*.json'"
        "'docs/R2_10_D3_A3_*.md'" = "'governance/docs/R2_10_D3_A3_*.md'"
        "'r2_10_d3/*d3_a3*.py'" = "'research/current/r2_10_d3_a3/src/*d3_a3*.py'"
        "r2_10_d3/test_d3_a3_source_acquisition.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_source_acquisition.py"
        "r2_10_d3/test_d3_a3_zero_review_qa.py" = "research/current/r2_10_d3_a3/src/test_d3_a3_zero_review_qa.py"
        "r2_10_d3/qa_d3_a3_zero_review.py" = "research/current/r2_10_d3_a3/src/qa_d3_a3_zero_review.py"
    }

    $launcherPath = Join-Path $RepoRoot ($ActiveLauncherRel -replace "/", "\")
    $launcher = @'
param()
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$RepoRoot = (& git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve repository root." }
Set-Location $RepoRoot
Write-Host "=== R2.10-D3-A3.5 zero-review QA ==="
Write-Host "STATIC REPO QA ONLY - no dataset access, no network, no review, holdout sealed."
python -m pytest .\research\current\r2_10_d3_a3\src\test_d3_a3_source_acquisition.py .\research\current\r2_10_d3_a3\src\test_d3_a3_zero_review_qa.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python .\research\current\r2_10_d3_a3\src\qa_d3_a3_zero_review.py --out .\evidence\r2_10\d3\a3\post_migration_zero_review_qa.json
exit $LASTEXITCODE
'@
    Write-Utf8NoBom $launcherPath $launcher

    $allowedContentChange = @($SpecLockRel,$ActiveQaRel,$ActiveQaTestRel,$ActiveWorkflowRel,$ActiveLauncherRel,"PROJECT_STATE.json")
    foreach ($item in $plan) {
        $now = Git-Text hash-object -- $item.new_path
        $changed = ($now -ne $item.blob_before)
        Add-Member -InputObject $item -NotePropertyName blob_after_rebind -NotePropertyValue $now
        Add-Member -InputObject $item -NotePropertyName content_changed -NotePropertyValue $changed
        if ($changed -and $item.new_path -notin $allowedContentChange) { throw "Unexpected content change: $($item.new_path)" }
    }

    $allowedRoot = @(".github",".gitignore","README.md","GOVERNANCE.md","PROJECT_STATE.json","evidence","governance","ops","research","tools")
    $postTracked = @(& git ls-files)
    $rootEntries = @($postTracked | ForEach-Object { if ($_ -match '^([^/]+)/') { $Matches[1] } else { $_ } } | Sort-Object -Unique)
    $badRoot = @($rootEntries | Where-Object { $_ -notin $allowedRoot })
    if ($badRoot.Count -ne 0) { throw "Tracked root cleanliness FAIL: $($badRoot -join ', ')" }

    $statePath = Join-Path $RepoRoot "PROJECT_STATE.json"
    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "MIGRATION_EXECUTED_POST_QA_PENDING"
    $state.next_governance_action = "post-migration zero-review QA and migration commit"
    $state.scientific_execution_authorized = $false
    $state.holdout100 = "SEALED"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $mapRel = "governance/migrations/repo_gov_v2_path_map.json"
    $mapPath = Join-Path $RepoRoot ($mapRel -replace "/", "\")
    $mapObj = [ordered]@{
        governance = "REPO-GOV-V2"
        migration_base_head = $migrationBaseHead
        scientific_checkpoint_head = $ScientificHead
        moved_file_count = $plan.Count
        path_map = @($plan)
    }
    Write-Utf8NoBom $mapPath (($mapObj | ConvertTo-Json -Depth 8) + [Environment]::NewLine)

    python -m pytest ".\$ActiveSourceTestRel" ".\$ActiveQaTestRel" -q
    if ($LASTEXITCODE -ne 0) { throw "Post-migration contract/QA tests failed." }

    $postQaRel = "evidence/r2_10/d3/a3/post_migration_zero_review_qa.json"
    python ".\$ActiveQaRel" --out ".\$postQaRel"
    if ($LASTEXITCODE -ne 0) { throw "Post-migration zero-review QA failed." }
    $postQaPath = Join-Path $RepoRoot ($postQaRel -replace "/", "\")
    $postQa = Get-Content -Raw -LiteralPath $postQaPath | ConvertFrom-Json
    if ($postQa.verdict -ne "D3_A3_ZERO_REVIEW_QA_PASS" -or [int]$postQa.checks_passed -ne 15 -or [int]$postQa.checks_failed -ne 0) {
        throw "Post-migration QA did not reproduce PASS 15/15."
    }

    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $state.status = "REPO_GOV_V2_MIGRATION_COMPLETE_A3_5_REVALIDATED"
    $state.next_governance_action = "review and merge migration branch"
    Write-Utf8NoBom $statePath (($state | ConvertTo-Json -Depth 20) + [Environment]::NewLine)

    $reportRel = "governance/migrations/repo_gov_v2_report.json"
    $reportPath = Join-Path $RepoRoot ($reportRel -replace "/", "\")
    $report = [ordered]@{
        governance = "REPO-GOV-V2"
        status = "COMPLETE"
        verdict = "REPO_GOV_V2_MIGRATION_PASS"
        scientific_checkpoint_head = $ScientificHead
        migration_base_head = $migrationBaseHead
        migration_branch = $BranchName
        pre_migration_zero_review_qa = [ordered]@{ verdict=$qa.verdict; checks_passed=[int]$qa.checks_passed; checks_failed=[int]$qa.checks_failed }
        post_migration_zero_review_qa = [ordered]@{ verdict=$postQa.verdict; checks_passed=[int]$postQa.checks_passed; checks_failed=[int]$postQa.checks_failed }
        tracked_moves = $plan.Count
        tracked_root_entries = $rootEntries
        unexpected_root_entries = $badRoot
        scientific_execution_performed = $false
        dataset_access_performed = $false
        source_acquisition_performed = $false
        reconstruction_performed = $false
        scoring_performed = $false
        review_performed = $false
        holdout_accessed = $false
        holdout100 = "SEALED"
    }
    Write-Utf8NoBom $reportPath (($report | ConvertTo-Json -Depth 10) + [Environment]::NewLine)

    Invoke-Git add -A
    Invoke-Git commit -m "governance: migrate repository to REPO-GOV-V2 layout"
    $migrationCommit = Git-Text rev-parse HEAD

    Write-Host ""
    Write-Host "=== REPO-GOV-V2 MIGRATION PASS ==="
    Write-Host "branch           =" $BranchName
    Write-Host "migration_commit =" $migrationCommit
    Write-Host "pre-QA           = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "post-QA          = D3_A3_ZERO_REVIEW_QA_PASS 15/15"
    Write-Host "holdout100       = SEALED"
    Write-Host "Main remains untouched until review/merge."

    if ($Push) {
        Invoke-Git push -u origin $BranchName
        Write-Host "Migration branch pushed to origin."
    }
}
catch {
    Write-Host ""
    Write-Host "MIGRATION STOPPED:" $_.Exception.Message
    Write-Host "Main remains untouched. To abandon partial migration: git switch main"
    throw
}
