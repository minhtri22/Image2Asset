# R2.10-D3-N1 — Bounded Development Design

Date: 2026-09-22

Status: **DESIGN LOCKED / DEVELOPMENT IMPLEMENTATION NOT YET AUTHORIZED**

## 1. Scientific question

D3-A3 showed that the frozen DINO/XFeat candidate fails globally while retaining substantial within-object ordering. The bounded D3-N1 question is:

> Can a label-free source-conditioned calibration remove object/difficulty-dependent score baselines, and can a separate geometry-sensitive projection signal add non-redundant evidence, without using object identity, class labels, GT, or holdout?

This is a new-candidate development program. It cannot rescue `PO-DINO-XFEAT-CONJ-v1` on D3-A3.

## 2. Why not directly use MEt3R / MVGBench-style self-consistency here?

MEt3R measures consistency between independently generated views by reconstructing/warping them. MVGBench likewise studies 3D self-consistency across generated multi-view sets.

Image2Asset's 26 neutral views are deterministic renders of **one already reconstructed mesh**. A self-consistency metric applied only to those renders risks becoming tautological: the views are already constrained by the same mesh/camera/render process.

Therefore D3-N1 does **not** adopt MEt3R or MVGBench as the primary geometry signal. Their methodological lesson is retained — separate appearance/semantic similarity from geometry consistency — but D3-N1 uses a source-conditioned geometry test that can discriminate whether the reconstructed mesh has a projection compatible with the observed source silhouette.

Relevant prior art:

- Asim et al., *MEt3R: Measuring Multi-View Consistency in Generated Images*, arXiv:2501.06336.
- Xie et al., *MVGBench: Comprehensive Benchmark for Multi-view Generation Models*, arXiv:2507.00006.
- Paul et al., *Can These Views Be One Scene? Evaluating Multiview 3D Consistency when 3D Foundation Models Hallucinate*, arXiv:2605.18754. This work is also a warning that learned 3D reconstruction backbones can themselves hallucinate support, motivating a lightweight non-learned geometry control in D3-N1.

The references motivate the decomposition; they do not establish that D3-N1's mechanism is correct.

---

## 3. Frozen development evidence

Allowed development-only evidence:

- spent D3-A2 cohort and its already-visible diagnostic labels/scores;
- spent D3-A3 cohort and its frozen labels/scores;
- existing source RGBA, alpha masks, reconstructed meshes and neutral renders belonging to those spent cohorts;
- existing frozen DINO and XFeat implementations/weights.

Forbidden:

- `holdout100`;
- treating D3-A3 as fresh confirmation for a new candidate;
- object/class-specific fitted means or lookup tables;
- threshold/product-risk tuning;
- searching multiple calibration families, multiple geometry metrics or fusion weights after seeing development outcomes.

All D3-A2/D3-A3 outcomes produced by this program are development evidence only.

---

## 4. Mechanism A — IRCA: Instance-Relative Control Anchoring

### 4.1 Goal

The raw DINO/XFeat scores are currently compared on one global scale. D3-B-FD shows that this scale is strongly object/difficulty dependent.

IRCA converts each specialist's raw case score into a **source-relative score** using only controls synthesized deterministically from that case's own source image.

No label, object ID, class ID, GT geometry, historical object mean, cohort statistic or holdout statistic enters the transform.

### 4.2 Reused raw case score

For specialist `k ∈ {DINO, XFEAT}`, let:

`S_k(x) = max over the frozen 26 render views of the already-frozen pair score`.

The underlying pair scorers remain unchanged:

- DINO: frozen symmetric foreground-patch nearest-neighbor cosine.
- XFeat: frozen `(mutual_matches / sqrt(source_keypoints * render_keypoints)) * median_match_cosine`.

Because the IRCA transform is monotone for a fixed source, calibration may be applied to the existing best-of-26 scalar without rescoring all 26 render views.

### 4.3 Control-image domain

Controls are generated **after** each specialist's historical canonical source crop, so the historical crop operation cannot cancel the perturbation.

DINO control base:

- historical `crop_square_rgba`;
- 224×224;
- grayscale;
- background 128;
- foreground patch mask transformed together with geometric controls.

XFeat control base:

- historical `crop_square_rgba`;
- 256×256;
- RGB;
- background 128.

No control is written back into scientific source evidence.

### 4.4 Six positive controls P

These are deliberately mild, identity-preserving perturbations around the image center:

1. rotation -5 degrees;
2. rotation +5 degrees;
3. horizontal shear -0.05;
4. horizontal shear +0.05;
5. isotropic scale 0.95;
6. isotropic scale 1.05.

Rendering rule:

- fixed original canvas;
- RGB interpolation: bicubic;
- mask interpolation: nearest-neighbor;
- uncovered RGB pixels: 128;
- uncovered mask pixels: 0;
- no random parameters.

For specialist `k`, compute its exact historical pair score between the unmodified canonical source and each positive control.

Define:

`H_k(x) = median(P_k1 ... P_k6)`.

Interpretation: source-specific **benign-match anchor**.

### 4.5 Six negative controls N

The negative controls preserve the source's foreground mask and exact foreground pixel histogram while destroying local spatial structure.

For negative index `j = 1..6`:

1. collect foreground RGB pixels in row-major order;
2. let `N` be foreground pixel count;
3. derive a digest:
   `h = SHA256(source_png_sha256 + "|IRCA_NEG|" + decimal(j))`;
4. derive initial `a0 = 1 + uint64(h[0:8]) mod max(1, N-1)`;
5. choose the first `a >= a0`, wrapping through `1..N-1`, such that `gcd(a,N)=1`;
6. derive `b = uint64(h[8:16]) mod N`;
7. destination foreground pixel index `i` receives source foreground pixel
   `(a*i + b) mod N`;
8. alpha/mask is unchanged.

If `N < 2`, the case is calibration-invalid.

The same procedure is applied in each specialist's canonical input space. A canonical foreground pixel for this permutation is defined by mask >= 0.5. There is no library RNG dependency.

Define:

`L_k(x) = max(N_k1 ... N_k6)`.

Using the maximum makes the chance-like anchor deliberately conservative.

### 4.6 Exact calibration transform

Calibration is valid only if:

`H_k(x) - L_k(x) > 1e-6`.

Then:

`C_k(x) = clip((S_k(x) - L_k(x)) / (H_k(x) - L_k(x)), 0, 1)`.

If the anchor span is invalid, `C_k(x)=INVALID`; it is **not** imputed.

The instance-conditioned fidelity axis is:

`F(x) = min(C_DINO(x), C_XFEAT(x))`.

If either specialist is invalid, `F(x)=INVALID`.

No ECDF reference is used in IRCA.

---

## 5. Mechanism B — SCPC: Source-Conditioned Projection Consistency

### 5.1 Goal

Use a deterministic, non-learned geometry-sensitive signal that asks:

> Does at least one projection of the reconstructed mesh have a silhouette compatible with the observed source object?

This is deliberately different from DINO/XFeat appearance agreement.

### 5.2 Inputs

For each case:

- source alpha mask from the frozen M1 RGBA;
- alpha masks from the frozen 26 canonical neutral renders.

No RGB values, labels, object identity, GT mesh or learned model are used by SCPC.

### 5.3 Canonical mask transform

For source and each render mask independently:

1. foreground = alpha > 0;
2. find tight foreground bounding box;
3. expand by 10% of the maximum bbox dimension on each side, clipped to image bounds;
4. crop;
5. center on a square zero background;
6. resize to 224×224 with nearest-neighbor;
7. binarize to {0,1}.

Empty masks are invalid.

### 5.4 Per-view region overlap

For source mask `M_s` and render mask `M_v`:

`IoU_v = |M_s ∩ M_v| / |M_s ∪ M_v|`.

### 5.5 Per-view boundary agreement

Boundary extraction:

- a foreground pixel is a boundary pixel when any of its 8 neighbors is background/outside.

Tolerance:

- fixed Chebyshev radius = 2 pixels at 224×224;
- a boundary pixel is matched when the other boundary has at least one pixel inside its 5×5 neighborhood.

Define:

- boundary precision = matched render-boundary pixels / render-boundary pixels;
- boundary recall = matched source-boundary pixels / source-boundary pixels;
- `BF1_v = 2PR/(P+R)`.

If either boundary is empty, the view is invalid.

### 5.6 Exact SCPC score

Per view:

`G_v = sqrt(IoU_v * BF1_v)`.

Case geometry score:

`G(x) = max over the frozen 26 views of G_v`.

Record the winning view, `IoU`, and `BF1`.

Rationale for max-over-26: the YCB source camera pose is not the canonical neutral-render camera. The metric asks whether any frozen mesh projection can explain the single observed silhouette; it does not claim the source pose is known.

---

## 6. Single predetermined development prototype

No fusion search is allowed.

If both mechanism outputs are valid:

`Q_dev(x) = min(F(x), G(x))`.

Otherwise `Q_dev(x)=INVALID`.

This is the **only** D3-N1 development prototype. No weighted sum, logistic fit, score flip, alternate min/max rule or object-specific threshold may be tried after outcomes are inspected.

If the mechanism-survival gates below fail, D3-N1 stops and returns to theory/reframe.

---

## 7. Development evaluation plane

Evaluate on spent D3-A2 and D3-A3 only.

Metrics are computed:

1. separately per spent cohort;
2. on the pooled development rows;
3. with object identity retained solely as an analysis cluster, never as a candidate input.

Primary diagnostic:

- ordinal pairwise concordance with utility order
  `reject < borderline < accept`.

Report separately:

- all eligible pairs;
- same-object pairs;
- cross-object pairs.

Secondary:

- AUC nonreject-vs-reject;
- AUC accept-vs-rest;
- per-object median/IQR;
- invalid calibration rate;
- Spearman rank correlation between `F` and `G`.

These are development diagnostics, not confirmatory claims.

---

## 8. Predeclared mechanism-survival / falsification gates

### 8.1 CAL-SURVIVE

IRCA survives only if **all** are true on pooled spent development evidence:

1. valid anchors for at least 95% of cases for DINO;
2. valid anchors for at least 95% of cases for XFeat;
3. `cross_object_concordance(F) >= 0.50`;
4. `cross_object_concordance(F) - cross_object_concordance(raw_joint) >= 0.10`;
5. `same_object_concordance(F) >= same_object_concordance(raw_joint) - 0.05`.

Failure of any item falsifies the current IRCA mechanism.

### 8.2 GEO-SURVIVE

SCPC survives only if **all** are true:

1. valid `G` for at least 99% of cases;
2. `all_pair_concordance(G) > 0.50`;
3. `AUC(nonreject vs reject, G) > 0.55`;
4. absolute Spearman correlation `|rho(F,G)| < 0.90`.

Item 4 is a non-redundancy check; it is evaluated only when CAL-SURVIVE passes. If CAL-SURVIVE fails, D3-N1 stops before architecture promotion.

### 8.3 ARCH-SURVIVE

The predetermined prototype `Q_dev=min(F,G)` survives only if **all** are true:

1. `all_pair_concordance(Q_dev) > 0.50`;
2. improvement over the raw frozen joint candidate on the same pooled rows is at least +0.10 absolute;
3. `cross_object_concordance(Q_dev) > 0.50`;
4. `same_object_concordance(Q_dev) >= same_object_concordance(raw_joint) - 0.05`;
5. leave-one-object-out recomputation has concordance > 0.50 in at least 80% of valid folds.

No bootstrap p-value is used to "promote" a development candidate. These gates only determine whether the mechanism is strong enough to justify a **future fresh confirmatory study**.

### 8.4 Stop rule

If CAL-SURVIVE, GEO-SURVIVE or ARCH-SURVIVE fails:

- do not search alternate controls;
- do not change the six positive/negative controls;
- do not switch geometry metric;
- do not search fusion weights;
- do not freeze a candidate;
- return to a new theory/specification phase.

---

## 9. Cost / hardware model

Target workstation:

- Intel Core Ultra 7-258V;
- 32 GB RAM;
- Intel Arc 140V / 16 GB addressable graphics memory;
- Windows;
- existing pinned DINO XPU and XFeat CPU runtimes already demonstrated operational.

For **200 spent cases** (D3-A2 + D3-A3):

### IRCA additional work

Per case, per specialist:

- 6 positive controls;
- 6 negative controls;
- source descriptor/features computed once and reused.

Total new control encodes per specialist:

`200 * 12 = 2,400`.

No 26-view render rescoring is required if the frozen raw best-of-26 case score is available. If a spent cohort's raw best-of-26 score artifact is unavailable, implementation must stop or reconstruct the scalar only from already-frozen raw/rank artifacts; it may not silently launch fresh 26-view model inference under D3-N1.

Compared with one fresh 26-view scoring pass, control-image model work is approximately:

`12 / 26 ≈ 46.2%`

of the render-side inference count, before source-feature reuse.

DINO:

- same frozen ViT-B/16;
- XPU;
- batch size 1 is sufficient;
- no new weights.

XFeat:

- same frozen XFeat;
- CPU;
- source descriptors reused across 12 controls;
- no new weights.

### SCPC work

`200 * 26 = 5,200` mask comparisons at 224×224.

Operations are binary mask transforms, IoU, 8-neighbor boundary extraction and 5×5 tolerance matching. This is CPU-only and expected to be negligible relative to DINO/XFeat inference.

### Storage

Control images are generated in memory and need not be retained.

Persist only:

- 12 control scores per specialist per case;
- anchors `H/L`;
- calibrated scores;
- SCPC per-view rows;
- final diagnostics and provenance.

Expected persistent output is small (CSV/JSON scale, not image/model scale).

### Bounded feasibility pilot

Before the full 200-case development run, implementation must execute exactly **20 cases / 2 complete object identities** selected by the deterministic rule "lowest two spent object IDs available in D3-A2 development evidence".

The pilot is **runtime/integrity only**:

- do not read utility labels;
- verify deterministic control hashes/scores across one repeat on exactly two fixed pilot cases;
- measure wall-clock and peak process memory;
- extrapolate full 200-case runtime.

Feasibility PASS requires:

1. no OOM / device fallback;
2. estimated full 200-case runtime <= 3 hours;
3. peak host RSS <= 24 GiB;
4. if XPU memory telemetry is available, peak allocated <= 12 GiB;
5. repeated pilot control scores agree within `1e-6` absolute.

If telemetry is unavailable, record `UNAVAILABLE`; lack of telemetry alone is not failure.

The pilot does not evaluate labels and cannot promote/falsify scientific mechanisms.

---

## 10. Implementation architecture after design QA

Only after this design passes zero-science QA may implementation open.

One Lean development macro should contain:

```text
static tests
  ↓
20-case unlabeled feasibility pilot
  ↓ if PASS
IRCA anchors on spent D3-A2 + D3-A3
  ↓
SCPC on the same spent evidence
  ↓
freeze development outputs
  ↓
ONLY THEN read spent utility labels
  ↓
CAL-SURVIVE
  ↓
GEO-SURVIVE
  ↓
ARCH-SURVIVE
```

The macro may checkpoint by object identity.

No fresh cohort, holdout, threshold or product-risk work belongs in this macro.

---

## 11. Candidate-freeze rule

Only if all three mechanism-survival gates PASS may D3-N1 freeze exactly one candidate:

`IRCA-DINO-XFEAT-SCPC-v1`

with:

- the exact six positive controls above;
- the exact six source-derived pixel-permutation negatives above;
- exact `H/L` definitions;
- exact `C_DINO`, `C_XFEAT`, `F=min(...)`;
- exact SCPC metric;
- exact `Q=min(F,G)`;
- no learned/fitted weights.

If any gate fails, this candidate name is **not** frozen.

---

## 12. Fresh non-holdout confirmation plan

D3-A3 is spent and cannot confirm D3-N1.

After and only after candidate freeze:

1. audit remaining non-holdout source availability;
2. exclude every identity/case exposed in D3-A2, D3-A3 or other development work;
3. do not use `holdout100` to solve cohort scarcity;
4. freeze a deterministic selection rule before acquisition;
5. target at least 10 object identities × 10 views = 100 cases if the source permits;
6. freeze source hashes, reviewer modality, presentation and contamination contract before candidate scores are linked to labels;
7. run exactly one confirmatory candidate with no same-cohort redesign.

If the current YCB pool cannot supply a clean cohort, acquisition must move to a new predeclared non-holdout source dataset or newly recovered previously unavailable eligible identities.

---

## 13. Current authorization

This document is a design lock only.

Authorized now: **zero-science design QA**.

Not authorized:

- D3-N1 implementation;
- DINO/XFeat control inference;
- SCPC materialization;
- development label analysis;
- candidate freeze;
- fresh cohort acquisition;
- threshold/product-risk work;
- holdout access.

`holdout100 = SEALED`.
