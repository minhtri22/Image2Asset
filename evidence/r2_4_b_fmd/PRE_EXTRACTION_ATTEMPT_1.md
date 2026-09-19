# R2.4-B-FMD workstation attempt 1 — pre-extraction path-resolution failure

Date: 2026-09-19

Classification:

    PRE_EXTRACTION_PATH_RESOLUTION_FAILURE
    NO_DIAGNOSTIC_VERDICT

Observed:

    === R2.4-B-FMD LABEL-FREE EXTRACTION ===
    local DINO snapshot loaded
    FileNotFoundError:
    C:\Users\minht\r2_4_b_results\assets\case_manifest.csv

Root cause:

The wrapper defaults for CaseManifest, ArchivedOof, and OutDir were relative paths. [System.IO.Path]::GetFullPath() resolved those paths against the process current directory, which was C:\Users\minht, rather than against the repository root on D:.

Scientific boundary:

- case manifest was not read;
- no source/render case loop started;
- no per-view score rows were produced;
- no labels were used;
- no FMD hypothesis was adjudicated;
- PO-DINO-MVC-v1 remains closed from the parent R2.4-B result;
- holdout100 remains sealed.

Fix:

- add Resolve-RepoPath;
- all relative FMD paths now resolve against the repository root;
- absolute user-supplied paths remain absolute;
- wrapper validates resolved paths before invoking the extractor;
- static contract test forbids direct GetFullPath(CaseManifest) regression.

QA:

    commit 661f4615edca11251f58a709e08cff73a623e6f1
    Compile PASS
    Feature-library tests PASS
    Governance tests PASS
    Runtime-integrity tests PASS
    FMD contract tests 14/14 PASS
    GitHub Actions PASS
