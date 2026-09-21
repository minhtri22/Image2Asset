# R2.3 — Evaluation Qualification

## Scope

R2.3 does **not** add a new GT-dependent production feature and does not open holdout100.

It answers two questions:

1. Does the redesigned R2.2 object-group evaluator detect meaningful signal when given a known offline oracle?
2. Do the already-existing production-observable diagnostics from R1/R2 qualify under the redesigned gate?

## A. M0 oracle qualification

M0 was regenerated as leave-one-object-out OOF scores across all 20 development-visible object identities.

Training used only ACCEPT/REJECT rows from the 19 non-held-out objects. The held-out object's ACCEPT/BORDERLINE/REJECT rows were all scored.

Result:

```text
accept-vs-nonaccept object-balanced AUC    0.6898
95% object-bootstrap CI                   [0.5279, 0.8284]

reject-vs-nonreject object-balanced AUC    0.6665
95% object-bootstrap CI                   [0.5222, 0.7895]

ordinal concordance                        0.6552
95% object-bootstrap CI                   [0.5205, 0.7624]
```

All three lower bounds exceed 0.5.

Verdict:

```text
R2.2 EVALUATOR QUALIFIED BY ORACLE REFERENCE
M0 ROLE UNCHANGED = OFFLINE ORACLE ONLY
```

This is important: the redesigned evaluator is not so strict that it mechanically rejects every signal. It detects known utility-related signal while still respecting object-group generalization.

## B. Legacy production-observable diagnostics

The original diagnostic-only signals already present in R2 evidence were tested in their intended higher-is-better direction:

- observable_fidelity
- silhouette_iou
- color_consistency
- edge_consistency

Results:

| score | accept OB-AUC | reject OB-AUC | ordinal | eligible |
|---|---:|---:|---:|---|
| observable_fidelity | 0.3108 | 0.3781 | 0.3752 | NO |
| silhouette_iou | 0.3120 | 0.3654 | 0.3696 | NO |
| color_consistency | 0.3756 | 0.4881 | 0.4704 | NO |
| edge_consistency | 0.5116 | 0.5447 | 0.5495 | NO |

Every intended-orientation legacy observable fails because at least one object-cluster-bootstrap lower bound does not exceed chance.

Verdict:

```text
LEGACY OBSERVABLE v1 = FAIL UNDER R2.2
DO NOT PROMOTE
```

### Post-hoc inversion diagnostic

After observing the failure, score inversion was inspected only as a diagnostic.

The inverted legacy silhouette score would satisfy the numerical R2.2 discrimination gate on current development-visible data:

```text
accept OB-AUC  0.6880   lower CI 0.5641
reject OB-AUC  0.6346   lower CI 0.5058
ordinal        0.6304   lower CI 0.5102
```

This is **not candidate evidence** because:

- orientation was chosen after looking at results;
- it contradicts the metric's original semantic contract;
- global silhouette was already closed in R2.1-A after preregistered testing.

Interpretation: the inverse behavior is further evidence that the old observable signal contains object/framing/morphology nuisance rather than a trustworthy universal quality ordering.

## Decision

```text
R2.2 evaluator             QUALIFIED
M0                         OFFLINE ORACLE ONLY
legacy observable v1       FAIL / DO NOT PROMOTE
post-hoc inverted score    DIAGNOSTIC ONLY
holdout100                 SEALED
```

Next: power-qualify the product risk budget, then test one preregistered production-observable candidate.
