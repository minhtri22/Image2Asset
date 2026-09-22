# R2.10-D3-A3-M3-F2 — Overlap Byte-Repeatability Adjudication

Date: 2026-09-22

Observed result:

`D3_A3_M3_BOUNDED_CONTINUATION_RENDER_STOPPED`

Workstation result SHA-256:

`0afe32b91e40d2995112da3699bf096c20785327a8ae55bbe2bd82dab7b5eec2`

The bounded seven-case Blender invocation completed far enough to pass its exact 7-case / 182-PNG structural checks and then stopped on the first overlap control because the temporary PNG SHA-256 differed from the earlier canonical PNG SHA-256 for `062_dice__v06 / d-1-1-1`.

No canonical admission occurred. Scoring, review and holdout access remained false.

## Lean-governance interpretation

The byte-identical overlap requirement was introduced as a conservative recovery guard after the original timeout; it was not part of the frozen D3-A3 reviewer-science contract.

The exact historical renderer does not define an explicit cross-invocation byte-repeatability/seed contract. Therefore PNG-container SHA equality across separate Blender invocations is not promoted to a scientific endpoint.

Before using the already-rendered continuation outputs, one macro-stage must compare the two overlap controls at decoded RGBA level under a criterion fixed **before reading those pixels**:

- alpha must match exactly;
- visible RGB may differ by at most one 8-bit LSB per channel.

If both overlaps satisfy that criterion, the macro may admit exactly the 180 previously missing PNGs with no overwrite and immediately perform the final 2,600-file audit. If either overlap exceeds the criterion, admission stops and quantified diagnostics are returned.

No Blender rerun is authorized.

`holdout100 = SEALED`.
