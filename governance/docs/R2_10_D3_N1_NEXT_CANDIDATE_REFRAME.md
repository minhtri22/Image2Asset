# R2.10-D3-N1 — Next-Candidate Reframe: Instance Calibration + Geometry-Specific Evidence

Date: 2026-09-22

Status: **SPECIFICATION / THEORY REFRAME ONLY — NO NEW CANDIDATE EXECUTION AUTHORIZED**

## Why a reframe is required

D3-B failed globally, but failure decomposition shows that the frozen score retains substantial within-object ordering while failing across object identities.

The dominant failure is therefore not adequately described as "DINO/XFeat do not work." The more precise working mechanism is:

> **absolute feature-agreement scores are object/difficulty dependent and are not cross-object calibrated for utility; global ECDF + min-fusion preserves that object-baseline shift.**

The current evidence is consistent with an object-identity confound, not with a simple globally reversed score.

## Prior-art anchors

This reframe is aligned with recent 3D-generation evaluation work that separates semantic/image similarity from geometry and multi-view consistency rather than relying on a single appearance-similarity scalar.

1. **MEt3R — Measuring Multi-View Consistency in Generated Images** (Asim et al., 2025), arXiv:2501.06336.
   - Uses geometry-aware warping from dense 3D reconstruction and compares aligned feature maps.
   - Motivation: multi-view consistency should be measured independently from sampling/content specifics.

2. **MVGBench — Comprehensive Benchmark for Multi-view Generation Models** (Xie et al., 2025), arXiv:2507.00006.
   - Separates 3D geometry/texture consistency, image quality and semantics.
   - Introduces a 3D self-consistency measure based on reconstructions from disjoint generated views instead of relying only on target-view similarity.

3. **GaussianAnything / image-conditioned 3D evaluation** (ICLR 2025, OpenReview id P4DbTSDQFu).
   - Uses different metric families for rendered-image quality/alignment and 3D shape quality.
   - This supports treating image similarity and 3D structural quality as distinct axes.

These papers do not prove the mechanism observed here; they provide independent methodological support for decomposing evaluation into separate semantic/fidelity and geometry-consistency axes.

## Candidate mechanism hypotheses

### H1 — Instance-conditioned calibration

Raw DINO/XFeat agreement should not be interpreted on one global absolute scale.

A deployable candidate should estimate a **source-specific reference scale** without labels or object identity, for example:

- source-to-source controlled transform stability;
- source self-similarity ceiling under deterministic augmentations;
- source-specific feature/keypoint availability and matchability;
- calibrated actual-render agreement relative to that source-specific ceiling/null.

The goal is to remove object-dependent score baseline while preserving view/reconstruction quality ordering.

### H2 — Geometry/multi-view self-consistency as a separate axis

Appearance/semantic alignment should not carry the full burden of 3D quality assessment.

A separate geometry-sensitive signal should test whether the 26 views are compatible with one coherent 3D object, for example:

- reconstruction/warp consistency across disjoint view subsets;
- depth/normal consistency;
- silhouette or reprojection consistency;
- rigid multi-view feature/track consistency.

### H3 — Hierarchical gate, not one scalar min-fusion

The next architecture should be considered as a small decision system:

```text
source-conditioned fidelity/calibration
        +
geometry / multiview consistency
        ↓
publish / abstain / reject
```

A hard geometry failure may justify reject even when semantic similarity is high. Conversely, a low absolute semantic feature score should not automatically reject an object if source-specific calibration shows that the object is intrinsically difficult for that feature extractor.

## Falsification requirements before fresh validation

Development may use only spent evidence (D3-A2/D3-A3 and other explicitly development-visible material).

A candidate mechanism is not eligible for fresh validation unless all of the following hold:

1. **Calibration test:** label-free instance conditioning materially reduces between-object baseline dispersion without destroying within-object ordering.
2. **Geometry test:** the proposed geometry signal responds to known structural/multi-view failures rather than merely reproducing semantic appearance.
3. **Ablation:** calibration and geometry axes each have an interpretable role; one is not redundant with the other.
4. **No object-ID dependency:** the method must work for an unseen object without knowing its class or historical object-specific mean.
5. **Finite design:** freeze exactly one candidate architecture before fresh labels/scores are accessed.

## Fresh-validation rule

No new candidate may be confirmed on D3-A3.

After development-only work, one candidate must be frozen and evaluated on a **new non-holdout cohort**. If the current YCB reachable pool is exhausted, the project must obtain a new predeclared non-holdout source cohort or independently recover previously unavailable eligible identities.

`holdout100` remains sealed and cannot be used to solve cohort scarcity.

## Immediate next step

Do **not** run more DINO/XFeat inference now.

The next scientific step is a bounded **D3-N1 development design** on spent evidence:

1. define one label-free instance-calibration transform;
2. define one geometry/multi-view consistency signal from prior art that is feasible on the existing commodity workstation;
3. specify a minimal development-only comparison against the frozen failed candidate;
4. preregister falsification conditions;
5. only then implement the prototype.

No threshold, product-risk or holdout work is open.
