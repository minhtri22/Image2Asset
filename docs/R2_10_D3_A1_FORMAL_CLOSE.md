# R2.10-D3-A1 — Formal Close

Status: **FORMALLY CLOSED / OPERATIONAL REVIEWER RUBRIC LOCK PASS**

Date: 2026-09-21

## North-Star alignment

D3-A1 exists only to operationalize the already-frozen R2.2 product utility target so Image2Asset can eventually decide:

`2D image → generated 3D asset → publish / abstain / reject`

without redefining the target around the current candidate.

## Governing target

`QG-TARGET-EVAL-v1.0`

Git blob:

`effe59ec3caba763b826503d70b4a38d20607ccd`

Semantics remain unchanged:

- accept = safe for automatic publish as preview/generative 3D without major geometry repair;
- borderline = abstain; manual review, retry, or fallback is required;
- reject = must not publish automatically.

## Frozen reviewer rubric

Reviewer-facing rubric:

`docs/R2_10_D3_A1_OPERATIONAL_REVIEWER_RUBRIC.md`

Git blob:

`7fcf162f106542777aeb7b6f89411223c26e1f13`

Composite lock:

`contracts/r2_10_d3_a1_operational_reviewer_rubric_lock.json`

The lock binds exact A1.1–A1.6 component blobs.

## Historical recovery result

`RECOVERY_PARTIAL_SCHEMA_ONLY`

The historical three-state schema and evaluator semantics were recovered, but no pre-R2.10 operational review rubric was found. Missing operational details were filled prospectively under the unchanged R2.2 utility contract.

## Frozen review design

Primary reviewer evidence:

- exact source RGBA;
- exact canonical 26 neutral views from renderer blob
  `0fb056cd1982769720e7a8f085e19f424858d2f5`.

Primary review:

- one blinded human reviewer;
- one primary pass;
- deterministic score-independent presentation order;
- opaque IDs H001..H100;
- no interactive GLB search;
- unresolved utility uncertainty → borderline.

Reviewer cannot see candidate scores/ranks, bottleneck, thresholds/risk, historical labels, object/case identity, GT mesh or GT-derived metrics.

## Independent zero-fresh QA

Evidence:

`evidence/r2_10_d3_a1_zero_fresh_qa.json`

Git blob:

`b5f511bd5e8cfceeecdbd2ae3b291a0eddcd979f`

Verdict:

`D3_A1_OPERATIONAL_REVIEWER_RUBRIC_LOCK_PASS`

Checks:

- 10 PASS
- 0 FAIL

The QA independently re-read exact Git blobs and recomputed semantic/anti-drift invariants without fresh100 case inspection, fresh labels, candidate score-file reads, GT metric reads or holdout access.

## GitHub Actions infrastructure note

The dedicated workflow was created, but the exact run received no GitHub-hosted runner:

- run: `35584405923`
- attempts: 2
- runner_id: 0
- steps: []

Classification:

`INFRASTRUCTURE_FAILURE_NO_QA_VERDICT`

This did not alter the rubric/scientific contract and is not treated as a scientific QA failure.

## Governance close

D3-A1 is formally closed.

Eligible next activity:

`R2.10-D3-A2 specification / blinded-review materialization protocol design`

Still unauthorized:

- fresh100 evidence materialization for reviewer use;
- fresh100 human review;
- label materialization;
- label attachment;
- discrimination evaluation;
- threshold selection;
- product-risk evaluation;
- holdout100 access.

A separate D3-A2 authorization gate is required before any fresh case is exposed to the reviewer.
