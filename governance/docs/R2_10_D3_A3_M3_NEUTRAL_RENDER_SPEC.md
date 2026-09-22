# R2.10-D3-A3-M3 — Neutral Render Materialization Specification

Status: **FROZEN / ZERO-RENDER PREFLIGHT ONLY / RENDER EXECUTION CLOSED**

Date: 2026-09-22

## Scientific purpose

M3 converts the exact100 independently audited M2 reconstruction artifacts into the exact canonical neutral multiview evidence required by the frozen D3-A3 reviewer-evidence contract.

This stage does **not** evaluate quality and does not expose review labels.

## Frozen input identity

- M2 aggregate reconstruction result SHA-256:
  `e6c1905cf48e7b4707bfaa6cfa01286409b8b4de89525d7acb3d9d306e92e2ef`
- M2 integrity-audit SHA-256:
  `9f4c0b28394645015b1c22c43a86bafa75d447b3d1153d8223d1238ae97ace67`
- exact100 reconstruction artifact inventory SHA-256:
  `e1d94fd896dabf7cfbd0701d644af955d0bc88a5a2971d559262cbc6c3ecf684`
- case count: 100
- substitutions: forbidden

## Frozen renderer

Reuse exactly:

`research/archive/r2_4_b/blender/render_neutral_multiview.py`

Git blob:

`0fb056cd1982769720e7a8f085e19f424858d2f5`

Semantics remain identical to the historically audited neutral renderer:

- Blender family 5.2;
- `BLENDER_EEVEE`;
- 224×224 RGBA PNG;
- transparent background;
- orthographic camera, ortho scale 1.35;
- neutral white diffuse material;
- exact 26 non-zero directions in `{-1,0,+1}^3`;
- frozen nested x/y/z direction order;
- source texture/material ignored;
- no case-specific camera, crop, light or material adaptation.

Expected output: **100 × 26 = 2,600 PNGs**.

## Execution governance

M3 render execution is one-shot once separately authorized. A start marker must be written before Blender invocation. The output root must be empty before the first render.

An explicit materialization failure consumes that future execution authorization and requires adjudication before any retry.

## Current gate

Only the zero-render preflight is authorized.

The preflight may verify M2 audit/inventory bytes, exact100 artifact hashes, renderer Git blob, Blender 5.2 identity, disk floor and empty output root.

It may not invoke Blender rendering, inspect geometry visually, score, review, access labels, run D3-B, select thresholds or access holdout.

`holdout100 = SEALED`.
