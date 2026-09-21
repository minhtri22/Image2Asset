# R2.4-A — PO-META-v0

## Hypothesis

Before introducing a new vision model, test whether already-available production-time metadata and observable diagnostics contain enough object-generalizable utility signal.

Fixed feature set, preregistered as one candidate family:

- observable_fidelity
- silhouette_iou
- color_consistency
- edge_consistency
- log(model_elapsed_ms)
- log(total_elapsed_ms)
- log(final triangle count)
- log(final GLB bytes)

No GT mesh metric and no object identity is used as an input.

Model:

```text
fixed ridge ordinal regression
L2 = 1.0
target rank: REJECT=0, BORDERLINE=1, ACCEPT=2
outer evaluation: leave-one-object-out over 20 development identities
no hyperparameter search
```

## Result

```text
accept-vs-nonaccept object-balanced AUC   0.6614
95% CI                                   [0.5134, 0.7989]

reject-vs-nonreject object-balanced AUC   0.6032
95% CI                                   [0.4926, 0.7014]

ordinal concordance                       0.6141
95% CI                                   [0.5076, 0.7089]
```

R2.2 eligibility requires **all three lower bounds > 0.5**.

Reject-boundary lower CI = 0.4926.

Verdict:

```text
PO-META-v0 = FAIL_GROUP_DISCRIMINATION_GATE
DO NOT PROMOTE
DO NOT TUNE THIS CANDIDATE POST-HOC
```

The candidate is a near-miss on the reject boundary, but changing features or regularization after seeing this result would create a new candidate and must be preregistered separately.

holdout100 was not accessed.

## Scientific consequence

Cheap existing runtime/mesh-size/legacy-observable metadata is not enough.

The next candidate, if pursued, must add genuinely new production-observable information rather than tuning PO-META-v0 against the same 120 labels.
