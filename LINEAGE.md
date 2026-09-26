# Image2Asset — Result Lineage

> Purpose: concise, result-only history of what Image2Asset has learned, proven, ruled out, and deferred.
>
> This file intentionally excludes implementation incidents, CI failures, environment problems, retries, compatibility fixes, harness repairs, and other engineering noise. Those remain in detailed governance/evidence records.
>
> North Star: 2D image -> usable 3D asset -> trustworthy keep/retry/abstain -> practical product path on commodity hardware.

---

## R1 — Real reconstruction baseline

### TripoSR CPU integration

Result: PASS

- 3/3 smoke cases completed.
- Structural completion passed.
- Median model runtime ~38.1 s.
- Median total runtime ~44.7 s.

### Controlled24

Result: COMPLETE

- 24/24 controlled cases completed.
- Median ICP-aligned Chamfer ~0.0893.
- p90 Chamfer ~0.1404.
- Median F@0.10 ~0.7052.

No production-quality threshold was claimed from this set.

### Preprocessing hypothesis

Result: NO SYSTEMATIC UPLIFT

Alternative preprocessing improved some classes and regressed others. Preprocessing mismatch was not supported as the principal explanation for hard-surface quality failures.

### Intel Arc XPU

Result: PASS

- 3/3 paired smoke passed.
- Structural/practical geometry parity passed.
- Median model speedup ~3.19x.
- Median total speedup ~2.70x.

Outcome: local TripoSR on Intel Arc became a viable execution baseline.

---

## R2 — Real-data quality calibration

### Real staging

Result: COMPLETE

- 500 staged YCB cases.
- 300 calibration.
- 100 validation.
- 100 sealed holdout.
- Split by object identity.

### Calibration reliability

Result: 396/400 original completion; 400/400 metric matrix after bounded replay.

The four missing calibration cases were later recovered, while the original 396/400 reliability result remained historically preserved.

### Human utility evidence

Result: 120 reviewed cases

- ACCEPT: 31
- BORDERLINE: 17
- REJECT: 72

This became the development-visible utility evidence for the following quality-gate studies.

---

## R2.1-A — Global silhouette family

### Canonical silhouette

Result: INCONCLUSIVE

Adding global silhouette information did not improve the baseline quality model reliably.

### Multi-view silhouette follow-up

Result: FAIL / FAMILY CLOSED

- Silhouette-only validation AUC: 0.5000.
- Combined model remained below the baseline on the main generalization measures.

Decision: do not promote global silhouette features as the production quality gate.

---

## R2.1-B — Visible part/topology family

Result: INCONCLUSIVE / NOT PROMOTED

Key observation:

- combined topology + baseline improved validation reject recall;
- but object-level generalization and balanced accuracy regressed materially.

Decision: visible part/topology features were not promoted as a standalone production quality gate.

---

## R2.1 strategy review

Result: BASELINE M0 RECLASSIFIED AS OFFLINE ORACLE

The apparent strong validation result was shown to be substantially influenced by object/morphology composition.

M0 depends on ground-truth mesh metrics:

- Chamfer;
- surface p95;
- F-score.

A production user does not provide a ground-truth mesh.

Decision:

- M0 remains useful for offline research/diagnostics.
- M0 is not a deployable production gate.
- production evaluation must emphasize object-group generalization and production-observable signals.

---

## R2.2 — Quality-gate target redesign

Result: COMPLETE

The product target changed from forced binary classification to:

    PUBLISH
    ABSTAIN / REVIEW / RETRY
    REJECT

The redesigned evaluator uses object-group generalization as the primary selection plane.

Fresh confirmation was redesigned around unseen object identities rather than repeated views of a small identity set.

holdout100 remained sealed.

---

## R2.3 — Evaluation qualification

### Oracle qualification

Result: PASS

Object-balanced oracle performance:

- ACCEPT boundary AUC: 0.6898, CI95 [0.5279, 0.8284]
- REJECT boundary AUC: 0.6665, CI95 [0.5222, 0.7895]
- ordinal concordance: 0.6552, CI95 [0.5205, 0.7624]

The redesigned evaluator was therefore capable of detecting real signal.

### Legacy observable diagnostics

Result: FAIL / NOT PROMOTED

Existing observable fidelity, silhouette, color and edge diagnostics did not satisfy the redesigned generalization gate.

### Confirmation power

Result: 100 fresh cases judged insufficient for the proposed product-risk policy.

Prospective confirmation size increased to 200 cases / 20 new identities for that research track.

---

## R2.4-A — PO-META-v0

Result: FAIL_GROUP_DISCRIMINATION_GATE

Runtime, file size, triangle count and legacy observable metadata were not sufficient to support the required reject-side generalization.

Decision: cheap metadata alone is insufficient; genuinely new production-observable information is required.

---

## R2.4-B — PO-DINO-MVC-v1

Result: FAIL_GROUP_DISCRIMINATION_GATE

Final object-balanced metrics:

- ACCEPT AUC: 0.6441, CI95 [0.5306, 0.7555] — pass side
- REJECT AUC: 0.5274, CI95 [0.3906, 0.6412] — fail
- ordinal concordance: 0.5313, CI95 [0.4018, 0.6301] — fail

Failure decomposition showed:

- ACCEPT separation was materially stronger than BORDERLINE/REJECT separation;
- object/morphology variance was much larger than review-label variance;
- BORDERLINE and REJECT largely collapsed under the tested scalar.

Decision: close PO-DINO-MVC-v1; do not tune the same candidate on the same labels.

---

## R2.4-B-FMD — DINO failure-mode diagnostics

### Representation / summary sufficiency

Result: H-FM1 SUPPORTED

No tested summary of the frozen DINO view scores established adequate reject/ordinal discrimination.

### Max-view opportunism

Result: H-FM2 NOT SUPPORTED

Replacing max with median/lower-tail aggregation did not rescue the candidate.

### Object/morphology confound

Result: H-FM3 NOT SUPPORTED under the preregistered mechanism test

Object identity remained a strong descriptive factor, but the exact mechanistic condition was not satisfied.

Decision: the limitation was deeper than the choice of scalar aggregator.

---

## R2.5-A-SCD — Spatial correspondence diagnostic

Result: H-SCD1 NOT SUPPORTED

Spatial information distinct from the unordered DINO similarity scalar was successfully measured, but it did not establish the required reject/ordinal utility discrimination.

- ACCEPT OB-AUC: 0.5376, CI95 [0.4076, 0.6595]
- REJECT OB-AUC: 0.5039, CI95 [0.4065, 0.5986]
- ordinal concordance: 0.5127, CI95 [0.4200, 0.5991]

Decision: close the immediate DINO patch-correspondence rescue family and move to a different representation family.

---

## R2.6 — Representation-family selection

Result: XFeat selected for label-free feasibility.

Alternatives reviewed included LightGlue, RoMa/Tiny RoMa, MASt3R and VGGT.

### XFeat XF0

Result: FEASIBLE_FOR_CANDIDATE_DESIGN

- 120/120 cases mechanically matchable.
- 3,120 source/render pairs.
- No utility labels used for selection.

Outcome: XFeat became the next structural specialist candidate.

---

## R2.7-A — PO-XFEAT-MVC-v1

Result: PASS_GROUP_DISCRIMINATION_GATE

Lower confidence bounds:

- ACCEPT: 0.5273
- REJECT: 0.5049
- ordinal: 0.5079

This was the first production-observable specialist candidate in this chain to pass the frozen group-discrimination gate.

---

## R2.8 — DINO/XFeat relationship

### Complementarity matrix

Result: MULTI_TARGET_COMPLEMENTARITY SUPPORTED

Oracle-gain lower confidence bounds:

- ACCEPT: +0.1159
- REJECT: +0.0990
- ordinal: +0.1038

Other observations:

- Spearman correlation ~0.271.
- Best-view agreement ~5%.

Interpretation: DINO and XFeat contained meaningfully different evidence.

### Simple margin gate

Result: NOT QUALIFIED

A label-free margin-based router did not reliably realize the observed complementarity.

Decision: complementarity exists, but the tested simple gating rule was not sufficient.

---

## R2.9 — Product-risk qualification of XFeat candidate

Product-risk budget:

- publish error <= 5%
- reject error <= 10%
- coverage >= 50%

### Operating-point qualification

Result: FAIL

No operating point satisfied the complete product-risk policy.

### Failure decomposition

Result: PUBLISH_SIDE_STRUCTURAL_BLOCKER

- 0/7,140 threshold pairs met publish error <= 5%.
- Best publish error observed: 60%.
- Reject side could reach 0%.

Decision: PO-XFEAT-MVC-v1 remained scientifically useful as a discriminator but was closed for direct product-risk qualification.

---

## R2.10 — Prospective DINO + XFeat composition

A new candidate was defined prospectively:

    DINO rank
    XFeat rank
       ↓
    joint = min(DINO_rank, XFeat_rank)

Fresh development data was isolated from previously spent identities.

### Fresh development substrate

Result: COMPLETE

- clean 10-identity cohort;
- 10 views per identity;
- 100 fresh cases;
- exact fresh RGBA source set materialized;
- holdout100 remained sealed.

### Fresh reconstruction

Result: 100/100 PASS

- 100/100 fresh cases reconstructed with historical TripoSR.
- Canonical reconstruction corpus established.

### Fresh neutral render corpus

Result: COMPLETE

- 100 cases × 26 neutral views = 2,600 renders.

### Fresh DINO specialist plane

Result: PASS / MATERIALIZED

- 100 fresh raw DINO scores.

### Fresh XFeat specialist plane

Result: PASS / MATERIALIZED

- 100 cases × 26 views = 2,600 pair rows.
- Low-match cases remained in the cohort rather than being censored.

### Frozen normalization

Result: PASS

Independent DINO and XFeat rank planes were produced from the frozen historical ECDF reference.

### Conjunctive composition

Result: PASS / MATERIALIZED

- 100 joint scores.
- bottleneck specialist counts: DINO 92, XFeat 7, BOTH 1.

The fresh joint score plane was created without labels.

---

## R2.10-D3 — Fresh utility review program

A prospective three-state review protocol was established:

    ACCEPT
    BORDERLINE
    REJECT

A first fresh review cohort became unusable for confirmatory inference after cross-review exposure.

Scientific result: no reconstruction-quality conclusion was drawn from that review stream.

A new independent fresh cohort was therefore selected for the next review program.

holdout100 remained sealed.

---

## R2.10-D3-A3 — New fresh cohort

Result: fresh 10-identity / 100-case cohort established.

Selected identities:

- large clamp
- extra-large clamp
- softball
- baseball
- tennis ball
- racquetball
- golf ball
- chain
- foam brick
- dice

Subsequent fresh-data stages established:

- 100-case RGBA source corpus;
- 100/100 TripoSR reconstruction completion;
- preserved holdout100.

The deeper confirmatory quality-gate program remained separate from the later product-first MVP track.

---

## R2.10-D3-B2 — Representation complementarity branch

Result: REPRESENTATION_COMPLEMENTARITY_NOT_SUPPORTED

The frozen D3-B2 evaluation produced no surviving representation-complementarity candidate.

Post-closure review preserved the negative result while classifying mechanism attribution as ambiguous.

Decision:

- stop/deprioritize the current CSP-14 fusion family;
- do not treat the result as a universal rejection of representation fusion;
- no fresh holdout opening.

---

# Product North Star v1

The program deliberately shifted from repeatedly extending the scientific quality-gate chain to a product-first question:

> Can the currently available free/local components already form a useful end-to-end Image2Asset MVP?

Operating mode: PRODUCT_FIRST_LIGHTWEIGHT_GOVERNANCE.

---

## Product baseline selection

Result: historical local TripoSR selected as Product v0 baseline.

Reason for selection:

- already proven locally;
- runs on Intel Arc XPU;
- no paid API dependency;
- 100/100 reconstruction evidence already existed;
- sufficient to build the product path before reopening generator search.

This was a product baseline decision, not a claim that TripoSR is the best available generator.

---

## Product architecture selection

Selected MVP architecture:

    C + D + E-lite

    C      = local TripoSR generator
    D      = transactional Smart Mesh Lite
    E-lite = relative RAW-vs-REPAIRED critic

Deferred from MVP:

- full multi-model consensus;
- semantic arbiter;
- scaffold-conditioned generation;
- autonomous repair loop;
- new generator search;
- confirmatory holdout evaluation.

---

## Smart Mesh v0.1 bounded smoke

Result: PASS FOR MVP FEASIBILITY

Three cases:

- 3/3 pipeline success.
- 1 KEEP_REPAIRED.
- 2 KEEP_RAW_NOOP.
- 0 REVERT_RAW.

Observed product behavior:

    safe useful repair     -> keep
    repair harms topology  -> rollback that operation
    nothing useful to fix  -> keep raw

Outcome: transactional repair/rollback behavior was validated sufficiently to continue product integration.

---

## Fresh local product entrypoint

Pipeline:

    transparent PNG
      -> local TripoSR / Intel Arc XPU
      -> RAW GLB
      -> transactional Smart Mesh
      -> E-lite selection
      -> FINAL GLB + previews + manifest

### Initial fresh 3-case run

Result: PASS FOR END-TO-END PRODUCT FEASIBILITY

- 3/3 success.
- 3 fresh generations.
- 2 KEEP_REPAIRED.
- 1 KEEP_RAW_NOOP.
- 0 REVERT_RAW.
- total wall time ~553 s.
- raw generation time total ~133 s.

Outcome: Image2Asset had a real local fresh-image-to-final-GLB product path.

---

## Boxer / character challenge

A full-body boxer was intentionally added as a harder, non-blocking challenge.

Result: PIPELINE PASS / VISUAL CHARACTER FIDELITY WEAK

- fresh TripoSR generation succeeded;
- transactional Smart Mesh removed safe tiny components;
- unsafe topology-changing repair was rejected;
- final decision: KEEP_REPAIRED.

Visual review showed:

- human mass/pose remained recognizable at coarse level;
- anatomy, articulation, occluded regions and fine character geometry were substantially weaker than professional commercial reference output.

Decision: character reconstruction is a capability boundary/backlog item, not an MVP blocker.

---

## Product Usability Envelope v0.1

Ten cases were used to map the practical MVP envelope.

Core envelope:

- Windex bottle — compound hard surface
- foam brick — simple hard surface
- fork — thin structure
- padlock — hole/cavity
- adjustable wrench — open tool geometry
- large clamp — thin/open tool geometry
- chain — linked thin structure

Non-blocking character challenge:

- boxer
- cat lady
- lady

### Execution result

Result: 10/10 PIPELINE SUCCESS

- KEEP_REPAIRED: 7
- KEEP_RAW_NOOP: 3
- REVERT_RAW: 0
- holdout100: SEALED

This established the execution envelope, not universal visual usability.

---

## Manual Visual UAT v0.1

Result: COMPLETE / ADVISORY

Overall:

- USABLE: 1
- USABLE_WITH_MINOR_DEFECTS: 2
- NOT_USABLE: 7

Core envelope:

- usable or minor defects: 3/7
- not usable: 4/7

Character challenge:

- not usable: 3/3
- explicitly non-blocking for the MVP

Smart Mesh visual observation:

- HELPED: 0
- NEUTRAL: 7
- HARMED: 0
- NOT_APPLICABLE: 3

Interpretation:

1. the end-to-end product path is operational;
2. visual reconstruction quality is still uneven across geometry families;
3. no reviewed case showed visible degradation caused by Smart Mesh;
4. this UAT is backlog evidence, not a hard gate for MVP progression.

---

# Current Product Conclusion

Image2Asset v0.1 has crossed the feasibility boundary:

    2D image
      -> local generation
      -> structural inspection
      -> conservative repair / rollback
      -> relative selection
      -> final GLB
      -> multi-view previews

What is established:

- local single-image 3D generation works;
- Intel Arc XPU execution works;
- the fresh product path works end to end;
- transactional Smart Mesh does not blindly commit destructive repairs;
- final GLB + preview packaging works;
- product usability can now be evaluated on real outputs.

What is not established:

- universal visual usability;
- production-grade character reconstruction;
- reliable thin/linked structure reconstruction;
- reliable hole/cavity preservation;
- production-grade publish/reject automation;
- superiority over commercial 3D SaaS.

---

# Backlog — Non-blocking unless explicitly promoted later

## B1 — Character anatomy / articulation

Evidence: Boxer, Cat Lady, Lady.

Observed boundary:

- coarse human mass may survive;
- anatomy, articulation, pose fidelity and occluded geometry are not yet reliable.

Potential future directions:

- character-capable generator endpoint;
- multi-view conditioning;
- specialized routing;
- generator comparison.

## B2 — Thin / linked structures

Evidence: Fork, Chain, Large Clamp.

Observed boundary:

- fork structure can fragment;
- chain links can fuse;
- clamp remains recognizable but thin/open details soften.

Potential future directions:

- thin-structure-aware generator selection;
- specialized verification;
- alternate reconstruction endpoint.

## B3 — Hole / cavity preservation

Evidence: Padlock.

Observed boundary: cavity/shackle/body relationships may collapse.

Potential future directions:

- cavity-aware verification;
- alternate generator route for hole-sensitive objects.

## B4 — Compound/global shape robustness

Evidence: Windex bottle.

Observed boundary: compound silhouettes and small attached structures may distort or separate.

Potential future directions:

- generator-side global-shape improvement;
- better source-view handling;
- route difficult compound objects differently.

## B5 — Open tool geometry refinement

Evidence: Adjustable Wrench, Large Clamp.

Observed boundary:

- recognizable overall geometry can survive;
- jaws/heads/handles may remain soft or asymmetric.

Priority: refinement, not current MVP blocker.

## B6 — Character-like generator capability

Commercial-reference comparison indicates a large quality gap on articulated human assets.

This is tracked as a later capability program, not as a reason to abandon the current free/local MVP.

## B7 — Production quality routing / verification

Earlier research established:

- DINO and XFeat can contain complementary information;
- XFeat passed group discrimination;
- simple margin routing did not qualify;
- XFeat alone failed the strict product-risk operating-point requirement;
- the tested prospective DINO+XFeat representation-composition family did not produce a surviving quality-gate candidate.

Future work may revisit routing/verification only with a new, independently justified design.

## B8 — Product hardening

Continue independently of the research backlog:

- single-image user flow;
- opaque-background removal/input preparation;
- interactive 3D viewer / turntable;
- export packaging;
- runtime/latency reduction;
- defect telemetry;
- routing hooks for future multiple-generator architecture.

---

# Current status

    PRODUCT FEASIBILITY             PASS
    LOCAL END-TO-END PATH           PASS
    EXECUTION ENVELOPE              10/10 PASS
    VISUAL USABILITY                MIXED / BACKLOG RECORDED
    CHARACTER CAPABILITY            WEAK / NON-BLOCKING
    SMART MESH SAFETY BEHAVIOR      PASS AT MVP SCALE
    SMART MESH VISIBLE UPLIFT       NOT YET DEMONSTRATED
    MVP PROGRESSION                 CONTINUE
    HOLDOUT100                      SEALED

---

## Lineage rule from this point

Future updates to this file should contain only:

1. question / stage
2. observed result
3. PASS / FAIL / INCONCLUSIVE / COMPLETE
4. scientific or product consequence
5. new backlog item, if any

Do not record here:

- CI failures;
- environment failures;
- dependency installation;
- PowerShell/Python compatibility issues;
- path problems;
- test-fixture repairs;
- implementation bugs/fixes;
- retry mechanics;
- harness-only incidents.

Those belong in detailed evidence/governance records, not in the result lineage.

---

## 2026-09-25 — A-lite opaque-input preparation

Result: PASS FOR MVP PRODUCT HARDENING

One ordinary opaque PNG was processed through the complete product path.

Observed:

- background removal applied: 1/1;
- background-removal backend: rembg 2.0.85;
- model: birefnet-general-lite;
- prepared foreground alpha was valid;
- foreground nonzero-alpha fraction: 0.4104;
- user visual inspection judged the prepared transparent image very good;
- local TripoSR generation completed;
- transactional Smart Mesh selected KEEP_REPAIRED;
- final GLB was produced successfully;
- full case status: SUCCESS;
- holdout100 remained SEALED.

Timing observation:

- background removal: ~47.3 s;
- TripoSR generation: ~100.1 s;
- complete end-to-end case: ~354.4 s.

Product consequence:

- transparent-background PNG is no longer a mandatory user prerequisite;
- ordinary opaque PNG/JPG/JPEG input now has a local preparation path into the existing C + D + E-lite MVP;
- A-lite is accepted as part of the MVP product path;
- latency remains a later optimization item, not a blocker for continuing MVP development.

Current product flow:

    ordinary image
      -> A-lite foreground preparation
      -> local TripoSR
      -> transactional Smart Mesh
      -> E-lite selection
      -> final GLB + previews

MVP progression: CONTINUE.

---

## 2026-09-25 — Interactive local MVP shell

Result: PRODUCT UI/UX BASELINE ACCEPTED

Observed:

- real browser flow rendered the final GLB;
- prepared foreground and neutral previews were visible;
- final selection was visible to the user;
- GLB export action was present;
- project owner judged the current UI/UX sufficient for MVP.

Product consequence:

- UI/UX is no longer the active hardening priority;
- further interface work is deferred unless a real product defect appears;
- active work returns to reconstruction-quality backlog B2-B5.

MVP progression: CONTINUE.

---

## 2026-09-25 — QH1 Stable Fast 3D zero-generation feasibility preflight

Question / stage:

Can Stable Fast 3D proceed as the first free/local alternate generator into a bounded exact-six CPU quality smoke without touching holdout100 or regenerating the TripoSR incumbent?

Observed result:

- zero-generation preflight verdict: QH1_SF3D_PREFLIGHT_PASS;
- 24/24 blocking checks passed; 0 blocking failures;
- exact six source inputs were present and SHA256-locked;
- official SF3D source was pinned at ff21fc491b4dc5314bf6734c7c0dabd86b5f5bb2;
- model provenance was locked at f0c9a8ffd62cb1bbc8a7a53c9f87a0be1b6be778;
- authenticated checkpoint HEAD access was established without downloading the checkpoint during preflight;
- CPU/Windows, GLB export, license, RAM/disk and runtime-isolation prerequisites passed;
- no model inference or mesh generation occurred;
- holdout100 remained SEALED.

Result: PASS

Product consequence:

- SF3D is authorized to enter the exact-six local CPU product-quality smoke;
- TripoSR remains reuse-only incumbent;
- no XPU adaptation is justified before visible CPU quality uplift;
- QH2 character capability, QH3 routing and QH4 runtime optimization remain closed until QH1 is adjudicated.



---

## 2026-09-26 — QH1 Stable Fast 3D exact-six final review

Question / stage:

Does the locked SF3D CPU endpoint visibly improve the exact four failing-core cases versus reuse-only TripoSR while preserving the two controls?

Observed result:

- exact-six generation completed: 6/6;
- GLB reload completed: 6/6;
- review package completed;
- matched-view manual review found **0/4 clear failing-core improvements**;
- Windex Bottle remained NOT_USABLE with severe global/depth collapse;
- Fork remained NOT_USABLE with thin-structure collapse;
- Padlock remained NOT_USABLE and regressed in cavity/shackle structure;
- Chain remained NOT_USABLE and regressed in linked structure;
- Adjustable Wrench control regressed from USABLE_WITH_MINOR_DEFECTS to NOT_USABLE;
- Foam Brick remained usable enough but showed no clear uplift;
- Holdout100 remained SEALED.

Result: **EXECUTION PASS / QUALITY FAIL**

Scientific / product consequence:

- the locked SF3D endpoint is **NOT PROMOTED**;
- the SF3D candidate branch is formally closed;
- no same-candidate tuning/rescue is authorized without a new mechanism-level reason;
- QH1 remains open for a mechanism-distinct next candidate;
- QH2/QH3/QH4 remain closed.

---

## 2026-09-26 — QH1 next-candidate selection review

Question / stage:

After SF3D quality failure, is Hunyuan3D-2 / Hunyuan3D-2mini sufficiently different in mechanism and locally plausible to justify another bounded preflight?

Observed result:

- official Hunyuan3D-2mini shape path uses a configured DINOv2 conditioner, Hunyuan3D DiT, iterative flow matching, ShapeVAE decoding and volume/surface extraction;
- this is materially different from the already-tested direct reconstruction endpoints;
- the base mini model is selected ahead of the full model and distilled Fast/Turbo variants for the first boundary test;
- reviewed source exposes device/dtype routing and CPU/MPS-aware mesh-extraction handling;
- upstream examples remain CUDA/fp16-first, so Windows CPU feasibility and runtime cost are not yet proven;
- exact base mini safetensors is ~3.82 GB, permitting bounded exact-file acquisition rather than downloading the full model repository;
- Holdout100 remained SEALED and no model was downloaded or executed in this selection review.

Result: **PASS FOR PREFLIGHT / LOCAL FEASIBILITY CONDITIONAL**

Scientific / product consequence:

- select **Hunyuan3D-2mini base** as the next QH1 candidate;
- authorize zero-generation local preflight only;
- exact-six generation remains unauthorized;
- kill at preflight if CPU/Windows/runtime-capacity viability fails;
- no XPU adaptation before CPU feasibility and quality evidence.
