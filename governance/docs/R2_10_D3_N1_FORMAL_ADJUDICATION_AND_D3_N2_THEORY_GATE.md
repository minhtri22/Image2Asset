# R2.10-D3-N1 — Formal Adjudication and D3-N2 Theory Gate

Date: 2026-09-22

Governance: **LEAN_RESEARCH_GOVERNANCE**

## D3-N1 development result

Workstation execution completed all 200 spent development cases and emitted:

- stage: `R2.10-D3-N1-DEVELOPMENT`
- verdict: `D3_N1_DEVELOPMENT_COMPLETE`
- classification: **MECHANISM_FALSIFIED**
- workstation result SHA-256: `39524c39a8c3335cbe992d68b2aa34989dae111d5b3bc8fa877f92630a110129`
- candidate_freeze_eligible: `false`
- holdout100: `SEALED`

Terminal-emitted primary development metrics:

| metric | value |
|---|---:|
| raw_joint_all | 0.529143475572047 |
| F_all (IRCA fidelity) | 0.42131896833170096 |
| G_all (SCPC geometry) | 0.4387755102040816 |
| Q_all = min(F,G) | 0.42131896833170096 |
| F_cross | 0.419155072955548 |
| Q_cross | 0.419155072955548 |
| Spearman(F,G) | 0.7334792288418788 |

The exact workstation JSON has not yet been copied into tracked repository evidence. Its SHA and canonical terminal summary are sufficient for the decisive scientific stop below; archival of the exact JSON is provenance housekeeping and does not authorize any additional run.

## Adjudication

### CAL — FAIL

The IRCA hypothesis does not survive.

A required gate was `cross_object_concordance(F) >= 0.50`; observed `F_cross = 0.419155072955548`.

The pooled all-pair result also moved in the wrong direction relative to the already-frozen raw joint development baseline:

`raw_joint_all = 0.529143475572047`

versus

`F_all = 0.42131896833170096`.

Therefore source-relative positive/negative 2D descriptor controls did **not** solve the cross-object calibration problem on the spent development plane.

No alternate control family, control strength, anchor statistic, score flip or fusion is admissible on this plane.

### GEO — FAIL

SCPC also fails an independent direct utility gate:

`G_all = 0.4387755102040816 < 0.50`.

The non-redundancy diagnostic itself is not the problem: `|rho(F,G)| = 0.73348 < 0.90`, so SCPC is not merely numerically identical to IRCA.

The problem is that its ordering is not useful enough in the preregistered direction.

This falsifies the current **single-source silhouette / max-over-projection** geometry signal as a quality discriminator under the frozen design.

### ARCH — FAIL

The single frozen prototype `Q_dev=min(F,G)` fails directly:

- `Q_all = 0.42131896833170096 < 0.50`
- `Q_cross = 0.419155072955548 < 0.50`

No candidate freeze is allowed.

`IRCA-DINO-XFEAT-SCPC-v1` therefore remains an **unfrozen rejected prototype name**, not a scientific candidate.

### DINO pooler warning

The runtime printed that ViT pooler weights were newly initialized. This does not invalidate this D3-N1 execution path because the frozen DINO scorer consumes `last_hidden_state[:,1:]` patch tokens and never uses the pooler output.

The exact local DINO weight SHA and frozen scorer implementation remained bound by the runner.

## Mechanistic interpretation — bounded, not causal proof

D3-N1 falsifies two specific assumptions:

1. **Self-perturbation calibration assumption** — robustness of 2D feature matching to source-derived positive/negative controls is not an adequate estimator of reconstruction difficulty or cross-object score comparability.
2. **Single-view silhouette observability assumption** — after crop/scale canonicalization and max-over-26 pose search, a source silhouette is too weak/ambiguous to order overall 3D publishability reliably.

This does **not** prove that all source-conditioned quality signals are useless.

It does show that continuing to search control variants or silhouette formulas on D3-A2/D3-A3 would be same-plane tuning and is forbidden.

## Why the next phase must be an observability / identifiability review

The reviewer target includes major form, components, structural defects and multi-view plausibility.

A single source image cannot directly observe hidden-side geometry. Likewise, 26 neutral renders generated from one deterministic mesh are mutually 3D-consistent by construction; consistency among those renders is not independent evidence that the mesh is correct.

Recent prior art reinforces this distinction:

- MEt3R (arXiv:2501.06336) evaluates consistency among independently generated multi-view images using reconstruction/warping.
- Paul et al. 2026 (arXiv:2605.18754) show learned 3D reconstruction backbones can hallucinate dense cross-view support even for inconsistent inputs, so reconstruction-based consistency itself needs failure-aware controls.
- Dehallu3D (arXiv:2603.01601) treats structural outliers/hallucinations through multi-view continuity constraints, again relying on information richer than one deterministic self-render set.

These papers motivate the next question; they do not establish a ready-made Image2Asset metric.

---

# R2.10-D3-N2 — Observability / Identifiability Theory Gate

Status: **SPECIFICATION / THEORY ONLY**

No model inference or new scientific execution is authorized.

## Scientific question

> Which reject/borderline failure modes in QG-TARGET-EVAL-v1.0 are actually observable from the evidence Image2Asset possesses at decision time, and what independent evidence source is minimally required for the non-observable modes?

## Required output A — failure observability matrix

For each reviewer-relevant failure class, classify whether it is observable from:

1. source RGB/alpha alone;
2. source + deterministic self-renders of one mesh;
3. mesh topology/geometry statistics alone;
4. repeated independent reconstructions / controlled perturbation ensemble;
5. external learned 3D plausibility prior;
6. true additional views or GT.

At minimum include:

- visible major-form mismatch;
- missing visible component;
- extra visible component;
- hidden/back-side hallucination;
- holes/protrusions/spikes;
- disconnected components;
- non-manifold/self-intersection/degenerate geometry;
- implausible thickness/depth;
- multi-view semantic/component inconsistency;
- texture/material mismatch (not an automatic reject by current rubric).

Each row must explicitly distinguish **detectable**, **partially observable**, and **not identifiable from available evidence**.

## Required output B — evidence independence test

Any future signal must answer:

> Is this signal independent evidence about reconstruction quality, or is it a deterministic consequence of the same reconstructed mesh?

Signals that only compare one mesh's own deterministic renders to each other cannot be promoted as independent geometry evidence.

## Required output C — bounded candidate-family review

Review exactly these three mechanism families without implementing them:

### Family 1 — mesh-validity / structural pathology

Examples: disconnected tiny components, non-manifold edges, degenerate faces, extreme local thickness/outlier protrusions, self-intersection when tractable.

Purpose: detect hard structural defects cheaply.

Limitation: a topologically clean but semantically wrong mesh can still pass.

### Family 2 — reconstruction stability / disagreement

Run the same frozen reconstruction mechanism under a small predeclared set of identity-preserving source perturbations or independent seeds and measure 3D disagreement.

Purpose: use instability as an uncertainty signal for ambiguous single-view inference.

Key requirement: prove that repeated reconstructions are genuinely independent enough to create new evidence rather than deterministic duplicates.

### Family 3 — external 3D plausibility prior

Use a frozen pretrained model or geometric prior on normal/depth/render/mesh representation without training on D3-A2/D3-A3 labels.

Purpose: inject information about plausible unseen geometry that cannot come from source-image matching alone.

Key risk: learned priors can hallucinate plausibility/support and may reproduce the same failure they are meant to detect.

## Required output D — theory/cost rejection before implementation

For each family, provide:

- exact information source;
- what target failure modes it can theoretically observe;
- known blind spots;
- compute/memory estimate on the current Intel Arc 140V / 32 GB workstation;
- whether a 20-case feasibility pilot can complete in <=30 minutes;
- whether a full 200-case spent-development run is expected <=90 minutes;
- falsification condition that does not require label tuning.

Any family that fails observability or cost justification is rejected **before code**.

## Promotion rule

D3-N2 may promote **at most one** mechanism family to implementation.

Promotion requires:

1. a clear observability advantage over IRCA/SCPC;
2. an independent evidence source, not self-render tautology;
3. no D3-A2/D3-A3 label fitting in the mechanism definition;
4. bounded commodity-hardware cost;
5. a predeclared development/falsification plan before outcomes.

If none survives theory review, quality-gate research should pause and the project should reassess whether the North Star needs a different product strategy (manual review, abstention-first policy, or a different reconstruction substrate).

## Current boundary

- D3-N1: **FORMALLY CLOSED — MECHANISM_FALSIFIED**
- candidate freeze: **CLOSED**
- fresh confirmation: **CLOSED**
- D3-C threshold/product-risk: **CLOSED**
- holdout100: **SEALED**
- D3-N2: **THEORY/SPECIFICATION ONLY**


## Exact result artifact acceptance

The exact workstation JSON was subsequently returned and independently reconstructed from the uploaded file using its original Windows CRLF serialization.

Verified exact byte evidence:

- byte length: `33716`
- SHA-256: `39524c39a8c3335cbe992d68b2aa34989dae111d5b3bc8fa877f92630a110129`
- repository evidence path: `evidence/r2_10/d3/n1/d3_n1_development_result.json`

The exact artifact strengthens the negative adjudication:

- DINO calibration valid: `200/200`
- XFeat calibration valid: `191/200`
- SCPC valid: `200/200`
- IRCA `F` creates `3584` score ties across `6126` eligible pooled pairs and `3401` ties across `5894` eligible cross-object pairs, demonstrating severe dynamic-range collapse.
- D3-A2 alone has `F_all=0.5113`, but `1837/1943` eligible pairs are score ties.
- D3-A3 has `F_all=0.3326` and `F_cross=0.3264`.
- all 20 leave-one-object-out ARCH folds fail; pass fraction = `0.0`.

These details do not change the classification; they make the falsification stronger.

D3-N1 remains closed and D3-N2 remains theory-only.
