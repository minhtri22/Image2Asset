# R2.10 D3-B2 Performance v1 — Post-Extraction Training Backend

**Date:** 2026-09-23  
**Branch:** `research/d3-b2-performance-v1`  
**Status:** `IMPLEMENTED / ZERO-SCIENCE-QA-PENDING / NOT SCIENCE-AUTHORIZED`

## Problem

The frozen Phase-S v1 executor performs, for every one of 20 LOOCV folds:

1. reload 19 clusters of cached raw representations;
2. concatenate all foreground DINO tokens into a tall `N x 768` float64 matrix;
3. run full `np.linalg.svd(..., full_matrices=False)`;
4. canonicalize the same 19-cluster training plane again to fit Arm-C ridge.

At the frozen 200-case / 26-render scale, one fold can approach roughly one million foreground patch rows. The implementation therefore repeats a tall-matrix decomposition and high-volume cache reads 20 times.

This is an implementation-performance pathology, not a scientific failure.

## Frozen science that must not change

Performance v1 does **not** change:

- CSP-14;
- DINO/XFeat pre-scalar representations;
- PCA dimension 64;
- leave-one-object-cluster-out folds;
- Arm-C ridge lambda `1e-3`;
- A/B/C definitions;
- symmetric nearest-neighbor scoring;
- max-over-26 view aggregation;
- orientation;
- historical CONTROL;
- score-freeze-before-label boundary.

The current active Phase-S executor on `main` is untouched.

## New backend

`d3_b2_fast_train.py` adds per-cluster training sufficient statistics.

For PCA, each cluster is summarized once by:

- foreground-token count `N_c`;
- token sum `s_c = sum x`;
- uncentered Gram `G_c = sum x^T x`.

For a held-out fold:

`N = sum N_c`

`s = sum s_c`

`G = sum G_c`

`mean = s/N`

`C = G - N * mean^T mean`

The PCA right-singular subspace is then obtained from the symmetric eigendecomposition of the fixed `768 x 768` matrix `C`, rather than materializing and decomposing the tall training matrix.

The existing deterministic component-sign convention is retained.

## Arm-C ridge optimization

XFeat CSP-14 aggregation is independent of fold PCA.

During the one-time cluster pass, the backend therefore stores only co-active:

- raw DINO 768-D rows;
- canonical XFeat 64-D rows.

For each fold, those rows are projected through that fold's PCA and the ridge normal equations are accumulated cluster-by-cluster:

`D^T D` and `D^T X`.

The concatenated all-training-cluster ridge matrix is never required.

Held-out scoring remains in the existing frozen `d3_b2_core.py`.

## Expected complexity change

Old PCA path:

- tall SVD repeated for every fold;
- repeated high-volume training-cache materialization;
- peak memory proportional to `N x 768`.

Performance-v1 PCA path:

- one cluster-statistics pass;
- per-fold aggregation of 19 small statistics records;
- per-fold eigendecomposition of `768 x 768`;
- peak PCA-training memory independent of tall-row count after statistics are built.

This is intended to remove the multi-GB tall-SVD bottleneck observed during the current Phase-S run.

## Scientific promotion rule

The backend is **not** science-authorized merely because synthetic QA passes.

After the currently frozen Phase-S v1 run reaches score-freeze, Performance v1 must be run against the exact same 5,400 cached representations with:

- no label access;
- no private mapping;
- no threshold/product-risk evaluation;
- holdout100 SEALED.

Required reference-equivalence checks:

1. identical 200-case order for A/B/C;
2. identical 20 held-out cluster identities;
3. identical CONTROL plane;
4. all A/B/C scores finite;
5. per-arm score differences versus frozen v1 reported at max/mean/quantiles;
6. best-view mismatch count reported per arm;
7. fold PCA retained-subspace distance reported;
8. no outcome-based tolerance tuning.

Promotion to a future scientific executor requires a separately frozen equivalence criterion **before** reading these comparison outcomes.

Until that gate is preregistered and passed:

`SCIENTIFIC_EXECUTION_AUTHORIZED = false`.

## Current-run boundary

Do not stop, alter, replace, or reinterpret the Phase-S v1 run currently executing from `main` because of this branch.

This branch exists only to fix performance for later executions.
