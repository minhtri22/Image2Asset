# Product NS v1 — MVP M2 Implementation v0

Date: 2026-09-24

Status: IMPLEMENTED / WORKSTATION SMOKE PENDING

## Scope

Implements the selected MVP composition:

\`\`\`text
C: preserved local TripoSR
  -> D: Smart Mesh Lite
  -> E-lite: RAW vs REPAIRED relative keep/revert
  -> final GLB + preview
\`\`\`

The first smoke uses the existing three spent/reusable cases:

- 022_windex_bottle__v00
- 051_large_clamp__v00
- 062_dice__v00

No fresh generation is required for this first implementation check.

## D — conservative repair actuator

v0 intentionally modifies only low-risk structural defects:

- repeated-index faces;
- zero-area faces;
- duplicate faces;
- clearly tiny orphan components using the inherited MSP thresholds;
- unreferenced vertices created or exposed by those removals.

v0 deliberately does **not**:

- fill holes;
- smooth;
- remesh;
- simplify;
- repair non-manifold regions aggressively;
- infer semantic geometry;
- alter the generator.

If the mesh is unsafe to mutate, the repair candidate is skipped and the product reverts to RAW.

## E-lite — relative critic

Required evidence:

1. inherited MSP structural measurements;
2. inherited SCPC source-visible silhouette comparison.

The controller compares the RAW and REPAIRED candidate for the same source image.

A repair is kept only when:

- at least one targeted structural defect improves;
- it introduces no new MSP reason;
- protected boundary/non-manifold/winding counts do not worsen;
- source-visible SCPC best-view score drops by no more than 0.03.

The 0.03 allowance is an MVP product heuristic, not a scientific threshold claim.

DINO/XFeat remain optional and are not enabled in v0. Their prior same-object evidence motivated this relative-comparison architecture, but MVP v0 does not need their runtime cost yet.

## Reuse

RAW GLBs and RAW 26-view renders are reused from prior closed product-development evidence.

Only a changed REPAIRED candidate is newly rendered.

## Workstation command

\`\`\`powershell
Set-Location "D:\WORK\RESEARCH\7.Image2Asset\Image2Asset"
git pull --ff-only origin research/product-north-star-v1
powershell -NoProfile -ExecutionPolicy Bypass -File ".\ops\windows\product_north_star_v1\run_mvp_m2.ps1"
\`\`\`

Primary result:

\`\`\`text
D:\I2A\product_ns_v1\mvp_m2\mvp_m2_summary.json
\`\`\`

This is a small-sample MVP engineering smoke, not confirmatory science.
