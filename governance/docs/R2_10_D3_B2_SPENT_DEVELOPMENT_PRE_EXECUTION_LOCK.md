# R2.10 D3-B2 — Spent-Development Pre-Execution Lock

**Date:** 2026-09-23  
**Status:** `PRE_EXECUTION_LOCKED / EXECUTOR_BINDING_REQUIRED / NO SCIENTIFIC EXTRACTION YET`

## Purpose

Freeze the exact spent-development Phase-S execution plane for D3-B2 before any D3-A2/D3-A3 representation extraction.

This is a bounded pre-execution lock. It does not read a scientific image, run DINO/XFeat, score a scientific case, read spent labels, or open holdout100.

Reserved authorization token:

`R2.10-D3-B2-S-85246348`

The token is inactive until an exact corpus-bound executor/launcher is implemented and passes zero-science/static QA against this lock.

## Frozen development plane

Exactly 200 spent-development cases / 20 object clusters:

- D3-A2 exact100: 10 objects × 10 cases;
- D3-A3 exact100: 10 objects × 10 cases;
- exact 26 neutral views per case;
- combined order = D3-A2 frozen manifest order, then D3-A3 frozen M1 manifest order;
- cluster identity = `<cohort>::<object_id>`.

D3-A2 source/render evidence is bound by:

- fresh manifest SHA-256 `706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`;
- source hash digest `5199d908b4f786503d8e4b1d0780487b427420e8702cb2b341ac208f39c0b239`;
- D2-A result SHA-256 `02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62`;
- render-set SHA-256 `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`.

D3-A3 source/render evidence is bound by:

- M1 manifest SHA-256 `78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a`;
- ordered case-ID SHA-256 `03cb37fd9319aa68a7406a6ce592d164d5d79d6c3b932481fe8b04eee991f5ac`;
- M3 canonical render inventory SHA-256 `8c1b446956a25f84ef6025136915b0ca9189024c29b0af9becb257daeae1f33f`;
- final render-set SHA-256 `e55dc72dd3ced67580bc363df18cd13bdc772b4008a6fd2a39f70dd1ff14aa4d`.

No case substitution or object exclusion is allowed.

## Runtime/model lock

Scientific Phase-S must use:

- Python 3.12.10;
- NumPy 1.26.4;
- Torch 2.13.0 family;
- DINO on `Intel(R) Arc(TM) 140V GPU (16GB)` via XPU;
- XFeat on CPU;
- local model/repository only; no network model fetch.

DINO remains `facebook/dino-vitb16` at revision `f010b0593df30cda23c40c5fb62811f21e53f5ec` with the frozen weight and source blobs.

XFeat remains commit `e92685f57f8318b18725c5c8c0bd28c7fe188d9a`, frozen weight, `top_k=1024`, detection threshold `0.05`.

The qualified D3-B2 core/adapters remain unchanged.

## LOOCV execution lock

Exactly 20 folds.

For each fold:

1. hold out one entire `<cohort>::<object_id>` cluster (10 cases);
2. fit PCA-64 using source + render foreground DINO tokens from the other 19 clusters only;
3. fit Arm-C ridge (`lambda=1e-3`) from co-active canonical cells in those same 19 clusters only;
4. score all 10 held-out cases for A/B/C;
5. never expose labels/private mappings during fitting or score production.

No held-out representation may enter fold fitting.

## Frozen historical CONTROL

CONTROL is not recomputed.

D3-A2 CONTROL is recovered from the formally closed D2-E plane:

- joint CSV SHA-256 `4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66`;
- full joint-plane SHA-256 `cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520`.

D3-A3 CONTROL is recovered from the frozen D3-B plane:

- joint CSV SHA-256 `0dd7921e81b3a93e0e1da622814f5061850a1a696855405c0824f2c07b20f265`;
- full joint-plane SHA-256 `da70780e95dbbf49d51931464253a77c5aeaea4e0f71aaff305528c9eb462d87`.

### CONTROL view-provenance clarification

The historical conjunctive CONTROL is composed from two independently maximized specialist scalars. It therefore has no single scientifically defined `best_view`.

A fake view ID must not be invented.

A/B/C score planes retain `best_view`; CONTROL instead records immutable source-plane provenance. This changes no historical score and performs no recomputation.

## Phase-S exact outputs

Root:

`D:\I2A\r2_10_d3_b2_spent`

Required:

- `d3_b2_a_oof_scores.csv` — 200 rows;
- `d3_b2_b_oof_scores.csv` — 200 rows;
- `d3_b2_c_oof_scores.csv` — 200 rows;
- `d3_b2_control_scores.csv` — 200 recovered rows;
- `d3_b2_fold_model_digests.json` — exact 20 PCA + 20 ridge digests;
- `d3_b2_phase_s_provenance.json`;
- `d3_b2_score_freeze.json`.

All four planes must have identical case identity/order.

The score-freeze must hash all four planes and explicitly state:

- labels read before freeze = false;
- private mappings read before freeze = false;
- holdout100 = SEALED.

## Stop rules

Any input/runtime/model hash mismatch, missing/extra case/view, leakage into fold fitting, PCA/ridge invalidity, non-finite representation/score, CONTROL hash/order mismatch, or downstream-field contamination causes STOP.

No case-specific retry, object exclusion, arm tuning, PCA/grid/lambda changes, orientation flips or fourth-arm search are allowed.

Resumability is permitted only by whole object-cluster feature cache with exact provenance validation. It may not depend on scores or labels.

## Label boundary

Phase-S is strictly label-free.

The D3-A2 diagnostic label-set and D3-A3 primary labels/private mappings remain sealed during Phase-S. Their known hashes are recorded only so a later post-freeze evaluation authorization can bind exact artifacts without changing this score-production program.

No arm comparison/evaluation is performed in Phase-S.

## Authorization state

At this lock:

- implementation package = qualified;
- cohort/runtime/LOOCV/arm/control/output/stop semantics = frozen;
- reserved Phase-S token = issued;
- exact corpus-bound executor blob = not yet bound;
- scientific execution = **not yet active**;
- spent labels/mappings = locked;
- holdout100 = SEALED.

## Next bounded step

Implement the exact corpus-bound Phase-S executor/launcher against this lock and run zero-science/static executor QA using synthetic manifests/control stubs only.

If that executor QA PASSes, activation is a narrow governance update: bind exact executor/launcher blobs and set Phase-S authorization active. No scientific design field may change.

Only then may representation extraction begin.
