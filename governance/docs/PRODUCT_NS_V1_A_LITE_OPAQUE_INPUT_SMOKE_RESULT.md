# Product NS v1 — A-lite Opaque Input Smoke Result

Date: 2026-09-25

Status: PASS FOR MVP PRODUCT HARDENING

This is a product result, not a scientific segmentation benchmark.

## Result

One ordinary opaque PNG completed the full local path:

    opaque image
      -> A-lite background removal
      -> transparent RGBA
      -> local TripoSR / Intel Arc XPU
      -> transactional Smart Mesh
      -> E-lite selection
      -> final GLB + previews

Observed:

- 1/1 case SUCCESS;
- background removal applied 1/1;
- rembg 2.0.85 + birefnet-general-lite PASS;
- foreground nonzero-alpha fraction 0.4104;
- project owner visually inspected the prepared image and judged it very good;
- TripoSR generation SUCCESS;
- Smart Mesh decision KEEP_REPAIRED;
- final GLB produced successfully;
- holdout100 remained SEALED.

Timing:

- background removal ~47.3 s;
- TripoSR generation ~100.1 s;
- complete case ~354.4 s.

## Product conclusion

A transparent-background PNG is no longer a mandatory user prerequisite.

A-lite is accepted into the MVP product path for ordinary opaque PNG/JPG/JPEG inputs.

This does not establish universal background-removal quality. It establishes that the product can now accept an ordinary opaque image and complete the end-to-end local path on the tested product smoke.

Latency is recorded for later optimization and does not block continued MVP development.
