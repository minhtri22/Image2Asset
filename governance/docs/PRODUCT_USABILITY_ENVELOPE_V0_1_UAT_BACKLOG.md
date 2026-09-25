# Image2Asset MVP v0.1 — Visual UAT Backlog

Date: 2026-09-25

Status: RECORDED / NON-BLOCKING

Source evidence: 10-case manual visual UAT.
Policy: advisory only. These findings guide prioritization and do not block continued MVP productization.

## Snapshot

- Pipeline execution: 10/10 SUCCESS.
- Visual UAT: 1 USABLE, 2 USABLE_WITH_MINOR_DEFECTS, 7 NOT_USABLE.
- Core envelope: 3/7 usable-or-minor; 4/7 not usable.
- Character challenge: 0/3 usable-or-minor; 3/3 not usable, explicitly non-blocking.
- Smart Mesh visual effect: 7 NEUTRAL, 3 NOT_APPLICABLE, 0 HELPED, 0 HARMED.

The current evidence therefore separates two facts:

1. the end-to-end product path is operational;
2. reconstruction fidelity remains uneven across geometry families.

No UAT result revokes the MVP execution-feasibility result.

## Backlog findings

### B1 — Character anatomy / articulation

Evidence: E08 Boxer, E09 Cat Lady, E10 Lady.

Observed:
- human/character mass is reconstructed;
- recognizable anatomy, limb articulation, pose and silhouette are not preserved sufficiently.

Priority: later / non-blocking character capability.
Candidate future work: character-capable generator routing, multi-view conditioning, or specialized reconstruction endpoint comparison.

### B2 — Thin and linked structures

Evidence: E03 Fork and E07 Chain; E06 Large Clamp is usable with minor defects.

Observed:
- fork tines/handle fragment;
- chain links fuse into a blob;
- clamp remains recognizable but thin/open structure softens.

Priority: product quality backlog.
Candidate future work: targeted generator comparison for thin/open structures; do not assume Smart Mesh is the cause.

### B3 — Hole / cavity preservation

Evidence: E04 Padlock.

Observed:
- body/shackle/cavity relation is not preserved as a coherent object.

Priority: product quality backlog.
Candidate future work: route or verify hole/cavity-sensitive inputs separately.

### B4 — Compound/global shape robustness

Evidence: E01 Windex bottle.

Observed:
- compound bottle silhouette collapses and trigger/nozzle relation is distorted.

Priority: product quality backlog.
Candidate future work: investigate generator-side global-shape reliability and input/view sensitivity.

### B5 — Open tool geometry

Evidence: E05 Adjustable Wrench, E06 Large Clamp.

Observed:
- both remain recognizable;
- adjustable jaw/head and clamp jaws/handles show deformation or asymmetry.

Priority: refinement rather than blocker.

## Smart Mesh observation

No case was judged visually HARMED by Smart Mesh.

Seven changed/repaired cases were judged NEUTRAL and three no-op cases NOT_APPLICABLE. Structural cleanup may still be valuable, but this UAT does not show visible quality uplift.

Working product inference only: current dominant visual defects appear more consistent with reconstruction/generator limitations than with Smart Mesh degradation. This is not a causal scientific conclusion.

## MVP progression

Continue MVP product hardening in parallel with this backlog.

Allowed next work includes:
- stable single-image UX;
- background removal / opaque-input preparation;
- interactive 3D viewer / turntable;
- export packaging;
- latency reduction;
- defect telemetry;
- future routing hooks;
- targeted generator comparisons when a backlog class justifies them.

Only a systemic integrity failure making the product path unsafe or nonfunctional is blocking.
