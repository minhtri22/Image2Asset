# R2.9-A — Development Operating-Point Qualification

Status: **PREREGISTERED / NOT RUN**

Date frozen: 2026-09-20

## Trigger

The project owner explicitly approved the R2.3 prospective product-risk policy:

```text
max publish error = 0.05
max reject error  = 0.10
min coverage      = 0.50
```

The policy is now frozen as `PRODUCT-RISK-BUDGET-v1.0`.

## Scientific question

Does the already-frozen standalone candidate `PO-XFEAT-MVC-v1` have a development-OOF operating point satisfying the approved selective-risk policy?

No candidate score, model parameter, feature, or label changes are allowed.

## Frozen inputs

```text
candidate = PO-XFEAT-MVC-v1
development OOF = evidence/r2_7_a/po_xfeat_oof.csv
evaluator = analysis/quality_gate_eval/evaluate_selective_gate.py
contract = QG-TARGET-EVAL-v1.1
risk budget = PRODUCT-RISK-BUDGET-v1.0
```

## Threshold-selection rule

Reuse the existing evaluator without modification.

Enumerate the deterministic risk/coverage frontier over unique development OOF scores.

A feasible point must satisfy simultaneously:

```text
publish_error <= 0.05
reject_error  <= 0.10
coverage      >= 0.50
```

Among feasible points:

1. maximize coverage;
2. tie-break by lower maximum side-risk;
3. then lower total side-risk;
4. then smaller abstention gap.

This rule was frozen before this run.

## PASS

```text
group_discrimination_eligible == true
AND
selected_operating_point != null
```

PASS authorizes threshold freeze and prospective fresh-confirmation cohort freeze.

## FAIL

If no operating point satisfies the approved policy:

```text
OPERATING_POINT_NOT_QUALIFIED
```

Then `PO-XFEAT-MVC-v1` is not eligible for fresh confirmation under Product Risk Budget v1.0.

Do not relax the budget or retune the candidate using the same development labels.

## Governance

- holdout100 remains SEALED;
- no fresh cases generated yet;
- no DINO/XFeat fusion or gate;
- no score reorientation;
- no threshold hand-selection;
- no budget revision after seeing this result.
