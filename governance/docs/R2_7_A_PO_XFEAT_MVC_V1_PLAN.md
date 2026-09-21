# R2.7-A — PO-XFEAT-MVC-v1

Status: **PREREGISTERED / IMPLEMENTED / NOT RUN**

Date frozen: 2026-09-20

## Question

Can a single, prospectively frozen XFeat-only production-observable score discriminate ACCEPT, REJECT, and ordinal utility under the already-qualified object-balanced evaluator?

## Parent evidence

R2.6-XF0 reported:

```text
FEASIBLE_FOR_CANDIDATE_DESIGN
120 / 120 mechanically matchable cases
3120 source/render pairs
review labels accessed = false
GT mesh metrics accessed = false
holdout accessed = false
```

R2.7-A does not rerun XFeat. It consumes the exact label-free XF0 pair artifact and adds one changed variable only: the frozen candidate score function.

## Frozen candidate

```text
PO-XFEAT-MVC-v1
```

Representation identity remains the XF0 identity:

```text
repo       verlab/accelerated_features
commit     e92685f57f8318b18725c5c8c0bd28c7fe188d9a
weights    weights/xfeat.pt
blob       9da942e9c7406b8add3746bf98d4b1840233cd92
top_k      1024
threshold  0.05
matcher    mutual NN, no cosine cutoff
```

## Frozen score

For each source/render pair:

```text
coverage_sym = mutual_matches / sqrt(source_keypoints * render_keypoints)
view_score   = coverage_sym * median_match_cosine
```

If either keypoint count or mutual_matches is zero, both coverage and view score are zero.

For each case:

```text
case_score = max(view_score over exactly 26 frozen views)
```

Tie-break order:

1. higher mutual-match count;
2. higher median match cosine;
3. lexicographically smaller view_id.

The formula is frozen before utility-label attachment. No weights, threshold, feature selection, or alternate aggregators are compared on the current 120 labels.

## Input integrity

The scorer fails closed unless XF0 reports COMPLETE / FEASIBLE_FOR_CANDIDATE_DESIGN, 120 cases, 3120 pairs, 120 mechanically matchable cases, no label/GT/holdout access, and no candidate promotion.

XF0 provenance must reproduce the pinned XFeat identity and extraction settings.

The pair CSV must contain exactly 3120 unique (review_id, view_id) rows, 120 review IDs, exactly 26 views per review ID, and valid match counts.

## Evaluation

Only after the 120 candidate scores and their provenance are written may review labels be attached.

Evaluation reuses unchanged QG-TARGET-EVAL-v1.0. PASS iff the lower 95% object-cluster-bootstrap CI is > 0.5 for all three: ACCEPT boundary, REJECT boundary, and ordinal concordance.

## Governance

- XFeat only; no DINO input or fusion.
- no GT mesh metrics in score generation;
- no human labels before score artifact freeze;
- no score tuning after result;
- holdout100 remains SEALED;
- risk budget remains provisional and is not required for this discrimination gate.

After adjudication, DINO–XFeat complementarity may be studied diagnostically. Fusion/gating remains forbidden until complementarity evidence exists.
