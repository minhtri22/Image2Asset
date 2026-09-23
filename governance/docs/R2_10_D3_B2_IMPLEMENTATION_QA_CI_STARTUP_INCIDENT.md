# R2.10 D3-B2 — Zero-Science Implementation QA CI Startup Incident

**Date:** 2026-09-23

## Classification

`CI_STARTUP_FAILURE_NO_RUNNER_NO_STEPS`

This is an infrastructure/plumbing failure, not a D3-B2 implementation failure and not a scientific failure.

## Exact run

- workflow: `R2.10 D3-B2 implementation QA`
- workflow run: `35812068432`
- job: `107025613196`
- head: `57e34e1c4b823ab17d16f65489c3c1c77705f18f`
- run conclusion: `failure`
- job conclusion: `failure`
- job steps returned by GitHub: `[]`

No checkout, Python setup, dependency installation, compilation, synthetic test, implementation QA runner, or artifact upload step executed.

## Exact-current-tree static audit

A read-only connector audit against the exact committed files passed all 29 static implementation-QA checks:

- specification / contract / specification-QA bindings;
- core, adapters and test blob bindings;
- science authorization false;
- no scientific-corpus resolver in core/adapters;
- DINO model/revision/weight/pre-scalar tap/mask bindings;
- XFeat commit/weight/top-k/detection-threshold/pre-scalar output bindings;
- CSP-14 / PCA-64 / ridge lambda / exact A-B-C bindings;
- exact-20 LOOCV guard;
- exact-200 score-freeze guard;
- label-free score-plane guard;
- A/B/C distinctness test presence;
- synthetic-only test-suite boundary.

Static audit result: `29/29 PASS`.

Static audit alone does not close implementation QA because the exact committed synthetic implementation tests still require execution.

## Boundary

This incident did not:

- extract D3-A2/D3-A3 DINO/XFeat features;
- score a scientific case;
- read spent labels;
- read a private mapping;
- use fresh evidence;
- perform threshold/product-risk work;
- access `holdout100`.

`holdout100 = SEALED`.

## Disposition

D3-B2 remains:

`IMPLEMENTED_ZERO_SCIENCE_QA_PENDING`

The GitHub-hosted workflow is returned to manual-only because the hosted runner has now failed to start without executing any step.

The canonical qualification path is the existing Windows launcher:

`ops/windows/r2_10_d3_a3/d3_b2_implementation_qa.ps1`

It must run against the exact current tree. Only its exact-runtime report, or an equivalent future runner that actually executes the committed QA package, can close `R2.10-D3-B2-IMPLEMENTATION-QA`.

No scientific execution is authorized by this incident record.
