# PRODUCT_USABILITY_ENVELOPE_V0_1 — Character Input Alpha Guard

Date: 2026-09-25

Observed failure: a user character PNG was fully opaque. The product entrypoint correctly rejected it because MVP v0 defers background removal.

Benchmark correction:
- dynamic character inputs are alpha-inspected before execution;
- fully opaque PNGs are classified as INPUT_NOT_READY_OPAQUE_BACKGROUND;
- invalid non-blocking character inputs are skipped instead of crashing the entire envelope;
- completed valid slots remain reusable;
- the launcher prints READY vs OPAQUE_NEEDS_CUTOUT for each character PNG.

No background-removal algorithm is added to Image2Asset. No CQG/NEXUS/ArcLLM dependency is introduced. The MVP input contract remains unchanged.
