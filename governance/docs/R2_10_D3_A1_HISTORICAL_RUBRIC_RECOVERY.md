# R2.10-D3-A1.2 — Bounded Historical Rubric Recovery

Date: 2026-09-21

Status: **RECOVERY_PARTIAL_SCHEMA_ONLY**

## Objective

Recover any operational review rubric that predates R2.10 and explains how a reviewer should assign:

- accept
- borderline
- reject

without redefining the frozen R2.2 utility target.

## Bounded search scope

The recovery search was deliberately bounded to:

1. current repository tree;
2. Git commit history;
3. the historical 120-label freeze commit;
4. the canonical historical label table;
5. the label-attachment code;
6. the selective-gate evaluator;
7. the frozen R2.2 target contract.

Search terms included:

- `accept borderline reject`
- `review rubric`
- `human utility review`
- `major geometry repair`
- `safe for automatic publish`
- `manual review retry fallback`
- `review_label`
- `rubric`
- `review label`
- `120 reviewed`

No fresh100 case image/render/GLB was opened. No fresh review label was created or attached.

## Recovered artifacts

### Frozen target semantics

`contracts/quality_gate_target_evaluation_v1.json`

Git blob:

`effe59ec3caba763b826503d70b4a38d20607ccd`

Recovered semantics:

- accept = safe for automatic publish as preview/generative 3D without major geometry repair;
- borderline = abstain; manual review, retry, or fallback is required;
- reject = must not publish automatically.

### Historical reviewed table

`inputs/FROZEN_REVIEW_LABELS_METRICS.csv`

Git blob:

`d3d8ef96fdf1e71b954f241062f17d4c436c582e`

The artifact establishes:

- exact label column: `review_label`;
- allowed historical values: `accept / borderline / reject`;
- 120 historical reviewed rows.

It does not contain an operational rubric.

### Original label-freeze commit

`f747041856141ab476cedb214dc8fd33e4bf8a33`

Commit title:

`data: freeze reviewed labels and baseline metrics for R2.1-B`

The commit adds the 120-row CSV but does not add a review guide, rubric, reviewer instructions, defect taxonomy, or uncertainty policy.

### Label attachment code

`r2_4_b/scripts/attach_labels.py`

Git blob:

`70ad67f41e603dc71285dd7c91e63c840d778eb2`

This code establishes label attachment mechanics only. It does not define how a human decides the label.

### Historical evaluator

`analysis/quality_gate_eval/evaluate_selective_gate.py`

Git blob:

`9226dc3f6a5291a02f262d6e87bc77147c662831`

This code establishes downstream evaluator semantics for the three labels and operating-point analysis. It does not define the human visual/utility labeling procedure.

## Git-history search result

Commit-history search for `rubric` finds only the newly introduced D3-A rubric-recovery governance commits, not a pre-R2.10 operational rubric.

Searches for:

- `accept borderline reject`;
- `major geometry repair`;
- `human utility review`;

did not recover a historical operational-review artifact.

Search for `review label` identifies:

- the historical label-freeze commit; and
- later representation-family work;

but no reviewer instruction/rubric file.

## Recovered knowledge

The bounded recovery supports the following facts:

1. the three-state target existed before R2.10;
2. the target semantics are frozen in R2.2;
3. `borderline` is the abstention/intermediate state;
4. historical labels existed and were used by downstream evaluators;
5. the repository does not preserve a sufficiently explicit operational procedure for assigning those labels.

## What was NOT recovered

No pre-R2.10 artifact was found that defines:

- the exact evidence shown to the reviewer;
- what constitutes “major geometry repair”;
- treatment of missing major parts;
- treatment of local collapse/deformation;
- treatment of hidden-surface uncertainty;
- treatment of appearance versus geometry;
- uncertainty/default-to-abstain rule;
- reviewer disagreement/adjudication policy.

## Adjudication

`RECOVERY_PARTIAL_SCHEMA_ONLY`

This is not a failure of the R2.2 target. It is a documentation/procedure gap.

The scientifically valid next step is to prospectively fill only these missing operational definitions while preserving the exact R2.2 target semantics.

## Governance

Still forbidden:

- fresh100 case inspection;
- fresh label materialization;
- label attachment;
- discrimination evaluation;
- threshold selection;
- risk-budget evaluation;
- holdout access.
