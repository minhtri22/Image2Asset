# R2.10-C4-A — Historical RGBA Materializer Qualification

Status: **PREREGISTERED / NOT RUN**

Date frozen: 2026-09-20

## Trigger

R2.10-C3 completed selective acquisition:

```text
SELECTIVE_ACQUISITION_PASS
10 / 10 objects complete
100 RGB
100 PBM
temporary archives = 0
RGBA generation = false
reconstruction = false
scoring = false
labels / holdout = false
```

Before creating fresh RGBA inputs, the historical staging transform must be qualified rather than re-invented.

## Frozen historical evidence

R2.10-B established:

```text
manifest SHA256:
b969572d36a8a4af0a0ff36a9ab4fc71a5c04d2e2cc0f983794208cafa920a0f

source:
real RGB + official YCB PBM

PBM:
255 = background
pixel != 255 = foreground

output:
RGBA
```

The historical manifest contains for every case: `id`, `input_png`, `source_rgb`, `source_mask`, `input_sha256`, and `foreground_fraction`.

## Qualification

For all 500 historical cases:

1. verify frozen manifest SHA256;
2. verify historical staged PNG SHA256 against manifest;
3. load raw RGB, PBM, and staged PNG;
4. derive alpha only from the frozen PBM rule: foreground -> 255, background -> 0;
5. require staged alpha to equal that alpha pixel-for-pixel;
6. require staged RGB on every foreground pixel to equal source RGB;
7. require manifest `foreground_fraction` to equal PBM-derived fraction;
8. inspect all background pixels and derive exactly one global policy: preserve source RGB, all zero, or all white;
9. reconstruct the full RGBA using that single derived policy;
10. require 500/500 pixel-exact equality with historical staged PNGs.

No quality label or model output participates.

## PASS

`RGBA_MATERIALIZER_QUALIFIED` requires 500/500 full pixel parity and zero semantic mismatches.

## Boundary

C4-A does **not** create the fresh 100 RGBA images.

Only PASS permits C4-B materialization. Reconstruction, DINO/XFeat scoring, review labels, and holdout remain forbidden.
