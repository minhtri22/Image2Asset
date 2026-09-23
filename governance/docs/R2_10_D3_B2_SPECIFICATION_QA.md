# R2.10 D3-B2 — Specification QA / Zero-Science Interface Qualification

**Date:** 2026-09-23  
**Verdict:** `D3_B2_SPECIFICATION_QA_PASS`

## Scope

This QA qualifies only the frozen D3-B2 specification and its pre-scalar interfaces. No scientific feature extraction, case scoring, spent-label access, fresh validation, threshold/product-risk work, or holdout access was performed.

## Exact bindings

- specification blob: `c7f9947475bd2cfc03bcb280e5668d146590c70a`
- specification contract blob: `497cb83cff5b5a2f96f2441dc15b13c5ae92bc4d`
- QA runner blob: `3788435601af9be768b3ca6b40ed865b6881aaa7`
- QA evidence blob: `d1db71c839adc6fdc82ed639c094f97a7889ca2b`

DINO interface bindings:
- scorer: `dbb7a656a114b9a168320a1d2f8ef23dbbfb6c9f`
- scoring library: `f33e781faae20c51a1735ae1d7a116caac626b5c`
- model-source validator: `81dcaeb26e00168ee4b8eb483672b81b221fdb95`

XFeat interface bindings:
- historical adapter: `7b7468f2ca03aa1cd333907d73887c76533cfc5e`
- historical matching library: `ac3ad368957b028e2a70e62ac2b34a840270f368`
- pinned upstream `modules/xfeat.py`: `ce6c512d10d1e060e2264ba71725f81a3d31f0d4`
- pinned upstream `modules/model.py`: `57539fd35f881348b6bf9887738c7b56a6cbea4f`

## Static interface qualification

**18/18 PASS.**

The exact DINO source confirms:
- pre-scalar `last_hidden_state[0,1:]`;
- square patch-grid guard;
- hidden size 768;
- image size 224 / patch size 16, hence native 14x14 patch grid;
- historical foreground patch-mask threshold 0.25.

The exact pinned XFeat source confirms:
- sparse outputs `keypoints`, `scores`, `descriptors`;
- 64-D descriptor interface;
- valid returned feature filter `scores > 0`;
- historical `top_k=1024`;
- historical detection threshold `0.05`;
- pair-level scalarization occurs downstream of descriptor extraction.

No model inference was needed for these checks.

## Synthetic qualification

**30/30 PASS**, plus deterministic repeat PASS.

Covered mechanisms:
- deterministic PCA-64 shape/sign/rank guards;
- DINO foreground projection and background-zero semantics;
- CSP-14 coordinate boundaries and out-of-range fail-closed behavior;
- XFeat per-cell weighted descriptor aggregation and max-reliability gate;
- A/B/C exact 128-D fused token shapes and L2 normalization;
- non-trivial B gating;
- fixed-lambda ridge residualization for C;
- XFeat-only residual preservation;
- symmetric nearest-neighbor scoring;
- exact max-of-26 case aggregation;
- exact 20-fold leave-one-object-out exclusion;
- score-freeze label/downstream-field guard.

Aggregate: **49/49 PASS** = 18 static + 30 synthetic + 1 repeat-determinism check.

## Scientific boundary

At QA close:

- `scientific_feature_extraction_performed = false`
- `scientific_case_scoring_performed = false`
- `spent_labels_read = false`
- `private_mapping_read = false`
- `fresh_validation_performed = false`
- `holdout100 = SEALED`

D3-B remains formally closed and unchanged.

This QA does **not** authorize D3-B2 implementation or A/B/C scientific execution.

## Next allowed step

A separate bounded **D3-B2 implementation + zero-science implementation QA** may now be opened.

That step may implement the already-frozen feature adapters, CSP-14 bridge, fold-local PCA, Arm-C ridge residualization, A/B/C scorer, OOF leakage guards and score-freeze machinery, but must test them only with synthetic data / static source bindings.

Scientific feature extraction on the spent development corpus remains closed until that implementation package passes its own QA and receives separate execution authorization.
