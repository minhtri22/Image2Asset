# R2.8-A — DINO–XFeat Complementarity Matrix Diagnostic

Status: **PREREGISTERED / NOT RUN**

Date frozen: 2026-09-20

## Scientific question

After independent study of DINO and XFeat, do their pairwise utility-ordering errors overlap completely, or does one family robustly correct cases where the other is wrong?

This stage is diagnostic only. It does not create, fit, or evaluate a fusion candidate.

## Frozen evidence families

DINO uses the closed parent `PO-DINO-MVC-v1` max-view score reproduced exactly by R2.4-B-FMD.

XFeat uses the passed `PO-XFEAT-MVC-v1` score from R2.7-A.

Both score families are already frozen. No score formula changes are allowed.

## Phase 1 — label-free alignment

Build one 120-row matrix:

```text
review_id
case_id
object_id
dino_score
dino_best_view
xfeat_score
xfeat_best_view
```

Before labels are attached report only:

- global Pearson score correlation;
- global Spearman score correlation;
- mean and median within-object Spearman;
- exact DINO/XFeat best-view agreement.

These describe representation redundancy only.

## Phase 2 — frozen labeled complementarity

Use the existing development-visible labels only after the unlabeled matrix has been written.

For each target:

1. ACCEPT vs non-ACCEPT;
2. REJECT vs non-REJECT;
3. ordinal REJECT < BORDERLINE < ACCEPT;

evaluate pairwise ordering exactly on equal-weight object-pair cells.

For every valid labeled pair each model receives:

```text
1.0 = correct ordering
0.5 = tied score
0.0 = wrong ordering
```

Define a diagnostic oracle upper bound:

```text
oracle_pair = max(DINO_pair_correctness, XFeat_pair_correctness)
```

Then:

```text
oracle_gain =
object_balanced_oracle
-
max(object_balanced_DINO, object_balanced_XFeat)
```

The oracle is not deployable and must never be described as a production score. It only measures whether non-overlapping ordering information exists.

## Error matrix

For each target report object-balanced mass of:

- DINO better than XFeat;
- XFeat better than DINO;
- equal correctness;
- DINO strict-correct while XFeat is not strict-correct;
- XFeat strict-correct while DINO is not strict-correct;
- both strict-correct;
- neither strict-correct.

No thresholds are fitted.

## Uncertainty

Object-cluster bootstrap:

```text
resamples = 2000
seed      = 20260922
unit      = object identity
```

Target complementarity is **SUPPORTED** iff:

```text
lower 95% CI of oracle_gain > 0
```

Overall classification:

```text
0 supported targets  → NO_ROBUST_COMPLEMENTARITY
1 supported target   → TARGET_SPECIFIC_COMPLEMENTARITY
2–3 supported targets → MULTI_TARGET_COMPLEMENTARITY
```

## Governance

- no DINO/XFeat weighted sum;
- no learned fusion;
- no thresholds;
- no candidate promotion;
- no holdout access;
- no use of current 120 labels to tune a future gating rule.

If complementarity is supported, only the **design** of an explainable gating hypothesis becomes eligible. Any future gating candidate must be frozen prospectively and confirmed on fresh object identities.
