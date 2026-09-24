# Product North Star v1 — MVP Composition Comparison

Date: 2026-09-24  
Mode: PRODUCT_FIRST_LIGHTWEIGHT_GOVERNANCE  
Basis: A→E reuse audit; no fresh science, no holdout access, no new generator search.

## Fixed baseline

All compositions keep the same generator:

```text
C = preserved local TripoSR
```

The comparison therefore asks only how much additional product machinery should be placed around the existing generator.

## Composition M0 — C only

```text
2D image
  ↓
TripoSR
  ↓
raw GLB
  ↓
preview/export
```

### New code surface
Very low.

Required product work is mainly:
- thin arbitrary-input wrapper;
- output directory/manifest;
- GLB validation;
- preview/export orchestration.

### Model/dependency count
- TripoSR only.
- Existing XPU runtime/checkpoint.

### Runtime
Lowest of all compositions.
Historical D3-A3 reconstruction was approximately 28.9 s/case on the preserved workstation path.

### Reuse
Very high:
- TripoSR runtime/checkpoint;
- XPU worker;
- reconstruction adapter;
- GLB validation;
- prior generated artifacts.

### Geometry improvement
None beyond raw TripoSR.

### Main risk
MVP may technically work while preserving exactly the visible geometry defects that motivated the current discussion.

---

## Composition M1 — C + D

```text
2D image
  ↓
TripoSR
  ↓
raw GLB
  ↓
MSP structural inspection
  ↓
conservative Smart Mesh repair
  ↓
stabilized GLB
  ↓
preview/export
```

### New code surface
Low to medium.

New work:
- repair actuator;
- before/after mesh measurement;
- rollback;
- repair manifest.

### Model/dependency count
- TripoSR only.
- Trimesh/mesh tooling already present.
- No extra learned model required.

### Runtime
Low incremental cost relative to generation.
Most MSP operations are host-side mesh scans; no additional model inference is needed.

### Reuse
Very high:
- all of M0;
- MSP detector already implemented for isolated vertices, degenerates, duplicates, boundaries, non-manifold edges, winding conflicts and orphan fragments.

### Geometry improvement
Useful for:
- mesh cleanliness;
- structural validity;
- orphan fragments;
- simple topology defects.

Weak for:
- wrong major form;
- semantically wrong but topologically clean geometry;
- hidden-side hallucination.

### Main risk
Can make a wrong object cleaner without making it more correct.

---

## Composition M2 — C + D + E-lite

```text
2D image
  ↓
TripoSR
  ↓
RAW GLB
  ↓
D: conservative repair candidate
  ↓
REPAIRED GLB
  ↓
render RAW + REPAIRED
  ↓
E-lite relative critic
  ├─ MSP structural delta
  ├─ SCPC source-visible silhouette delta
  ├─ optional DINO relative evidence
  └─ optional XFeat relative evidence
  ↓
KEEP REPAIRED or REVERT RAW
  ↓
preview/export
```

### New code surface
Medium.

New work:
- everything in M1;
- two-candidate orchestration;
- relative comparison record;
- keep/revert controller.

No autonomous repair loop is included.

### Model/dependency count
Required:
- TripoSR;
- Blender/neutral renderer;
- MSP.

Optional observers:
- DINO;
- XFeat.

The MVP controller must still function if DINO/XFeat are disabled.

### Runtime
Medium.
The principal extra cost is rendering two candidates, not model training.
DINO/XFeat add inference cost only if enabled.

### Reuse
Very high:
- all of M1;
- 26-view neutral renderer;
- SCPC;
- DINO;
- XFeat;
- prior same-object diagnostic evidence.

### Geometry improvement
Higher practical potential than M1 because the system can:
- attempt structural cleanup;
- measure whether repair introduced new structural defects;
- check whether source-visible shape was damaged;
- revert a harmful repair.

Historical evidence is especially relevant here:

```text
joint same-object concordance = 0.744186
joint cross-object concordance = 0.339639

XFeat same-object  = 0.802326
XFeat cross-object = 0.371023
```

This does not make DINO/XFeat a universal quality gate. It makes them plausible optional evidence for a same-source RAW-vs-REPAIRED decision.

### Main risk
Render/critic orchestration increases latency and implementation surface.
A relative critic can still prefer the less-bad candidate when both are poor.

---

## Composition M3 — A-lite + C + D + E-lite

```text
user image
  ↓
A-lite
  ├─ preserve original RGB
  ├─ foreground extraction
  ├─ canonical crop
  └─ silhouette/boundary evidence
  ↓
TripoSR
  ↓
D repair
  ↓
E-lite RAW-vs-REPAIRED selection
  ↓
usable GLB
```

### New code surface
Medium to high.

Compared with M2, new work is concentrated in:
- arbitrary-user-image foreground extraction;
- segmentation/background-removal dependency or implementation;
- canonicalization for uncontrolled inputs.

This is deliberately **not** full multi-model “thầy bói xem voi” consensus.

### Model/dependency count
At minimum:
- TripoSR;
- foreground segmentation/background-removal mechanism;
- Blender/MSP;
- optional DINO/XFeat.

### Runtime
Medium to high.
Adds one perception/preparation pass before generation.

### Reuse
Moderate to high:
- existing mask/RGBA/canonicalization utilities are reusable;
- the missing part is obtaining a reliable mask from an arbitrary user image.

### Geometry improvement
Potentially improves robustness of generation by presenting a cleaner foreground and gives D/E better source-visible geometry evidence.

It does not yet provide:
- multi-model consensus;
- semantic arbiter;
- depth/normal consensus;
- scaffold-conditioned generation.

### Main risk
Input preprocessing becomes a new source of failure: a bad foreground mask can damage the generator before geometry stabilization has a chance to help.

---

# Direct comparison

| Criterion | M0: C | M1: C+D | M2: C+D+E-lite | M3: A-lite+C+D+E-lite |
|---|---|---|---|---|
| New code surface | Very low | Low–Medium | Medium | Medium–High |
| New learned model dependency | None | None | None required; DINO/XFeat optional | Foreground model/mechanism likely needed |
| Local runtime | Lowest | Low | Medium | Medium–High |
| Prior implementation reuse | Very high | Very high | **Very high** | High |
| Repair harmful-change protection | None | Rollback by structural checks only | **Yes, relative RAW-vs-REPAIRED selection** | Yes |
| Can improve structural mesh defects | No | **Yes** | **Yes** | **Yes** |
| Can protect source-visible form | No | Weak | **Moderate** | **Moderate–High if mask is good** |
| Addresses wrong semantic/global shape | No | No | Limited | Limited |
| External/cloud dependency | None | None | None | None if foreground runs locally |
| MVP expansion risk | Lowest | Low | **Moderate** | Higher |
| Uses failed phase-old work productively | Minimal | MSP only | **MSP + renderer + SCPC + DINO/XFeat** | Same as M2 + mask pipeline |

## Composition decision

### Selected MVP architecture: **M2 — C + D + E-lite**

Reasoning:

1. **M0 is too weak**: it proves packaging, not geometry stabilization.
2. **M1 is cheap but blind to repair damage**: it can clean topology while degrading visible shape.
3. **M2 adds the smallest meaningful safety loop**: generate → conservative repair → compare the same source/candidate pair → keep or revert.
4. **M2 reuses the largest amount of prior work without reviving the failed global-gate framing**.
5. **M3 is useful later for uncontrolled user inputs**, but foreground extraction should not be allowed to become the next blocker before the core generate/stabilize/select loop is shown to work.

The selection is a product/MVP decision, not a scientific superiority claim.

## MVP architecture lock

```text
SOURCE IMAGE
    ↓
C: preserved local TripoSR
    ↓
RAW GLB
    ↓
D: Smart Mesh Lite
   detect → conservative repair candidate → remeasure
    ↓
RAW + REPAIRED
    ↓
E-lite:
   structural delta
   + source-visible silhouette delta
   + optional DINO/XFeat relative evidence
    ↓
KEEP REPAIRED / REVERT RAW
    ↓
FINAL GLB + PREVIEW + EXPORT
```

## Explicitly deferred

Not part of MVP implementation:

- full multi-model consensus / “thầy bói xem voi”;
- semantic arbiter;
- depth/normal ensemble;
- scaffold-conditioned TripoSR;
- coarse-to-fine generator modification;
- autonomous multi-iteration repair loop;
- new generator benchmark;
- training/retraining;
- holdout100.

These remain upgrade paths if M2 cannot produce a useful MVP.

## Next implementation boundary

Implement only:

1. thin product wrapper around preserved TripoSR;
2. conservative D repair actuator using the existing MSP vocabulary;
3. one repair candidate per raw mesh;
4. RAW + REPAIRED neutral rendering;
5. E-lite relative keep/revert record;
6. final GLB + preview/export + absolute output paths.

No new scientific gate is required before this product implementation.

## MVP execution policy — small-sample product smoke

For MVP implementation, scientific execution controls are intentionally relaxed.

Default validation set:

- **3–5 representative images** are sufficient for each implementation milestone;
- prefer already-spent/reusable cases first;
- add one or two arbitrary new user-style inputs only when needed to prove the product entrypoint;
- do not open exact20 or holdout100 merely to validate engineering progress.

Generation policy:

- **reuse first** when an equivalent TripoSR artifact already exists;
- generate a fresh asset only when the product path itself must be exercised or the required artifact does not exist;
- rerunning a failed engineering attempt is allowed after fixing the bug; it does not require scientific retry adjudication;
- no one-shot attempt rule, preregistration, blinded review, or confirmatory statistics for normal MVP iteration.

MVP questions are practical:

```text
Does the pipeline run?
Does repair remove an actual defect?
Did repair damage visible shape?
Does keep/revert choose a usable result?
Can the user preview/export the final GLB?
```

A larger/frozen benchmark is deferred until the MVP is usable enough that a product decision genuinely depends on it.
