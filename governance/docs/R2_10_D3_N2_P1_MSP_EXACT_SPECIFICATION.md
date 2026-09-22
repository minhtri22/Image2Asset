# R2.10-D3-N2-P1 — Mesh Structural Pathology Exact Specification

Date: 2026-09-22

Status: **SPECIFICATION LOCKED / ZERO-SCIENCE QA REQUIRED / IMPLEMENTATION CLOSED**

Governance: **LEAN_RESEARCH_GOVERNANCE**

Reserved family name: `MSP-HARD-RISK-v0`

This is a **hard structural-risk / abstention signal only**. It is not a complete publishability score and it makes no claim about hidden-side semantic correctness.

## 1. Origin and scope

D3-N2 theory review promoted exactly one family:

`F1_MESH_STRUCTURAL_PATHOLOGY`

because mesh topology/geometry is directly measurable on the delivered artifact, has a clear observability advantage for hard structural defects, and can run without a learned model or GPU.

This specification freezes one implementation before any code or new spent-label analysis.

Forbidden interpretations:

- structural cleanliness does not imply semantic correctness;
- topological validity does not prove hidden-side fidelity;
- a PASS from MSP cannot auto-publish an asset by itself;
- MSP is not allowed to rescue the falsified D3-N1 candidate.

## 2. Exact input binding

Development evidence is the same already-spent 200-case plane:

- D3-A2 exact100;
- D3-A3 exact100.

### 2.1 D3-A2 mesh corpus

Canonical reconstruction evidence:

- D1 complete evidence audit SHA-256:
  `a1b987027ee7a0911d95237a1afff36834bee242c5ccdf3ca4dc4c3aadd6ff8b`
- ordered artifact-set SHA-256:
  `3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0`
- preserved local audit path:
  `evidence/local/legacy-root/r2_10_d1_complete_evidence_audit.json`
- REPO-GOV-V2 migration inventory Git blob:
  `bd3d938bcd461d64fc0ac85ac7e0d52a4293eda0`

GLB resolution rule is the historical D2-A rule and must not be changed:

- if provenance is `REPLAY_RESOLVED_SUCCESS`:
  `D:\I2A\r2_10_d1_f1_retry\<case_id>\reconstruction\raw.glb`
- otherwise:
  `D:\I2A\r2_10_d1_reconstruction\<case_id>\reconstruction\raw.glb`

Every GLB must match the artifact SHA stored in the frozen D1 audit.

### 2.2 D3-A3 mesh corpus

Canonical reconstruction evidence:

- M2 reconstruction aggregate SHA-256:
  `e6c1905cf48e7b4707bfaa6cfa01286409b8b4de89525d7acb3d9d306e92e2ef`
- M2 reconstruction integrity-audit SHA-256:
  `9f4c0b28394645015b1c22c43a86bafa75d447b3d1153d8223d1238ae97ace67`
- M2 artifact inventory SHA-256:
  `e1d94fd896dabf7cfbd0701d644af955d0bc88a5a2971d559262cbc6c3ecf684`
- local artifact inventory:
  `D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_artifact_inventory.json`

The implementation must use the paths and SHA-256 values from that exact artifact inventory. It may not reconstruct any mesh again.

### 2.3 Loader/runtime

Pinned runtime:

`D:\I2A\r1-xpu\venv\Scripts\python.exe`

Required mesh library:

`trimesh == 4.0.5`

The runtime is CPU-only for this program. XPU/GPU must not be initialized.

GLB load semantics:

1. `trimesh.load(path, force="scene", process=False)`;
2. enumerate geometry-bearing scene nodes in lexicographic node-name order;
3. copy each referenced `Trimesh`;
4. apply the exact scene-graph transform for that node;
5. concatenate transformed meshes without repair or simplification;
6. preserve original vertex/face indexing within each copied geometry except for deterministic concatenation offsets.

No `process=True`, repair, merge-vertices, hole filling, remeshing or normal fixing is allowed before measurement.

If the file cannot be represented as at least one non-empty triangle mesh, set `LOAD_OR_EMPTY`.

## 3. Scale and numerical tolerances

Let transformed vertices be `V`.

If any coordinate is non-finite, set `NONFINITE_VERTEX` and do not compute scale-sensitive metrics.

Otherwise define:

`D = ||bbox_max - bbox_min||_2`

A valid geometric scale requires `D > 1e-12`.

Define:

`eps_area = max(D^2 * 1e-12, 1e-18)`

A triangle is geometrically degenerate when its area is `<= eps_area`.

No tolerance is used for repeated face indices, duplicate face identities or edge-incidence counts.

## 4. Exact structural measurements

All counts are computed on the transformed, concatenated, unprocessed triangle mesh.

### 4.1 Basic validity

Record:

- `vertex_count`
- `face_count`
- `finite_vertex_count`
- `isolated_vertex_count`
- `bbox_diagonal`

Flags:

- `LOAD_OR_EMPTY`: load failure, zero vertices or zero faces;
- `NONFINITE_VERTEX`: any non-finite coordinate;
- `ZERO_SCALE`: finite mesh with `D <= 1e-12`.

An isolated vertex is a vertex index not referenced by any face.

### 4.2 Degenerate and duplicate faces

For each triangle `(a,b,c)`:

- repeated-index degenerate iff `a=b`, `b=c` or `c=a`;
- geometric area is `0.5 * ||(V_b-V_a) x (V_c-V_a)||`;
- geometric degenerate iff area `<= eps_area`.

Record:

- `repeated_index_face_count`
- `zero_area_face_count`
- `duplicate_face_count`

Duplicate-face identity is orientation-insensitive:

`key = sorted(a,b,c)`.

For each repeated key, all occurrences after the first count as duplicates.

### 4.3 Edge incidence and winding

For each oriented triangle `(a,b,c)`, emit directed edges:

`(a,b), (b,c), (c,a)`.

The undirected edge key is:

`(min(u,v), max(u,v))`.

Record:

- `unique_edge_count`
- `boundary_edge_count`: incidence = 1
- `manifold_edge_count`: incidence = 2
- `nonmanifold_edge_count`: incidence > 2

For an incidence-2 edge, define orientation sign:

- +1 when traversal is min→max;
- -1 when traversal is max→min.

A `winding_conflict_edge` is an incidence-2 edge whose two signs are equal.

Record:

`winding_conflict_edge_count`.

### 4.4 Face-connected components

Faces are in the same component when connected through one or more shared undirected edges.

For an edge incident to more than two faces, all incident faces are unioned into the same connectivity component.

For each component record:

- face count;
- unique referenced vertex count;
- total triangle surface area;
- area fraction of whole-mesh non-negative surface area;
- face fraction of total face count.

Sort component records by:

1. descending surface area;
2. descending face count;
3. ascending minimum face index.

Record:

- `component_count`
- `largest_component_area_fraction`
- `tiny_component_count`
- `tiny_component_total_area_fraction`

A component is `tiny` iff both:

`component_area_fraction < 0.001`

and

`component_face_fraction < 0.01`.

This definition intentionally does not classify multiple similarly sized components as pathology; therefore legitimate multi-part topology such as chain links is not automatically rejected merely because `component_count > 1`.

## 5. Explicitly excluded from v0

### 5.1 Self-intersection

`MSP-HARD-RISK-v0` does **not** measure general triangle-triangle self-intersection.

Reason:

- robust self-intersection often needs additional collision/BVH dependencies;
- runtime is data-dependent;
- D3-N2 theory required a bounded CPU-only mechanism;
- silently using an unavailable or approximate collision backend would violate the evidence contract.

Emit:

`self_intersection_status = "NOT_MEASURED_V0"`.

No claim about self-intersection is permitted.

### 5.2 Semantic shape correctness

No metric in v0 claims to detect:

- semantically wrong but topologically clean shape;
- hidden-side correctness;
- category-specific plausible thickness;
- texture/material quality.

### 5.3 Spike/protrusion semantic thresholds

No post-hoc radial, edge-length or curvature threshold is included in v0.

The family may detect some spike artifacts when they create topology, boundary or tiny-fragment defects, but it does not claim general spike detection.

## 6. Frozen hard-risk aggregation

Define active reason categories:

1. `LOAD_OR_EMPTY`
2. `NONFINITE_VERTEX`
3. `ZERO_SCALE`
4. `ISOLATED_VERTEX` iff isolated_vertex_count > 0
5. `DEGENERATE_FACE` iff repeated_index_face_count > 0 or zero_area_face_count > 0
6. `DUPLICATE_FACE` iff duplicate_face_count > 0
7. `BOUNDARY_EDGE` iff boundary_edge_count > 0
8. `NONMANIFOLD_EDGE` iff nonmanifold_edge_count > 0
9. `WINDING_CONFLICT` iff winding_conflict_edge_count > 0
10. `ORPHAN_FRAGMENT` iff tiny_component_count > 0

The only primary development signal is:

`MSP_HARD_RISK = 1 iff at least one active reason category is true; else 0`.

Also record:

`reason_count = number of active reason categories`.

`reason_count` is diagnostic only and may not replace the binary primary signal after outcomes are seen.

No weights exist.

## 7. Label-free synthetic mechanism falsification

The implementation must pass these tests **before any spent mesh label is read**.

Pinned synthetic base:

`trimesh.creation.icosphere(subdivisions=3, radius=1.0)`

under `trimesh 4.0.5`.

Baseline requirements:

- no active hard-risk category;
- `MSP_HARD_RISK = 0`.

Create exactly these deterministic mutations in memory, each from a fresh untouched base:

### I1 — isolated vertex

Append vertex `(3,3,3)` with no face.

Expected:

- isolated_vertex_count increases;
- `ISOLATED_VERTEX = true`;
- hard risk = 1.

### I2 — repeated-index degenerate face

Append face `(0,0,1)`.

Expected:

- repeated_index_face_count increases;
- zero_area_face_count increases or remains non-decreasing;
- `DEGENERATE_FACE = true`;
- hard risk = 1.

### I3 — duplicate face

Append an exact copy of face index 0.

Expected:

- duplicate_face_count increases;
- `DUPLICATE_FACE = true`;
- hard risk = 1.

### I4 — boundary hole

Remove face index 0.

Expected:

- boundary_edge_count increases above baseline;
- `BOUNDARY_EDGE = true`;
- hard risk = 1.

### I5 — non-manifold edge

Find the lexicographically smallest undirected edge with baseline incidence exactly 2.

Append one new vertex at:

`edge_midpoint + 0.05 * D * normalize(edge_midpoint - bbox_center)`.

If the direction norm is <=1e-12, use fixed direction `(0,0,1)`.

Append a triangle using the chosen edge and new vertex, preserving the chosen edge direction from the lexicographically first incident face.

Expected:

- chosen edge incidence becomes 3;
- nonmanifold_edge_count increases;
- `NONMANIFOLD_EDGE = true`;
- hard risk = 1.

### I6 — winding conflict

Reverse vertex order of face index 0 only.

Expected:

- winding_conflict_edge_count increases above baseline;
- `WINDING_CONFLICT = true`;
- hard risk = 1.

### I7 — tiny orphan component

Let base bbox diagonal be `D`.

Append a closed tetrahedron centered at `bbox_max + (0.10D,0.10D,0.10D)` with edge scale `1e-3 * D`.

Expected:

- component_count increases by exactly 1;
- the new component satisfies both frozen tiny-component conditions;
- tiny_component_count increases;
- `ORPHAN_FRAGMENT = true`;
- hard risk = 1.

### Determinism

Run the complete baseline + I1..I7 suite twice.

After excluding elapsed-time fields, canonical JSON must be byte-identical between repeats.

Any failed injection falsifies the implementation and stops before pilot.

## 8. Exact 20-case feasibility pilot

Pilot identities:

- `022_windex_bottle` — all 10 D3-A2 cases;
- `030_fork` — all 10 D3-A2 cases.

Selection is frozen independently of MSP outcomes.

Pilot must:

- verify D1 audit and all 20 GLB hashes;
- load/measure with no labels or private mapping;
- run CPU only;
- record wall time and peak host RSS;
- run each case twice and require exact structural measurement equality.

Pilot PASS iff all are true:

1. 20/20 cases measured;
2. no scientific input hash mismatch;
3. repeat measurements exact for 20/20;
4. pilot elapsed <= 300 seconds;
5. linear full-200 estimate <= 1800 seconds;
6. peak host RSS <= 8 GiB;
7. GPU/XPU was not initialized;
8. label/mapping access = false.

Failure stops before full materialization.

## 9. Full 200-case materialization and score freeze

If pilot PASS:

1. measure exact100 D3-A2 meshes;
2. measure exact100 D3-A3 meshes;
3. checkpoint one immutable JSON per case;
4. build `msp_structural_plane.csv`;
5. freeze its SHA-256;
6. write `msp_score_freeze.json`;
7. **only after freeze** may spent labels/private mappings be read.

The frozen plane must include all exact raw measurements, reason categories, `reason_count`, and `MSP_HARD_RISK`.

No label appears in the frozen structural plane.

## 10. Spent development labels

After score freeze only:

### D3-A2

- diagnostic label artifact:
  `evidence/r2_10_d3_a2_assistant_review_diagnostic.csv`
- label-set SHA-256:
  `6f1faed4f9381b05b6a320d5b07622f5e779f8d70c4fbfdf9572e806aafdf72d`
- private mapping SHA-256:
  `ea85b0c00fc5741bb4d964d48e8f747c9100b5df65141dc214386d65ac49a320`

D3-A2 labels are development-only and historically contaminated; they cannot support confirmation.

### D3-A3

- labels:
  `evidence/r2_10/d3/a3/d3_a3_primary_review_labels.csv`
- canonical label-set SHA-256:
  `0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e`
- private mapping SHA-256:
  `b30c53d62c721e5bc5a8a657409b427a2341c1e28982bac29efc04dcf8dc9e9a`

D3-A3 is spent and cannot confirm MSP.

Utility collapse for this family is binary:

- reject = target positive;
- borderline + accept = nonreject.

Borderline is not treated as reject because MSP is scoped to **hard structural risk**, not generic abstention uncertainty.

## 11. Frozen development metrics

For pooled 200 and for each cohort separately report:

- total cases;
- reject/nonreject counts;
- risk/nonrisk counts;
- `P(reject)`;
- `P(reject | risk)`;
- `P(reject | no risk)`;
- precision lift:
  `P(reject | risk) - P(reject)`;
- risk rate among reject:
  `P(risk | reject)`;
- risk rate among nonreject:
  `P(risk | nonreject)`;
- risk-rate ratio:
  `P(risk|reject) / P(risk|nonreject)`;
  if denominator = 0 and numerator > 0, report `+INF`;
- accept flag rate:
  `P(risk | accept)`;
- Fisher exact one-sided p-value for reject enrichment, descriptive only.

No threshold is fitted.

## 12. Leave-one-object-out robustness

Cluster key:

`<cohort>::<object_id>`.

There are 20 spent object clusters.

For each leave-one-object-out fold, recompute pooled:

`precision_lift = P(reject | risk) - P(reject)`.

A fold is positive iff:

- at least one risk-positive case remains;
- at least one risk-negative case remains;
- precision_lift > 0.

Record positive-fold fraction.

No fold is used to alter the signal.

## 13. Mechanism-survival gate

`MSP-HARD-RISK-v0` survives spent development only if **all** are true:

### M1 — mechanism integrity

- synthetic baseline PASS;
- I1..I7 PASS;
- deterministic repeat PASS.

### M2 — runtime

- 20-case pilot PASS;
- full 200 measured;
- actual full 200 elapsed <= 1800 seconds;
- peak host RSS <= 8 GiB;
- no GPU/XPU initialization.

### M3 — signal non-degeneracy

Pooled:

`0.05 <= P(risk) <= 0.80`.

### M4 — reject enrichment

Pooled:

`P(reject | risk) - P(reject) >= 0.08`.

### M5 — risk-rate separation

Pooled:

`P(risk|reject) / P(risk|nonreject) >= 1.50`.

`+INF` satisfies this condition.

### M6 — accept safety

Pooled:

`P(risk | accept) <= 0.20`.

### M7 — cohort direction

For both D3-A2 and D3-A3:

`P(reject | risk) - P(reject) > 0`.

If a cohort has zero risk-positive cases, M7 FAILS for that cohort.

### M8 — object robustness

Positive leave-one-object-out precision-lift fraction:

`>= 0.75`.

## 14. Stop rule

If any M1..M8 gate fails:

- classify `MSP_MECHANISM_FALSIFIED`;
- do not remove or soften reason categories;
- do not tune tiny-component thresholds;
- do not exclude boundary edges;
- do not add self-intersection;
- do not search weights or risk scores;
- do not freeze MSP;
- do not open fresh validation.

Because D3-N2 theory already rejected/not-promoted the other two families, an MSP failure returns the program to North-Star product-strategy reassessment rather than another same-plane metric search.

## 15. Promotion rule if all gates PASS

If and only if M1..M8 PASS:

- classify `MSP_MECHANISM_SURVIVED`;
- MSP is eligible to be frozen in a later governance transition as:
  `MSP-HARD-RISK-v0`;
- its role remains **auxiliary hard structural-risk / abstention evidence**;
- it is not a publishability score;
- fresh non-holdout confirmation remains mandatory before product use.

The development macro itself must not freeze the candidate.

## 16. Current authorization

Authorized now:

**zero-science specification QA only**.

Not authorized:

- MSP implementation;
- mesh measurement on D3-A2/D3-A3;
- pilot;
- spent-label analysis;
- candidate freeze;
- fresh validation;
- threshold/product-risk work;
- holdout access.

`holdout100 = SEALED`.
