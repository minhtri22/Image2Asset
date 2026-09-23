# R2.10 D3-B2 — Representation-Level Complementary Fusion — SPECIFICATION

**Date:** 2026-09-23  
**Status:** `SPECIFICATION_LOCKED / SPEC_QA_NEXT / IMPLEMENTATION_CLOSED / SCIENTIFIC_EXECUTION_CLOSED`

## 1. Origin and lineage

D3-B2 is anchored to the originating D3-B question:

> Can frozen DINO and XFeat evidence discriminate reconstruction utility well enough to support later product-risk work?

D3-B2 is **not** a rescue, reopening, modification, reinterpretation, or continuation of the failed D3-B candidate.

Frozen D3-B remains:

- status: `FORMALLY_CLOSED_DISCRIMINATION_NOT_SUPPORTED`
- candidate: `PO-DINO-XFEAT-CONJ-v1`
- candidate status: `CLOSED_NO_SAME_COHORT_RESCUE`
- primary concordance on D3-A3: `0.36749399519615694`
- same-object joint concordance: `0.7441860465116279`
- cross-object joint concordance: `0.33963886500429924`

The explanatory decomposition showed that useful within-object ordering survives while cross-object calibration dominates the global failure. D3-B2 therefore asks a new mechanism question:

> Did D3-B collapse DINO and XFeat to scalar scores too early, discarding complementary representation-level information needed for object-transportable discrimination?

The answer is not assumed.

## 2. Frozen lineage bindings

This specification is bound to:

- D3-B formal adjudication blob: `bf46726cff818e3d6a4006259d54bb047e4b2126`
- D3-B failure-decomposition formal-close blob: `6ae8c1c6a34c4ee8e5542b1a77658b351508d4a5`
- D3-B failure-decomposition evidence blob: `750ccb785dd8718eb626f4bfd74d84c506fdc1b5`
- D3-B consumed contract blob: `4a5b353325971445eb33b3ce5ab0de149e4788f1`
- D3-N2-P1 implementation-QA formal-close blob: `80dd15555d66e148e925fbe7bc744e9b43efd359`

D3-N2/MSP is a separate mechanism track and is neither parent nor gate for D3-B2 scientific outcome.

## 3. Scientific hypotheses

### H0

Preserving DINO/XFeat pre-scalar representations and fusing them through a fixed canonical bridge does **not** produce object-transportable discrimination materially better than the frozen D3-B scalar-conjunction control.

### H-A — Shared-block representation fusion

A common spatial bridge plus equal block fusion is sufficient to recover complementary information lost by scalarization.

### H-B — Reliability-gated complement

XFeat local evidence is conditionally useful; scaling its block by frozen XFeat reliability improves transportability while retaining DINO as the semantic/context anchor.

### H-C — Residual complementary information

The useful XFeat signal is the component not linearly predictable from DINO in the canonical representation. Removing the DINO-predictable component exposes complementary local evidence.

A/B/C are competing mechanism hypotheses, not tuning stages.

## 4. Frozen experts and input semantics

The expert models remain exactly the D3-B experts.

### 4.1 DINO

- model: `facebook/dino-vitb16`
- revision: `f010b0593df30cda23c40c5fb62811f21e53f5ec`
- weight SHA-256: `a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e`
- source validator blob: `81dcaeb26e00168ee4b8eb483672b81b221fdb95`
- historical scorer blob: `dbb7a656a114b9a168320a1d2f8ef23dbbfb6c9f`
- scoring-library blob: `f33e781faae20c51a1735ae1d7a116caac626b5c`
- input crop: historical D3-B `crop_square_rgba(... out_size=224, grayscale=True)`
- representation tapped **before scalar scoring**:
  `last_hidden_state[0,1:]`
- expected tensor: `196 x 768`
- spatial grid: `14 x 14`
- foreground selection semantics: historical alpha-derived patch occupancy threshold `>= 0.25`

No DINO weight update or fine-tuning is allowed.

### 4.2 XFeat

- source repository: `verlab/accelerated_features`
- pinned commit: `e92685f57f8318b18725c5c8c0bd28c7fe188d9a`
- weight git blob SHA-1: `9da942e9c7406b8add3746bf98d4b1840233cd92`
- historical adapter blob: `7b7468f2ca03aa1cd333907d73887c76533cfc5e`
- historical matching library blob: `ac3ad368957b028e2a70e62ac2b34a840270f368`
- `top_k = 1024`
- `detection_threshold = 0.05`
- input crop: historical D3-B XFeat square crop, `256 x 256`, RGB
- representation tapped **before pair-row scalar aggregation**:
  - `keypoints: N x 2`
  - `scores: N`
  - `descriptors: N x 64`
  - `0 <= N <= 1024`
- descriptors are the model-returned L2-normalized 64-D sparse descriptors.

No XFeat weight update or fine-tuning is allowed.

## 5. Canonical Spatial Bridge — CSP-14-v0

All three arms use one shared canonical bridge.

### 5.1 Coordinate system

Each independently cropped square image is represented in normalized square coordinates and mapped to a fixed `14 x 14` grid.

DINO patch token `i` maps directly to its native ViT patch cell.

For an XFeat keypoint `(x,y)` from the 256 x 256 crop:

`cx = min(13, floor(14*x/256))`

`cy = min(13, floor(14*y/256))`

`cell = 14*cy + cx`

Out-of-range or non-finite keypoints are an implementation-QA failure, not silently clipped except for the exact upper-edge `min(13,...)` rule above.

### 5.2 DINO branch canonicalization

For each leave-one-object-out fold, fit one label-free PCA map using **training objects only**:

- source and render DINO tokens from the 19 training object clusters;
- foreground DINO cells only;
- center by the training-token mean;
- retain exactly 64 principal components;
- full deterministic SVD;
- component sign rule: for each component, find the lowest-index loading among those with maximal absolute magnitude; make that loading positive.

Transform each 768-D DINO foreground token to 64-D and L2-normalize it.

If PCA rank is <64 or any transformed token is non-finite, the fold is invalid.

For non-foreground DINO cells, the DINO block is the 64-D zero vector.

### 5.3 XFeat branch canonicalization

For each cell, let `J_c` be XFeat keypoints assigned to the cell.

If `J_c` is empty:

- `x_c = 0_64`
- `g_c = 0`

Otherwise, with model-returned reliability score `q_j` and L2-normalized descriptor `z_j`:

`u_c = sum(q_j * z_j) / sum(q_j)`

`x_c = L2Normalize(u_c)`

`g_c = max(q_j)`

All `q_j` must be finite and strictly positive for returned valid keypoints. No extra match threshold, descriptor cutoff, top-k search, score calibration, or reliability remapping is allowed.

### 5.4 Active-cell rule

A canonical cell is active iff:

- the DINO foreground mask is active, **or**
- the XFeat cell contains at least one valid keypoint.

The same rule is used for source and rendered images.

No object/category-specific masking is allowed.

## 6. Frozen A/B/C arms

All arm tokens are L2-normalized after block construction. A zero-norm active token is invalid.

### A — `D3-B2-A-SHARED-BLOCK-v0`

For each active cell:

`f_A = L2Normalize([d_c ; x_c])`

This tests whether representation preservation plus equal block fusion is sufficient.

### B — `D3-B2-B-RELIABILITY-GATED-v0`

For each active cell:

`f_B = L2Normalize([d_c ; g_c * x_c])`

DINO remains un-gated. Only the XFeat complementary block is scaled by its frozen model-returned reliability.

No learned gate is allowed.

### C — `D3-B2-C-RESIDUAL-COMPLEMENT-v0`

Within each leave-one-object-out training fold, use cells where both DINO and XFeat are active to fit a **label-free** ridge map:

`W = argmin_W ||X - D W||_F^2 + lambda ||W||_F^2`

with exact `lambda = 1e-3`, no intercept, and no lambda search.

For a cell with both branches active:

`r_c = x_c - d_c W`

For an XFeat-active / DINO-inactive cell:

`r_c = x_c`

For an XFeat-inactive cell:

`r_c = 0_64`

Non-zero residuals are L2-normalized.

Then:

`f_C = L2Normalize([d_c ; r_c])`

This tests whether the XFeat component not linearly predictable from DINO carries the useful complement.

## 7. Shared view and case scoring

The fusion mechanism is the only intended A/B/C difference.

For each source/render pair, let `S` and `R` be their active fused token sets.

Compute cosine matrix:

`M = S R^T`

because every fused token is L2-normalized.

Per-view similarity:

`view_score = 0.5 * (mean_i max_j M_ij + mean_j max_i M_ij)`

This is the same symmetric-nearest-neighbor geometry used by historical DINO scoring.

Each case has the exact frozen 26 rendered views.

Case score:

`case_score = max(view_score over 26 views)`

Tied best views are resolved only for diagnostics by lexicographically smallest view ID.

Orientation remains:

`higher score = more publishable`

No threshold is selected.

## 8. Frozen D3-B control

Historical control ID:

`D3-B-CTRL = PO-DINO-XFEAT-CONJ-v1`

The control is the exact frozen D3-B procedure:

- frozen DINO raw scalar;
- frozen XFeat raw scalar;
- frozen ECDF references;
- `joint_score = min(dino_rank, xfeat_rank)`.

No ECDF refit, orientation flip, weight change, alternate control fusion, or threshold selection is allowed.

For the 200-case spent-development comparison, the exact control must be materialized/recovered under its frozen semantics for both cohorts before labels are joined.

The historical D3-B result remains closed regardless of D3-B2 outcome.

## 9. Development evidence

D3-B2 development uses only already-spent evidence:

### D3-A2 exact100

Objects:

1. `022_windex_bottle`
2. `030_fork`
3. `031_spoon`
4. `032_knife`
5. `033_spatula`
6. `038_padlock`
7. `040_large_marker`
8. `042_adjustable_wrench`
9. `043_phillips_screwdriver`
10. `044_flat_screwdriver`

Development label-set SHA-256:

`6f1faed4f9381b05b6a320d5b07622f5e779f8d70c4fbfdf9572e806aafdf72d`

Private mapping SHA-256:

`ea85b0c00fc5741bb4d964d48e8f747c9100b5df65141dc214386d65ac49a320`

These labels are historically contaminated/development-only and cannot confirm D3-B2.

### D3-A3 exact100

Objects:

1. `051_large_clamp`
2. `052_extra_large_clamp`
3. `054_softball`
4. `055_baseball`
5. `056_tennis_ball`
6. `057_racquetball`
7. `058_golf_ball`
8. `059_chain`
9. `061_foam_brick`
10. `062_dice`

Canonical label-set SHA-256:

`0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e`

Private mapping SHA-256:

`b30c53d62c721e5bc5a8a657409b427a2341c1e28982bac29efc04dcf8dc9e9a`

D3-A3 is spent and cannot confirm D3-B2.

Total development plane: 20 object clusters, 200 cases.

No fresh evidence and no `holdout100` are opened.

## 10. Object-held-out transport protocol

Cluster identity is:

`<cohort>::<object_id>`

Use exact leave-one-object-out cross-fitting over all 20 clusters.

For fold `k`:

1. hold out exactly one object cluster and its 10 cases;
2. fit DINO PCA-64 using only image features belonging to the other 19 clusters;
3. for Arm C only, fit the ridge map using only the other 19 clusters;
4. score the 10 held-out cases for A/B/C;
5. do not read utility labels or private mappings.

After 20 folds, each of the 200 cases has exactly one out-of-object score per arm.

No case may be scored by an adapter fit on its own object cluster.

## 11. Score-freeze-before-label boundary

Before any D3-A2/D3-A3 utility labels or private mappings are read, freeze and SHA-256 hash:

- `d3_b2_a_oof_scores.csv`
- `d3_b2_b_oof_scores.csv`
- `d3_b2_c_oof_scores.csv`
- `d3_b2_control_scores.csv`
- fold-level PCA identities/digests;
- Arm-C fold-level ridge-map digests;
- canonical source/render/input provenance;
- one aggregate `d3_b2_score_freeze.json`.

Every score row must contain only case/cohort/object/view provenance and label-free score data.

No review label or utility may occur in frozen score artifacts.

## 12. Evaluation plane

Only after score freeze may spent labels/mappings be joined.

Utility encoding remains:

- reject = 0
- borderline = 1
- accept = 2

### Primary metric

`cross_object_ordinal_pairwise_concordance`

Eligible pair:

- different object clusters;
- different utility values.

Score ties contribute 0.5.

This metric is primary because D3-B failure decomposition identified cross-object transport/calibration as the dominant failure.

### Required comparative quantity

For arm `j`:

`Delta_j = C_cross(j) - C_cross(D3-B-CTRL)`

### Uncertainty

Paired object-cluster bootstrap:

- resamples: 10,000
- seed: `2026092301`
- resampling unit: the 20 object clusters
- recompute both arm and control metrics on each resample
- report percentile 95% CI for `Delta_j`

### Secondary descriptive metrics

- pooled all-pairs ordinal concordance;
- pooled same-object ordinal concordance;
- D3-A2 cross-object concordance;
- D3-A3 cross-object concordance;
- accept-vs-rest AUC;
- nonreject-vs-reject AUC;
- per-object score distributions;
- A/B/C pairwise score correlation.

Secondary metrics cannot rescue a failed primary gate.

## 13. Arm-survival gates

An arm survives spent development only if all are true:

### B2-G1 — integrity

- exact 200 out-of-object scores exist;
- no non-finite score;
- score plane frozen before labels;
- no object leakage in PCA/ridge fitting.

### B2-G2 — above-chance cross-object direction

`C_cross(arm) > 0.5`

### B2-G3 — minimum control improvement

`Delta_arm >= 0.05`

### B2-G4 — bootstrap support

lower bound of paired cluster-bootstrap 95% CI for `Delta_arm` is `> 0`.

### B2-G5 — cohort-direction consistency

For both D3-A2 and D3-A3 separately:

`C_cross(arm) - C_cross(control) > 0`

A zero-eligible-pair cohort is a gate failure.

### B2-G6 — preserve useful local ordering

`C_same(arm) >= C_same(control) - 0.05`

This prevents a cross-object gain obtained by destroying the useful within-object signal observed in D3-B.

## 14. A/B/C selection rule

If no arm passes B2-G1..G6:

`D3_B2_REPRESENTATION_COMPLEMENTARITY_NOT_SUPPORTED`

Stop. No same-plane rescue is allowed.

If one arm passes, it becomes the sole development survivor.

If multiple arms pass, select exactly one by:

1. highest `C_cross`;
2. if exactly tied numerically, highest lower 95% bootstrap bound for `Delta`;
3. if still tied, lower mechanism complexity order: `A < B < C`.

Selection on this spent plane is development-only.

The selected arm is **not validated** and is not automatically frozen as a production candidate.

A separate transition must freeze it before a fresh non-holdout confirmatory cohort.

## 15. Complexity and anti-overfit contract

Forbidden during D3-B2 A/B/C development:

- DINO fine-tuning;
- XFeat fine-tuning;
- label-supervised adapter training;
- learned gate;
- neural fusion head;
- category/object-specific parameters;
- PCA dimension search;
- ridge-lambda search;
- XFeat threshold/top-k search;
- DINO layer search;
- alternative case aggregation;
- best-view rule changes;
- post-label normalization;
- orientation flip;
- arm mutation after score-label join;
- fourth arm introduced after outcomes;
- threshold/product-risk optimization.

Frozen shared constants:

- canonical grid: `14 x 14`
- canonical branch width: `64`
- XFeat `top_k=1024`
- XFeat detection threshold `0.05`
- Arm-C ridge `lambda=1e-3`
- 26 views
- symmetric-NN view score
- max-26 case aggregation.

## 16. Falsification and stop rules

D3-B2 is falsified on the spent plane if no predefined arm survives B2-G1..G6.

After failure, the following are forbidden as same-plane rescue:

- reweight A;
- alter B gate formula;
- tune reliability scaling;
- tune C lambda;
- change canonical grid;
- change PCA dimension;
- add/strip XFeat features;
- alter DINO layer;
- add a supervised head;
- change primary metric;
- reduce object-held-out scope;
- exclude difficult objects;
- reinterpret reverse orientation as success.

A scientifically distinct future program would require a new mechanism hypothesis and fresh governance identity.

## 17. Holdout and downstream boundary

At specification lock:

- D3-B remains closed;
- D3-B2 implementation is not authorized;
- D3-B2 feature extraction is not authorized;
- D3-B2 A/B/C execution is not authorized;
- spent labels are not authorized for D3-B2;
- fresh validation is not authorized;
- threshold/product-risk work is not authorized;
- D3-C remains blocked;
- `holdout100 = SEALED`.

## 18. Next allowed step

Exactly one bounded next step is allowed:

**D3-B2 specification QA / zero-science interface qualification.**

It may:

- statically verify all lineage/model/source bindings;
- verify the pinned DINO pre-scalar tensor interface;
- verify the pinned XFeat pre-scalar tensor interface;
- test CSP-14-v0, deterministic PCA sign handling, A/B/C math, ridge residualization and score-freeze guards on synthetic tensors/data only;
- verify that no scientific corpus or labels are reachable from the QA entrypoint.

It may not:

- extract D3-A2/D3-A3 DINO or XFeat features;
- run A/B/C on a scientific case;
- read spent labels/mappings;
- use fresh data;
- open `holdout100`.

Only after zero-science specification/implementation qualification passes may a separate bounded implementation/execution authorization be considered.

## 19. Prior-art context, not outcome evidence

This mechanism family is informed by, but not validated by:

- Caron et al., **DINO / Emerging Properties in Self-Supervised Vision Transformers**, ICCV 2021: patch-token representations can carry semantic structure.
- Potje et al., **XFeat: Accelerated Features for Lightweight Image Matching**, CVPR 2024: frozen XFeat exposes sparse keypoints, reliability scores and compact 64-D descriptors.
- Yang et al., **DOLG: Deep Orthogonal Fusion of Local and Global Features**, ICCV 2021: local information orthogonal to a global representation can be treated as complementary information.

These papers do not establish that D3-B2 will improve Image2Asset discrimination. That claim remains experimentally falsifiable under the gates above.
