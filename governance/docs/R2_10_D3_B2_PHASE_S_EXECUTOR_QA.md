# R2.10 D3-B2 — Phase-S Executor / Launcher Zero-Science QA

**Date:** 2026-09-23  
**Verdict:** `D3_B2_PHASE_S_EXECUTOR_QA_PASS`

## Scope

This step implemented and qualified the exact corpus-bound Phase-S executor/launcher required by the frozen spent-development pre-execution lock.

The QA was synthetic/static only. It did not open a D3-A2/D3-A3 scientific manifest, extract a scientific representation, score a scientific case, read spent labels/private mappings, or touch holdout100.

## Exact package

- executor: `research/current/r2_10_d3_a3/src/run_d3_b2_phase_s.py`
  - Git blob: `7987410db0c746e5dcdcb979907062a71d14b3a7`
  - local SHA-256: `17a2623e8d5669ca74eb7d15d44a3e6480f2e22a49bd633f4c3971b0baded142`
- tests: `research/current/r2_10_d3_a3/src/test_d3_b2_phase_s_executor.py`
  - Git blob: `64d134938263d396dc9c37c98e9adabeb5f73fef`
- QA runner: `research/current/r2_10_d3_a3/src/qa_d3_b2_phase_s_executor.py`
  - Git blob: `387876699054d45cb1adc7254279fe70f71df8e2`
- scientific launcher: `ops/windows/r2_10_d3_a3/d3_b2_phase_s.ps1`
  - Git blob: `76a7135500fb167abb55578a4bba07ec33e5ed5c`
- QA launcher: `ops/windows/r2_10_d3_a3/d3_b2_phase_s_executor_qa.ps1`
  - Git blob: `1c32750ca75932240d05864c97fd9490fa195583`
- frozen pre-execution lock:
  - Git blob: `1165fe3c740fed3f802532f4992e326c838d6943`

## QA result

**10/10 synthetic test groups PASS.**

Repeat run was byte-identical.

The suite verified:

1. exact synthetic 200-case / 20-cluster resolution;
2. exact 20-fold whole-object LOOCV construction;
3. manifest/inventory hash mismatch fail-closed behavior;
4. exact runtime guard behavior for Python 3.12.10, NumPy 1.26.4, Torch 2.13.0 family and XPU device identity;
5. inactive authorization stops before scientific corpus access;
6. immutable CONTROL recovery and identity/hash validation without inventing `best_view`;
7. separate A/B/C versus CONTROL output schemas and score freeze;
8. score-freeze rejection of labels/downstream fields/fake views;
9. whole-cluster cache identity binding to input hashes plus executor/model/runtime provenance;
10. prelock/token and CLI boundary invariants.

The executor CLI deliberately has no `--labels` or `--private-mapping` argument.

## Cache resumability hardening

A completed feature cache can be reused only if:

- exactly 10 cases belong to the cluster;
- every source/render input hash matches;
- executor blob matches;
- launcher blob matches;
- DINO/XFeat model identities match;
- runtime identities match;
- every cached artifact hash matches the completion manifest.

A partial cache or provenance mismatch stops execution. Automatic retry is not performed.

## Authorization state

The binding contract is:

`governance/contracts/r2_10_d3_b2_phase_s_execution_authorization.json`

It is intentionally committed as:

`authorized = false`

Status:

`EXECUTOR_QA_PASS_INACTIVE_PENDING_EXPLICIT_ACTIVATION`

Thus this QA PASS does **not** itself open scientific execution.

The reserved token remains:

`R2.10-D3-B2-S-85246348`

Labels, private mappings, evaluation, fresh validation, threshold/product-risk work and holdout100 remain closed.

## Next bounded step

The next step is governance-only Phase-S activation.

It may only:

- change the exact authorization contract from inactive to active;
- retain the same pre-execution lock blob;
- retain the exact executor and launcher blobs;
- retain all label/mapping/evaluation/holdout prohibitions.

No code or scientific-design field may change during activation.

Only after that activation may the exact Phase-S launcher access D3-A2/D3-A3 source/render evidence and perform the frozen label-free score-production program.
