# R2.8-B — Standardized-Margin Gating Observability Qualification

Status: **PREREGISTERED / NOT RUN**

Date frozen: 2026-09-20

## Why this step exists

R2.8-A established robust DINO–XFeat error complementarity on all three utility targets. That result is an oracle upper bound: it proves that non-overlapping useful information exists, but it does not provide an observable rule for choosing which specialist to trust.

R2.8-B tests one simple, explainable, label-free confidence rule. It does **not** create a production fusion candidate.

## Frozen rule before labels

Use the 120-row unlabeled DINO/XFeat matrix from R2.8-A.

For each family, compute its score IQR using linear percentile interpolation:

```text
scale_D = Q75(DINO scores) - Q25(DINO scores)
scale_X = Q75(XFeat scores) - Q25(XFeat scores)
```

For any pair of cases `a,b`:

```text
confidence_D = |DINO(a)-DINO(b)| / scale_D
confidence_X = |XFeat(a)-XFeat(b)| / scale_X
```

The pairwise gate selects the ordering of the family with larger standardized margin.

If standardized margins are exactly tied and the two families disagree, the gate emits a tie. If both families already agree on ordering, the common ordering is preserved.

No label, GT metric, risk threshold, or holdout information is used to freeze the gate.

## Evaluation

Only after `MARGIN_GATE_UNLABELED.json` has been written may labels be attached.

Evaluate exactly the same three target pair sets as R2.8-A:

- ACCEPT vs non-ACCEPT;
- REJECT vs non-REJECT;
- ordinal utility.

Object-pair cells receive equal weight.

Report:

```text
DINO
XFeat
margin-gated selector
R2.8-A oracle upper bound
gated_gain = gate - better_single
oracle_gap_remaining = oracle - gate
oracle_gain_capture_fraction = gated_gain / (oracle - better_single)
```

Object-cluster bootstrap:

```text
resamples = 2000
seed      = 20260923
unit      = object identity
IQR scales remain frozen from the original label-free matrix
```

A target supports gating observability iff:

```text
lower 95% CI(gated_gain) > 0
```

Overall:

```text
0 targets → MARGIN_GATE_NOT_QUALIFIED
1 target  → TARGET_SPECIFIC_MARGIN_GATE_SIGNAL
2–3       → MULTI_TARGET_MARGIN_GATE_SIGNAL
```

## Scientific boundary

This pairwise selector can be non-transitive and therefore is **not a production score**.

A positive result only permits the next step: design a transitive, per-case explainable gating candidate prospectively and test it on fresh object identities.

A negative result closes this specific standardized-margin gating hypothesis. Do not search alternative gate formulas on the same 120 labels.
