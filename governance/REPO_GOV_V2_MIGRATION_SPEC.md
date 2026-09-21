# REPO-GOV-V2 Migration Specification

Date: 2026-09-21
Status: FROZEN MIGRATION SPECIFICATION

Trigger: repository root accumulated historical stage directories, launchers, result files, monolithic control files, and active code in one namespace.

The migration is scheduled at the D3-A3.5 boundary. Workstation zero-review QA has passed, while source acquisition, reconstruction, scoring, primary review, and holdout access remain closed.

Scientific non-effect:
- may move tracked files with git mv;
- may create governance/layout indexes;
- may rebind active operational paths;
- may move the local D3-A3.5 workstation QA JSON into structured evidence;
- may rerun the same static zero-review QA.
- may not change cohort, views, reviewer modality/rubric, labels, scores, thresholds, risk, or holdout.

Deterministic mapping:
- contracts/** -> governance/contracts/**
- docs/** -> governance/docs/**
- lineage.md -> governance/lineage/lineage.md
- MANIFEST.json -> governance/legacy/MANIFEST.json
- inputs/** -> research/inputs/**
- analysis/** -> research/archive/analysis/**
- r2_10_d3/** -> research/current/r2_10_d3_a3/src/**
- every other top-level r2_*/** -> research/archive/<original-top-level>/**
- active RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1 -> ops/windows/r2_10_d3_a3/zero_review_qa.ps1
- other root RUN_*.ps1, AUDIT_*.ps1, INSPECT_*.ps1 -> ops/windows/archive/**
- root r2_*.json|csv|zip -> evidence/legacy-root/**
- local D3-A3.5 workstation QA JSON -> evidence/r2_10/d3/a3/zero_review_qa_workstation.json

Content preservation: every tracked move records pre-move Git blob SHA and verifies it after move. Only the active spec lock, active zero-review QA script/test/workflow/launcher, PROJECT_STATE.json, and migration-generated reports may change content for path rebinding.

Execution isolation: migration runs on local branch repo-gov-v2-migration. Main remains untouched until explicit review and merge.

Required preflight:
- current history descends from scientific checkpoint f1b43aeb6681a179d8e2a383f9c1962b851ce3fb;
- commits after checkpoint touch only REPO-GOV-V2 preparation files;
- no tracked local modification;
- workstation QA verdict is D3_A3_ZERO_REVIEW_QA_PASS with 15 passed / 0 failed;
- no source acquisition/reconstruction/scoring/review/holdout access.

Required post-migration gate:
- D3_A3_ZERO_REVIEW_QA_PASS
- 15/15 checks
- tracked root cleanliness PASS
- holdout100 SEALED

Only after review/merge may A3.6 be considered.

## Local untracked runtime artifacts

Historical runtime outputs that exist locally but were never tracked by Git are not treated as migration corruption. They are classified separately from tracked repository content.

Recognized legacy local artifacts are preserved byte-for-byte under:

    evidence/local/legacy-root/

The migration records SHA-256 and byte size for every preserved local file in:

    governance/migrations/repo_gov_v2_local_artifacts.json

The directory `evidence/local/` is added to `.gitignore`; local runtime artifacts are therefore not silently promoted into repository history. Unknown untracked content still causes a hard stop and requires explicit classification.

The current D3-A3.5 workstation QA artifact is not classified as legacy-local evidence. It is separately validated as PASS 15/15 and moved into structured tracked evidence.
