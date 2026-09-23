# Product North Star v1 — A→E Layer Reuse Analysis

Date: 2026-09-24  
Mode: PRODUCT_FIRST_LIGHTWEIGHT_GOVERNANCE  
Purpose: determine what can be reused directly from prior phases before selecting an MVP architecture.

This document does **not** select a final architecture and does not open a scientific experiment.

## Layer model

```text
A. PERCEPTION / CONSENSUS
          ↓
B. STRUCTURAL PRIOR / SCAFFOLD
          ↓
C. GENERATOR
          ↓
D. GEOMETRY STABILIZER
          ↓
E. CRITIC / REPAIR SELECTION
          ↓
USABLE ASSET
```

## Executive map

| Layer | Required input | Required output | Direct reuse from prior phases | Missing/new work | MVP expansion risk |
|---|---|---|---|---|---|
| A — Perception / consensus | user RGB/RGBA image | structural evidence bundle: foreground mask/silhouette, canonical crop, optional feature/edge/semantic evidence and agreement | RGBA composition/canonicalization, alpha-mask handling, DINO preprocessing/features, XFeat preprocessing/features, SCPC silhouette utilities | deploy-time foreground segmentation for arbitrary images; actual multi-model consensus; optional semantic/depth/normal sources | **MEDIUM for A-lite / HIGH for full multi-model consensus** |
| B — Structural prior / scaffold | A evidence + original RGB, optionally object-family hypothesis | canonical scaffold: axes, bbox, symmetry, coarse primitives/parts or geometry constraints | canonical masks/silhouette helpers; mesh measurements can inform later checks | scaffold representation + estimator are new; historical TripoSR has no scaffold-conditioning input path | **HIGH if inserted before TripoSR** |
| C — Generator | normalized image/RGBA | raw GLB + provenance | historical TripoSR commit/checkpoint/runtime, Intel Arc XPU worker, 100/100 D3-A3 reconstruction execution, resume/provenance machinery, GLB validation | thin arbitrary-input product wrapper; general user-image normalization/background removal | **LOW** |
| D — Geometry stabilizer | raw GLB, optionally A/B structural evidence | stabilized GLB + repair manifest + before/after structural measurements | MSP-HARD-RISK-v0 implementation: load/empty, nonfinite, zero scale, isolated vertices, degenerates, duplicates, boundary/nonmanifold/winding, orphan fragments; Trimesh already used; GLB validator | safe mutation/repair operators and bounded rollback policy | **LOW–MEDIUM** |
| E — Critic / repair selection | source image + raw/repaired GLBs + renders + structural measurements | defect report + candidate preference/revert decision; later optional targeted repair request | 26-view neutral renderer; DINO/XFeat source↔render machinery; SCPC silhouette comparison; MSP structural detector; historical review packaging | product-level relative comparison controller; repair-action mapper; no global threshold should be inherited | **MEDIUM for one-shot selector / HIGH for autonomous iterative loop** |

## A — Perception / consensus

### Reusable now

1. **RGBA/mask materialization**
   - `research/current/r2_10_d3_a3/src/materialize_d3_a3_m1_rgba.py`
   - deterministic RGB + mask → RGBA composition.
2. **Canonical foreground/crop utilities**
   - `po_dino_lib.crop_square_rgba`
   - D3-N1 `canonical_mask_from_rgba`, boundary and dilation helpers.
3. **Two existing visual representations**
   - DINO patch features.
   - XFeat local features/matches.
4. **Silhouette comparison**
   - SCPC has source-mask ↔ rendered-mask IoU and tolerant boundary-F1 code.

### Important limitation

The prior RGBA path consumed **dataset-provided PBM masks**. That does not solve foreground extraction for an arbitrary product image.

DINO/XFeat also do not themselves produce the proposed “consensus shape”; they are reusable observers/features, not a finished consensus engine.

Therefore:

- **A-lite** can reuse substantial plumbing.
- the full “thầy bói xem voi” multi-model agreement layer is still materially new work.

### Minimal A-lite contract

```text
input:
  original RGB/RGBA

output:
  original RGB preserved
  foreground alpha/mask
  canonical crop
  silhouette/boundary map
  optional DINO/XFeat features
```

Do not discard RGB. Structural and semantic channels should remain separate.

## B — Structural prior / scaffold

### Potential output

A product-useful scaffold could contain only inexpensive, representation-neutral facts:

```text
bbox
centroid
principal axes
aspect ratios
symmetry hints
coarse silhouette hull
optional primitive/part hypotheses
```

### What can be reused

Canonical silhouette/mask operations from A can provide bbox, centroid, axes and coarse shape evidence.

MSP mesh measurements can later test whether a generated/repaired mesh violates simple structural expectations.

### Main blocker

The preserved TripoSR path accepts an image; it does **not** expose a ready interface such as:

```text
image + scaffold -> constrained reconstruction
```

Therefore a strong B→C architecture would require one of:

1. changing TripoSR internals;
2. using another generator that accepts geometry conditioning;
3. moving B after generation and using it as a repair/reference constraint.

For MVP economics, option 3 is much smaller than inventing a new conditioned generator path.

## C — Generator

This is the highest-reuse layer.

Inherited facts:

- exact historical TripoSR commit: `4feebafc0d09fb7006deec09d25a978b03e793de`;
- checkpoint SHA-256: `429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee`;
- local XPU execution on Intel Arc 140V;
- D3-A3 M2: 100/100 reconstruction completion;
- reconstruction artifact integrity independently audited;
- product smoke code already validates GLB v2 structure and artifact hashes.

The historical execution configuration already binds:

```text
I2A_TRIPOSR_DEVICE=xpu
I2A_TRIPOSR_MC_RESOLUTION=256
I2A_TRIPOSR_CHUNK_SIZE=4096
I2A_TRIPOSR_FOREGROUND_RATIO=0.85
```

### Product work still needed

The research runner is governance-heavy. Product v0 needs a thin wrapper:

```text
arbitrary image
  -> normalize/background preparation
  -> preserved TripoSR worker
  -> asset.glb
  -> simple manifest
```

No generator research is required to build this layer.

## D — Geometry stabilizer

This layer inherits more than initially appeared.

### Existing detector

`research/current/r2_10_d3_a3/src/d3_n2_p1_msp.py` already implements direct mesh inspection for:

- LOAD_OR_EMPTY
- NONFINITE_VERTEX
- ZERO_SCALE
- ISOLATED_VERTEX
- DEGENERATE_FACE
- DUPLICATE_FACE
- BOUNDARY_EDGE
- NONMANIFOLD_EDGE
- WINDING_CONFLICT
- ORPHAN_FRAGMENT

It also computes connected components, component area fractions, bbox scale and edge-incidence structure without silently repairing the mesh.

### Missing actuator

The project currently has a **detector**, not a product repair engine.

New D work is therefore bounded and concrete:

```text
detect
  ↓
apply conservative repair candidate
  ↓
remeasure
  ↓
keep/revert
```

Candidate repair operations can be independently implemented without changing the generator:

- remove isolated vertices;
- remove duplicate/degenerate faces;
- remove clearly tiny orphan components;
- repair normals/winding where safe;
- normalize transforms/scale;
- only later consider hole filling, smoothing, remeshing or simplification because these can alter visible shape.

This makes D one of the cheapest genuinely new product layers.

## E — Critic / repair selection

This is where the failed quality-gate program becomes useful product infrastructure.

### Directly reusable sensors

1. **Neutral 26-view renderer**
   - `research/archive/r2_4_b/blender/render_neutral_multiview.py`
   - canonical normalization and texture-neutral renders.
2. **DINO source↔render patch comparison**
   - existing feature extraction and symmetric nearest-neighbor similarity.
3. **XFeat source↔render local matching**
   - existing descriptors and mutual-nearest-neighbor machinery.
4. **SCPC**
   - source silhouette ↔ rendered silhouette IoU/boundary-F1.
5. **MSP**
   - direct mesh structural defects.

### Critical reinterpretation from prior evidence

D3-B failed as a **global cross-object quality discriminator**, but its failure decomposition showed:

```text
joint same-object concordance = 0.744186
joint cross-object concordance = 0.339639

DINO same-object  = 0.575581
DINO cross-object = 0.303095

XFeat same-object  = 0.802326
XFeat cross-object = 0.371023
```

Thus the reusable product role is **not**:

```text
absolute score > threshold => good asset
```

A much better fit is a same-input comparison:

```text
RAW candidate
vs
REPAIRED candidate
for the SAME source image
```

This avoids depending on the cross-object calibration regime that failed.

SCPC likewise failed as an absolute quality discriminator; it can still be reused as a descriptive source-projection delta for the same object, not as a universal publishability gate.

### MVP-sized E

Do not build an autonomous iterative agent first.

Small version:

```text
raw GLB
  ↓
one conservative repair candidate
  ↓
render both
  ↓
compare:
  structural defects
  source-visible silhouette
  optional DINO/XFeat relative evidence
  ↓
KEEP REPAIR or REVERT TO RAW
```

This is product selection, not a new scientific threshold study.

## What is cheap vs what expands the MVP

### Lowest expansion

**C — preserved TripoSR generator**

Almost all core execution already exists.

### Low-to-medium expansion

**D — Smart Mesh Lite**

The hard-risk detector already exists; the missing work is a bounded set of repair operators plus rollback.

### Medium expansion

**E-lite — one-shot raw-vs-repaired critic**

Renderer and most observers already exist. The new component is primarily orchestration/relative candidate selection.

### Medium expansion

**A-lite**

Canonicalization exists, but arbitrary-user-image foreground segmentation is still missing.

### High expansion

**Full A — multi-model “thầy bói xem voi” consensus**

The project has reusable feature observers but no existing consensus-shape producer, semantic arbiter, depth/normal ensemble or agreement representation.

### High expansion

**B before C — scaffold-conditioned generation**

The current TripoSR generator has no scaffold-conditioning interface. This would turn an MVP feature into generator/model architecture work.

### Highest expansion if combined too early

```text
full A
 + semantic arbiter
 + B scaffold
 + modified/conditioned C
 + D
 + iterative E
```

That is effectively a new research system, not a minimal MVP.

## Reuse economics by earlier candidate

| Earlier candidate | A→E mapping | Reuse economics |
|---|---|---|
| TripoSR raw | C | **very cheap / existing** |
| Smart Mesh Lite | C+D | **cheap** |
| Generate→Critique→Repair | C+D+E | **moderate; high prior-code reuse** |
| “Thầy bói xem voi” A-lite + existing generator | A+C (+D/E) | **moderate if consensus is shallow** |
| Full consensus-first | full A+B+C | **large new surface** |
| Coarse-to-Fine constrained generation | B+C | **large unless generator already supports conditioning** |
| Structural scaffold as post-generation reference | A/B + D/E | **moderate** |
| Multi-model Smart Mesh | A+B+C+D | **large** |
| Multi-view independent generation | A/B+C | **large compute/dependency surface** |

## Key architectural consequence

The prior phases already provide a nearly complete **generation + observation** spine:

```text
        C: TripoSR
             ↓
        raw GLB
             ↓
   D-sensor: MSP
             ↓
  neutral 26-view render
             ↓
E-sensors: SCPC / DINO / XFeat
```

What is missing is primarily:

```text
D-actuator: conservative mesh repair
E-controller: raw-vs-repaired keep/revert
A-product: arbitrary-image foreground preparation
```

This is substantially smaller than building a full new multi-model 3D architecture.

## Boundary

This analysis does not select the MVP composition yet.

The next product decision should compare a small number of compositions on:

- new code surface;
- dependency/model count;
- local runtime;
- failure blast radius;
- amount of prior code/evidence reused;
- whether it directly improves visible/structural usability.

No fresh benchmark, holdout access, retraining or model search is needed for that decision.
