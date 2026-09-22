# R2.10-D3-A3-M3 — Render Timeout Adjudication

Date: 2026-09-22

Classification: **TIMEOUT_CENSORED_RENDER_MATERIALIZATION_PENDING_FORENSICS**

The separately authorized one-shot M3 renderer started Blender under the exact frozen renderer and then the orchestration process raised `TimeoutExpired` at the frozen harness wall-clock cap of 7200 seconds.

Workstation failure-result SHA-256:

```text
84e8fdfdce66ecde34e4a4377598453db6e6b4b2084647c79f001508166cb7d1
```

The failure result remains bound to:

- execution token `R2.10-D3-A3-M3-E-c663aeb0`;
- preflight SHA-256 `c663aeb061e7f0d28eee96023afd710e637865bcb6bb3140fc2f261072929c3f`;
- M2 artifact-inventory SHA-256 `e1d94fd896dabf7cfbd0701d644af955d0bc88a5a2971d559262cbc6c3ecf684`.

This event **consumes the one-shot execution authorization**. It is not admissible as M3 materialization PASS and it is not yet evidence of a geometry-quality failure. The process timed out during materialization, so the partially written render root is now evidence and must be preserved exactly until inspected by a non-rendering forensic gate.

No automatic retry is permitted.

## Next gate: M3-F0 partial-output forensic inventory

M3-F0 may only:

- verify the exact failure-result, start-marker and render-manifest bindings;
- enumerate the existing render-root tree without invoking Blender;
- verify existing expected PNG files structurally by PNG signature/IHDR and SHA-256;
- classify each frozen case as complete, partial or untouched;
- test whether existing outputs form the sequential prefix implied by the exact historical renderer;
- record unexpected directories/files without deleting or changing them;
- produce a frozen forensic inventory.

M3-F0 must not render, delete, overwrite, rename or repair any output; it must not score, visually inspect, review, run D3-B, select thresholds, or access holdout.

The subsequent governance action depends on the forensic state:

- `COMPLETE_ON_DISK`: audit/freeze the already materialized 2600-file set; do not rerender.
- `PREFIX_PARTIAL`: a later separately authorized bounded continuation may be considered, preserving verified complete cases and dealing explicitly with the single incomplete boundary case.
- `INCONSISTENT`: stop for a dedicated failure adjudication; no continuation.

`holdout100 = SEALED`.
