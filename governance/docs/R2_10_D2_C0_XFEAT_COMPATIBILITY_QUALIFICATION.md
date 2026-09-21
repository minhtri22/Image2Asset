# R2.10-D2-C0 — XFeat Fresh100 Compatibility Qualification

Status: **FROZEN / ZERO-FRESH / ZERO-MODEL / REQUIRED BEFORE D2-C**

## Purpose

Qualify a thin fresh100 compatibility adapter that preserves the already-frozen XFeat representation and score semantics while removing historical-study-only cardinality/adjudication assumptions.

This is not a new XFeat candidate and does not touch fresh100.

## Why direct historical-script execution is invalid

Historical `r2_6_xf0/run_xf0.py` hard-codes:

- 120 cases;
- 3,120 pairs;
- a mechanical-feasibility verdict requiring every historical case to have a view with >=8 mutual matches.

Historical `r2_7_a/score_from_xf0.py` also validates exactly 120 / 3,120 and requires historical XF0 `FEASIBLE_FOR_CANDIDATE_DESIGN`.

Fresh R2.10 has 100 cases / 2,600 pairs. More importantly, a low-match fresh case must remain in the cohort and receive its frozen XFeat score; using the historical feasibility gate would create outcome-dependent censoring.

## Frozen semantics that may not change

Representation/extraction:

- repository `verlab/accelerated_features`;
- commit `e92685f57f8318b18725c5c8c0bd28c7fe188d9a`;
- weights `weights/xfeat.pt`, Git blob `9da942e9c7406b8add3746bf98d4b1840233cd92`;
- RGB alpha-crop contract via historical `crop_square_rgba(..., out_size=256, grayscale=False)`;
- `top_k=1024`;
- `detection_threshold=0.05`;
- mutual NN descriptor matching with no cosine cutoff;
- no RANSAC;
- exact 26 frozen directions.

Score:

`coverage_sym = mutual_matches / sqrt(source_keypoints * render_keypoints)`

`view_score = coverage_sym * median_match_cosine`

`case_score = max(view_score over exact 26 views)`

with historical tie-break:

1. higher view_score;
2. higher mutual matches;
3. higher median match cosine;
4. lexicographically smaller view_id.

Zero matches produce score 0.

## Adapter rule

The adapter must import/reuse historical primitives rather than reimplement them:

- XFeat repo verification and tensor conversion from `r2_6_xf0/run_xf0.py`;
- `crop_square_rgba` and `DIRECTIONS` through that historical module;
- `mutual_nn_no_cutoff` and `safe_stats` through that historical module;
- `coverage_sym`, `candidate_view_score`, and expected 26-view set from `r2_7_a/score_from_xf0.py`.

The adapter may parameterize only cohort cardinality and output metadata/order.

The historical >=8-match feasibility rule is **diagnostic only** in fresh D2-C and may not drop, replace or fail a fresh case.

## C0 qualification evidence

C0 uses only archived R2.7-A unlabeled evidence:

- `evidence/r2_7_a/po_xfeat_pair_scores_unlabeled.csv`
- `evidence/r2_7_a/po_xfeat_scores_unlabeled.csv`

It must:

1. verify exact historical source blobs;
2. verify archived 3,120 pair rows / 120 cases / 26 views;
3. recompute archived `coverage_sym` and `view_score` using the adapter's imported historical primitives;
4. reproduce all 120 archived case scores and best views;
5. show zero case-score mismatch and zero best-view mismatch;
6. prove adapter source contains no label/GT/holdout/ECDF/joint-score path and no fresh100 access;
7. load no XFeat/Torch model.

## PASS gate

`D2_C0_XFEAT_COMPATIBILITY_QUALIFICATION_PASS` iff:

- historical source identities match;
- pair/cardinality/view integrity PASS;
- max absolute coverage difference <= 2e-15;
- max absolute view-score difference <= 2e-15;
- case-score mismatches = 0;
- best-view mismatches = 0;
- zero-model / zero-fresh governance PASS.

C0 PASS does not self-authorize D2-C fresh execution.
