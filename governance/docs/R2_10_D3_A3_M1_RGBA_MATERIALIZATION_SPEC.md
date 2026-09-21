# R2.10-D3-A3-M1 — Fresh100 RGBA Materialization Specification

Date: 2026-09-22

Status: **FROZEN SPECIFICATION / EXECUTION NOT AUTHORIZED**

## Purpose

Materialize the exact D3-A3 fresh100 RGB/PBM cohort into the same RGBA input semantics historically qualified for Image2Asset reconstruction.

This stage is data transformation only. It does not reconstruct, render, score, review, or open holdout.

## Scientific basis

The pixel transform is not newly invented from D3-A3 outcomes. Historical R2.10-C4-A qualified the materializer on 500 cases with `RGBA_MATERIALIZER_QUALIFIED`, `preserve_source_rgb`, and zero semantic/full-RGBA mismatches. Historical R2.10-C4-B then applied the same transform to a prior fresh100 cohort and formal-closed PASS.

## Frozen M0 input

Canonical D3-A3 source-manifest SHA-256:

```text
b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a
```

Exact source set: 10 objects × 10 views = 100 cases, 100 RGB + 100 PBM = 200 source files.

M0 independent integrity audit: `D3_A3_M0_SOURCE_INTEGRITY_AUDIT_PASS`, 9/9, 200/200 rehashed.

## Frozen pixel transform

For every case: verify source size/SHA; decode RGB and PBM; require matching dimensions and non-degenerate mask; foreground = PBM pixel != 255; alpha foreground=255/background=0; preserve source RGB on every pixel; save RGBA PNG; reopen pixel-exactly; hash raw RGBA and PNG.

## PASS

`D3_A3_M1_RGBA_MATERIALIZATION_PASS` requires exact100 unique case IDs, all 200 source hashes exact, zero degenerate masks, exactly 100 PNGs, zero reopen mismatch pixels, exact frozen cohort, and all downstream governance flags false.

## Current boundary

M1 execution is **not authorized** by this specification. Next action is zero-materialization QA over spec, bindings, runner and synthetic transform tests.

`holdout100 = SEALED`.
