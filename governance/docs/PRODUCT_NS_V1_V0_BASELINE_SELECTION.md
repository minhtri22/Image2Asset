# Product v0 Baseline Selection

**Date:** 2026-09-23  
**Branch:** `research/product-north-star-v1`

## Decision

Use the already-qualified local **TripoSR** path as the generator baseline for Product v0.

This decision exists to unblock product construction. It is not a claim that TripoSR is the globally best image-to-3D model.

## Why

The inherited project already established:

- exact local TripoSR code identity;
- exact checkpoint identity;
- working Intel Arc XPU execution;
- 100/100 D3-A3 reconstruction completion;
- independently verified output artifacts;
- neutral render and review tooling;
- reusable local outputs.

No other generator currently has comparable local execution evidence on the target machine.

## Role separation

Historical DINO/XFeat and related A/B/C mechanisms are quality/scoring systems. They may later be selected as lightweight quality signals, but they do not generate geometry.

Therefore Product v0 architecture is:

```text
2D image
  ↓
local TripoSR
  ↓
GLB
  ↓
validate/load
  ↓
preview/export
  ↓
optional quality check
  ↓
user UAT
```

## Upgrade policy

Do not pause Product v0 to search for a better generator.

Only reopen generator selection after real UAT shows that generator quality is the dominant blocker.

Possible later upgrade candidates:

- Stable Fast 3D;
- Hunyuan3D;
- commercial/cloud generators.

Those are upgrades, not prerequisites.

## Product principle

A working baseline product is more valuable now than an unfinished architecture waiting for the theoretically best generator.
