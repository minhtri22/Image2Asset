# Product NS v1 — Fresh Local Product Entrypoint

Date: 2026-09-25

Status: IMPLEMENTED / 1–2 FRESH IMAGE RUN PENDING

Pipeline:
  transparent PNG/RGBA
    -> preserved historical TripoSR worker
    -> Intel Arc XPU
    -> RAW GLB
    -> neutral renders + source-visible SCPC
    -> transactional Smart Mesh v0.1
    -> E-lite RAW-vs-REPAIRED selection
    -> final GLB + 3 previews + manifest

MVP input boundary: fresh v0 requires a PNG with meaningful alpha/transparent background.
Opaque RGB/JPEG background removal remains deferred to A-lite.

Default input folder: D:\I2A\product_ns_v1\fresh_inputs
Default result: D:\I2A\product_ns_v1\fresh_runs\product_entrypoint_summary.json

Engineering reruns are allowed. Same source SHA resumes pinned TripoSR generation when valid.
This is product feasibility work, not confirmatory science.
