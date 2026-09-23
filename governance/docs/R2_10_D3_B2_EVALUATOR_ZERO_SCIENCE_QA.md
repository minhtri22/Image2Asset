# R2.10 D3-B2 — Evaluator / Launcher Zero-Science QA

**Date:** 2026-09-23  
**Verdict:** `D3_B2_EVALUATOR_ZERO_SCIENCE_QA_PASS`

## Scope

This step implemented and qualified the exact post-score-freeze D3-B2 spent-development evaluator and Windows launcher.

No real D3-A2/D3-A3 score plane, spent label, private mapping, fresh evidence or holdout was opened during QA.

## Exact package

- evaluator: `research/current/r2_10_d3_a3/src/run_d3_b2_evaluation.py`
  - Git blob: `95bdf31430154a4507a0b7639f8113945537308e`
  - SHA-256: `894d6f1b32354ca38b240c7f6da08d0ac75f76f2222ba97f84d63e6212121aa4`
- tests: `research/current/r2_10_d3_a3/src/test_d3_b2_evaluation.py`
  - Git blob: `5c95f51f0c822192fb1ab74f1c053a8a874fed1c`
- QA runner: `research/current/r2_10_d3_a3/src/qa_d3_b2_evaluation.py`
  - Git blob: `384f1dc813e9e74e46446a9ee7fd93f246ebd6da`
- science launcher: `ops/windows/r2_10_d3_a3/d3_b2_evaluate.ps1`
  - Git blob: `cb560460375389e110a90bdbe3cffbe56db00b55`
- QA launcher: `ops/windows/r2_10_d3_a3/d3_b2_evaluator_qa.ps1`
  - Git blob: `250b4d7c8794e43bde71916d44ad048af1476fb8`

The evaluator binds the frozen evaluation-scope lock:

`fd63e3024356e620b1aeb2b791966f01dd4c3c1b`

## Zero-science QA

Synthetic test groups: **9/9 PASS**.

Repeat execution: byte-identical.

Static launcher checks: **14/14 PASS**.

The QA verifies:

- exact ordinal concordance direction and tie semantics;
- same-object versus cross-object pair eligibility;
- duplicate bootstrap draws remain multiplicity weights on original cluster identities;
- paired arm/CONTROL bootstrap under exact PCG64 seed;
- exact percentile CI method;
- opaque-ID mapping join cannot be inferred from row order;
- inactive authorization fails before score/label/mapping access;
- B2 gate and selection semantics;
- secondary metrics cannot enter the gate evaluator;
- evaluator/launcher Git-blob binding;
- full absolute artifact paths are printed for the user.

## Bootstrap performance

The evaluator does not perform 10,000 Python loops over all case pairs.

It first reduces each arm to exact original-cluster pair numerator/denominator matrices, then applies the 10,000 frozen cluster multiplicity vectors using vectorized matrix operations.

This changes computational cost only. Duplicate-cluster and paired-bootstrap semantics remain exactly those frozen by the evaluation authorization.

## Real-data boundary

After this QA:

- evaluation scope = frozen;
- evaluator/launcher = qualified and bound;
- evaluation execution = **inactive**;
- real spent labels = not read;
- real private mappings = not read;
- real metrics = not computed;
- fresh validation = closed;
- threshold/product-risk = closed;
- holdout100 = SEALED.

## Next bounded step

The next step is governance-only activation.

Activation may only:

1. retain the exact scope-lock, evaluator and launcher blobs;
2. set `evaluation_execution_authorized=false -> true`;
3. change status to active.

It may not alter score hashes, label/mapping identities, metric/bootstrap semantics, gates, selection rule, fresh/threshold/product-risk boundaries or holdout state.

Only after that activation may the launcher read the exact spent labels/mappings and compute `C_cross / Delta / paired bootstrap CI / B2-G1..G6`.
