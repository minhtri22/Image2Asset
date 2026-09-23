# Image2Asset Product North Star v1 — Governance & Benchmark Foundation

This document formalizes the new product-facing research line.

## Why a new branch is justified

This is not an audit and not a rescue of D3-B2.

The premise changes from:

> improve a quality discriminator around the historical reconstruction substrate

to:

> determine which subsystem prevents a competitive usable 2D→3D product, then spend research budget only on that subsystem.

That is a genuine research-program boundary.

## External prior-art role

As of 2026-09-23, official sources expose practical image-to-3D capability through:

- Tripo H Series image-to-model API;
- Meshy Image-to-3D;
- Tencent Hunyuan3D-2 / 2.1 image-conditioned mesh generation;
- Microsoft TRELLIS.2 image-to-3D.

These sources establish prior-art feasibility only.

They do **not** establish how those systems perform on Image2Asset's exact cases, product rubric, target hardware, latency, or cost. Those remain T2/T3 questions.

## Benchmark philosophy

The first benchmark is intentionally small and visible:

```text
20 already-spent source images
        ×
historical TripoSR + accessible modern baselines
        ↓
canonical 3D output
        ↓
same neutral render evidence
        ↓
blinded product review
        +
latency / cost / failure provenance
        ↓
dominant blocker classification
```

The exact20 contains one canonical view from every object already used in D3-A2/A3. This maximizes object diversity at near-zero new data cost.

Because it is spent, T2 cannot prove product generalization. It exists only to decide where to invest next.

## No-cherry-pick invariant

For every modern generator:

- exactly one canonical generation output per source image;
- no visual variant selection;
- no repeated generation because the first output looks bad;
- infrastructure retry only when no scientific output exists and the retry is provably the same logical request.

This prevents a commercial system with multiple attractive samples from receiving a different standard than the local incumbent.

## Local-product invariant

A cloud/API baseline may demonstrate a quality gap.

It does not satisfy the commodity-hardware North Star.

If a cloud/open reference materially beats TripoSR, the next T3 question becomes whether a comparable modern substrate can be made viable on the target machine or whether the product architecture must explicitly include a service lane.

That architecture decision is frozen before T4/T5.
