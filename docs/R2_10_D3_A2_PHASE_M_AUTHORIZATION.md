# R2.10-D3-A2 — Phase M One-Shot Bundle Materialization Authorization

Status: **AUTHORIZED / ONE-SHOT / HUMAN REVIEW LOCKED**

Date: 2026-09-21

## Purpose

Authorize exactly one attempt to materialize the already-specified blinded reviewer/private bundles.

This authorization does **not** authorize any human inspection, label creation, label validation, score attachment, evaluation, threshold selection, risk analysis, or holdout access.

## Bound specification

- D3-A2 spec lock blob:
  `a4fab259fd9a0a626ed8e66f5a2760994dbdc928`
- D3-A2 protocol blob:
  `9d4dbe57973cb1e3761b3c1f70c677024173d312`
- D3-A2 zero-review QA blob:
  `51bb46dd15a42029134ba2f7b6557497479a0e31`

## Phase-M authorization

Authorization token:

`R2.10-D3-A2-M-51bb46dd`

Authorization gate blob:

`60133d71f97d187b6e2cd07ffad298073102a56a`

Launcher:

`RUN_R2_10_D3_A2_PHASE_M_BUNDLE_WINDOWS.ps1`

Launcher blob:

`104115764de9dcb538d5a5f67499df9de365fa1b`

Frozen materializer blob:

`9095e9fe36afb4816832854e2a4c9c0e3a5f5d7e`

## One-shot semantics

The launcher writes:

`D:\I2A\r2_10_d3_a2_phase_m_attempt_started.json`

**before** invoking the materializer or reading fresh source/render bytes through it.

The authorization is consumed by attempt, not by successful completion.

If execution stops after the marker exists:

- do not rerun;
- preserve reviewer/private output trees as-is;
- return console/output evidence for adjudication.

Automatic retry is forbidden.

## Authorized operations

Only:

- verify the authorization and exact materializer blob;
- read the frozen fresh manifest/source RGBA inputs;
- read the frozen D2-A result/render set;
- create the opaque reviewer bundle H001..H100;
- create the separate private mapping/provenance tree;
- write materialization result and opaque reviewer manifest.

## Still forbidden

- opening reviewer cases for human inspection;
- human review;
- label creation or validation;
- exposing Hxxx↔case_id mapping to reviewer;
- candidate score/rank/joint-score access;
- rerendering/rescoring;
- thresholds/risk analysis;
- GT/historical-label access;
- holdout access.

Current phase flags:

`bundle_materialization_authorized = true`

`human_review_authorized = false`

`label_validation_authorized = false`

## Authorization QA

Evidence:

`evidence/r2_10_d3_a2_phase_m_authorization_qa.json`

Git blob:

`238c1d5b005e31dd4bf1793b15e37664e51eca92`

Verdict:

`D3_A2_PHASE_M_AUTHORIZATION_QA_PASS`

Checks: **13 PASS / 0 FAIL**.

## Required next gate after successful materialization

`D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS`

Even a successful Phase-M run does not authorize human review.


## Pre-attempt Windows PowerShell 5.1 compatibility repair

The first workstation invocation stopped at the marker-write line because Windows PowerShell 5.1 does not support `Set-Content -Encoding utf8NoBOM`.

Classification:

`PRE_ATTEMPT_WINDOWS_POWERSHELL_5_1_COMPATIBILITY_REPAIR`

The error occurred before successful marker write and before materializer invocation. No scientific/materializer contract changed.

Repaired launcher blob:

`0257ef76e2a6fa0b298fcfc2c098611033d73130`

The repair uses `System.IO.File.WriteAllText(..., UTF8Encoding(false))`, preserving the invariant that the one-shot marker is written before fresh-data access. Existing-marker detection remains fail-closed.

Compatibility-repair QA:

`evidence/r2_10_d3_a2_phase_m_compatibility_repair_qa.json`

Git blob:

`4bfa436fa12522d56d23afdfba270b6e9792b7ef`

Verdict:

`D3_A2_PHASE_M_PRE_ATTEMPT_COMPATIBILITY_REPAIR_PASS`

Checks: **14 PASS / 0 FAIL**.

Authorization token remains `R2.10-D3-A2-M-51bb46dd`; Phase M remains one-shot, automatic retry remains false, and human review/label validation remain unauthorized.
