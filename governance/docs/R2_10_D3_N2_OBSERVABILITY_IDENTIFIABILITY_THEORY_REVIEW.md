# R2.10-D3-N2 — Observability / Identifiability Theory Review

Date: 2026-09-22

Status: **THEORY REVIEW COMPLETE — ONE FAMILY PROMOTED TO SPECIFICATION, IMPLEMENTATION STILL CLOSED**

Governance: **LEAN_RESEARCH_GOVERNANCE**

## 1. Origin

D3-N1 is formally closed `MECHANISM_FALSIFIED`.

Exact tracked D3-N1 result:

`evidence/r2_10/d3/n1/d3_n1_development_result.json`

Exact workstation SHA-256:

`39524c39a8c3335cbe992d68b2aa34989dae111d5b3bc8fa877f92630a110129`

The exact artifact shows that IRCA severely collapsed dynamic range: `F` has 3,584 ties among 6,126 eligible pooled pairs and 3,401 ties among 5,894 cross-object pairs. XFeat calibration is valid for 191/200 cases; DINO and SCPC are valid for 200/200. Every leave-one-object-out architecture fold fails.

D3-N2 therefore asks a prior question before another candidate is built:

> Which reviewer-relevant failures are actually observable from evidence available at decision time?

---

## 2. Evidence-source definitions

- **S — source-only:** one source RGB/alpha observation.
- **SR — source + deterministic self-renders:** source plus 26 neutral views rendered from the same reconstructed mesh.
- **M — mesh-intrinsic:** vertices/faces/topology/connected components and geometry derived directly from the reconstructed mesh.
- **E — reconstruction ensemble:** repeated reconstructions of the same source under a predeclared identity-preserving perturbation/seed intervention.
- **P — external 3D prior:** a frozen model/prior not trained on D3-A2/D3-A3 utility labels.
- **T — true additional observations / GT:** real additional views, depth, scans or ground-truth geometry.

Legend:

- **D** = directly detectable for the stated failure.
- **P** = partially observable / useful risk evidence, but not identifiable in general.
- **N** = not identifiable from that evidence alone.

---

## 3. Failure observability matrix

| Failure class | S | SR | M | E | P | T | Interpretation |
|---|---:|---:|---:|---:|---:|---:|---|
| Visible major-form mismatch | N | P | N | P | P | D | SR can compare visible projection to source but pose/occlusion ambiguity remains. |
| Missing visible component | N | P | N | P | P | D | Visible component may be detectable if source pose can be explained. |
| Extra visible component | N | P | P | P | P | D | Mesh topology can detect extra components, but not whether they are semantically wrong. |
| Hidden/back-side hallucination | N | N | P | P | P | D | Single source does not observe the hidden side. |
| Holes / protrusions / spikes | N | P | D/P | P | P | D | Gross mesh-intrinsic pathologies are directly measurable; semantic acceptability still context dependent. |
| Disconnected components | N | P | D | P | P | D | Connectivity is a direct mesh property. |
| Non-manifold / degenerate geometry | N | N | D | P | P | D | Topological/degenerate defects are directly measurable from mesh representation. |
| Self-intersection / overlapping surfaces | N | N | D/P | P | P | D | Directly testable with robust collision/intersection machinery; cost can be nontrivial. |
| Implausible thickness / depth | N | P | P | P | P | D | Mesh can expose extremes, but plausibility is object-dependent without another prior/observation. |
| Multi-view semantic/component inconsistency | N | N* | N | P | P | D | *Deterministic views from one mesh are mutually consistent by construction and are not independent evidence. |
| Texture/material mismatch | P | P/D | N | N | P | D | Relevant to appearance quality, but not an automatic reject under current reviewer rubric. |

Key identifiability conclusion:

**No source-only or deterministic-self-render method can identify hidden-side semantic correctness in general.**

That limitation is informational, not merely a metric-design failure.

---

## 4. Evidence-independence test

A future signal must state which kind of evidence it contributes.

### 4.1 Deterministic self-render comparisons

Self-renders are deterministic consequences of the candidate mesh.

Comparing those renders to one another does **not** create independent evidence that the mesh is correct. They can expose rendering/material instability, but not hidden semantic truth.

Source-vs-self-render comparisons contain one independent observation — the source — but only for source-visible geometry.

### 4.2 Mesh-intrinsic evidence

Mesh topology/geometry is not external evidence, but it is a **direct measurement of the artifact being certified**.

A non-manifold edge, degenerate face or disconnected fragment is not inferred from a proxy: it is a property of the deliverable mesh itself.

Therefore mesh-intrinsic structural pathology is admissible for hard structural-risk detection even though it cannot establish semantic correctness.

### 4.3 Reconstruction ensemble evidence

An ensemble contributes new algorithmic evidence only when the intervention produces genuinely different reconstruction hypotheses.

Exact deterministic reruns are not evidence.

Perturbation disagreement can indicate instability/ambiguity, but stability does not prove correctness.

### 4.4 External-prior evidence

A frozen learned prior injects information learned from external 3D/visual data.

This can help with hidden geometry plausibility, but learned reconstruction priors can also hallucinate dense geometric support. Reliability must therefore be qualified separately.

### 4.5 True multi-view / GT

True additional observations are the strongest independent evidence because they reduce the single-view ambiguity itself.

They are not currently available for the deploy-time Image2Asset setting.

---

## 5. Prior-art constraints

### MEt3R

Asim et al., *MEt3R: Measuring Multi-View Consistency in Generated Images*, arXiv:2501.06336.

MEt3R reconstructs/warps independently generated image pairs and compares aligned features. This supports the distinction between independent multi-view evidence and deterministic self-renders.

### MVGBench

Xie et al., *MVGBench: Comprehensive Benchmark for Multi-view Generation Models*, arXiv:2507.00006.

MVGBench separates geometry/texture consistency, image quality and semantics and introduces a 3D self-consistency metric using reconstructions from disjoint generated-view sets.

### Hallucinated support in learned 3D metrics

Paul et al., *Can These Views Be One Scene? Evaluating Multiview 3D Consistency when 3D Foundation Models Hallucinate*, arXiv:2605.18754.

The paper reports that DUSt3R-family/VGGT-style learned reconstruction backbones can produce dense cross-view support even for inconsistent inputs, repeated images or noise. This is a direct warning against treating a learned 3D prior as unquestioned ground truth.

### Structural mesh pathology

Ma et al., *An End-to-End Geometric Deficiency Elimination Algorithm for 3D Meshes*, arXiv:2003.06535, explicitly treats duplicate elements, degenerate faces, isolated vertices, self-intersection and inner faces as geometric deficiencies.

This supports the use of mesh-intrinsic defects as a distinct evidence family.

---

# 6. Candidate-family review

## Family 1 — Mesh structural pathology

### Information source

The reconstructed mesh itself:

- face/vertex validity;
- connected components;
- area distribution across components;
- duplicate/degenerate faces;
- isolated vertices;
- boundary/non-manifold edge incidence;
- optional self-intersection under a bounded runtime cap;
- robust local geometric outlier descriptors for spikes/protrusions.

No source-image feature model is required.

### Observable target failures

Strongest coverage:

- disconnected fragments;
- degenerate/duplicate geometry;
- non-manifold structure;
- holes/boundary pathology;
- some protrusions/spikes;
- some self-intersections.

Weak/no coverage:

- semantically wrong but topologically clean geometry;
- hidden-side shape that is plausible but wrong;
- texture/material mismatch.

### Independence assessment

**PASS with limitation.**

This is not external evidence, but it directly measures structural validity of the artifact rather than comparing deterministic consequences of the same mesh.

It has a clear observability advantage over IRCA/SCPC for hard structural pathologies.

### Commodity-hardware cost

Expected operations are predominantly O(V+F) graph/geometry scans plus connected-component analysis.

Self-intersection can be much more expensive and must be separately time-bounded.

Theory cost target:

- 20-case feasibility pilot: **<= 5 minutes**
- 200-case full spent-development scan: **<= 30 minutes**
- host RAM: **<= 8 GiB**
- GPU/XPU: **not required**

These are pre-execution bounds, not measured claims.

### Label-free falsification

Before labels:

- inject one deterministic disconnected tiny component;
- inject deterministic degenerate faces;
- create deterministic non-manifold edge duplication;
- create deterministic spike perturbation;
- verify that the corresponding pathology measurements change in the expected direction;
- verify no false change on an untouched copy.

This tests whether the detector measures its stated mechanism without using utility labels.

### Theory verdict

**SURVIVES THEORY REVIEW.**

But it can only be promoted as a **hard structural-risk/abstention signal**, not as a complete publishability score.

---

## Family 2 — Reconstruction stability / disagreement

### Information source

Repeated reconstructions of one source under predeclared identity-preserving perturbations or independent stochastic seeds.

### Observable target failures

Potentially useful for:

- ambiguous depth/hidden geometry;
- unstable component presence;
- hidden-side disagreement;
- reconstruction sensitivity.

Blind spot:

- a systematically wrong model can be stably wrong.

### Independence assessment

**PARTIAL PASS.**

Perturbation-induced hypothesis disagreement is additional algorithmic evidence if reconstructions are genuinely different. Exact reruns are not.

### Commodity-hardware cost

Historical D3-A3 M2:

- 100 reconstructions: ~2,886 s
- ~28.9 s/case

Linear extrapolation:

- one 200-case reconstruction pass: ~5,773 s ≈ **96 min**
- one extra perturbation pass therefore already exceeds the D3-N2 full-development target of 90 minutes;
- two or more perturbation hypotheses would require several hours.

No mechanism-specific label evidence is needed to reject this family on current cost.

### Theory verdict

**REJECTED FOR CURRENT WORKSTATION / CURRENT RECONSTRUCTION SUBSTRATE.**

It is scientifically interesting but violates the bounded cost contract before implementation.

It may be reconsidered only if a substantially faster reconstruction substrate exists independently of this outcome.

---

## Family 3 — External 3D plausibility prior

### Information source

A frozen pretrained geometry/depth/normal/3D prior trained outside D3-A2/D3-A3 labels.

### Observable target failures

Potential coverage:

- visible depth/form plausibility;
- category-independent surface plausibility;
- some hidden geometry plausibility.

### Independence assessment

**INFORMATIONALLY INDEPENDENT BUT RELIABILITY-UNQUALIFIED.**

A learned prior adds external information, but current literature shows such priors can hallucinate geometric support.

Selecting among external priors after seeing spent utility outcomes would also create a new model-selection search problem.

### Commodity-hardware cost

Unknown until a specific prior is selected and qualified.

A lightweight 2D depth/normal prior could plausibly satisfy runtime bounds, but it would still primarily observe the visible side.

A full 3D foundation model adds dependency/memory/runtime risk on Intel Arc and is not yet cost-qualified.

### Theory verdict

**NOT PROMOTED.**

Reason: evidence source is promising but reliability/model-selection and hardware qualification are unresolved. Opening implementation now would be a poorly bounded prior search.

---

# 7. D3-N2 decision

Exactly one family survives theory review:

**Family 1 — Mesh structural pathology.**

Promotion scope is deliberately narrow:

> detect hard mesh-structural risk that can justify abstain/reject, not predict complete human utility or semantic correctness.

This is an important scope correction. The next mechanism is not asked to solve what single-view evidence cannot identify.

---

# 8. Next bounded specification: D3-N2-P1

Implementation is **not yet authorized**.

The next specification must freeze, before code:

1. exact mesh input binding for D3-A2/D3-A3;
2. exact structural measurements;
3. exact normalization and hard-risk aggregation;
4. synthetic label-free pathology injections and expected responses;
5. a 20-case runtime/memory pilot;
6. a score-freeze-before-spent-label boundary;
7. a development gate focused on **reject-risk enrichment**, not ordinal accept ranking;
8. no semantic claim beyond the directly observable pathology family.

Candidate family name reserved but not frozen:

`MSP-HARD-RISK-v0`

No threshold, product-risk, fresh confirmation or holdout work is open.

`holdout100 = SEALED`.
