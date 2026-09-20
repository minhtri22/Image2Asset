# R2.9-B — Operating-Point Failure Decomposition

Status: **PREREGISTERED / DIAGNOSTIC ONLY**

Date frozen: 2026-09-20

## Trigger

R2.9-A:

```text
PO-XFEAT-MVC-v1
group discrimination = PASS
operating point       = NOT QUALIFIED
fresh confirmation    = BLOCKED
```

under:

```text
PRODUCT-RISK-BUDGET-v1.0
publish error <= 0.05
reject error  <= 0.10
coverage      >= 0.50
```

## Question

Which constraint blocks deployment: publish-side tail purity, reject-side tail purity, their joint interaction, or coverage?

This stage is descriptive diagnostic only.

## Frozen analysis

Enumerate **all** valid ordered threshold pairs from the 120 unique development OOF score support using the unchanged evaluator definitions.

For every pair compute:

- publish count/error;
- reject count/error;
- abstain count;
- coverage;
- borderline abstain rate.

Also compute publish-tail composition for every top-k, k=1..120.

## Frozen blocker classification

Apply in this order:

1. no threshold pair has publish error <= 0.05 → `PUBLISH_SIDE_STRUCTURAL_BLOCKER`;
2. else no threshold pair has reject error <= 0.10 → `REJECT_SIDE_STRUCTURAL_BLOCKER`;
3. else no threshold pair satisfies both side risks → `JOINT_SIDE_RISK_BLOCKER`;
4. else no pair satisfies both side risks with coverage >=0.50 → `COVERAGE_BLOCKER`;
5. otherwise → `UNEXPECTED_FEASIBLE_POINT`.

## Boundary

No threshold from this study may be selected for production.

No risk-budget change is allowed.

No XFeat score modification, DINO fusion, or new gating rule may be tested on the current 120 labels.

Fresh confirmation remains blocked regardless of this diagnostic result.
