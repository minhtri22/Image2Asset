# R2.10-D3-A3-M0 Selective Source Acquisition — Adjudication

Date: 2026-09-22

## Returned execution

Verdict:

```text
D3_A3_SELECTIVE_SOURCE_ACQUISITION_PASS
```

Returned artifact SHA-256:

```text
b4e2d69157cbb6e37773eeff4f4092b1c8b0305e927162182b575403e20c98e0
```

Attempt-marker SHA-256:

```text
930e32a9fdf64a9e2cac061a328b769031a19c6e36d442dfb8a0167185a091f1
```

The returned artifact contains the exact frozen 10-object cohort, exact 10 views per object, all 10 objects complete, exact100 RGB and exact100 PBM source files, and zero temporary archives remaining.

All scientific-boundary flags remained false: no RGBA generation, reconstruction, neutral rendering, scoring, review-label access, private mapping access, GT utility access, or holdout access.

## Source hash freeze

The 200 reported source-file identities, sizes and SHA-256 values are frozen in:

```text
evidence/r2_10/d3/a3/m0_source_hash_manifest.json
```

Canonical source-manifest digest:

```text
b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a
```

This is not yet the independent integrity PASS. The reported hashes must be recomputed directly from the 200 local source-file bytes under a separate audit authorization.

## Current gate

Authorized next:

```text
R2.10-D3-A3-M0-INTEGRITY
byte-hash audit only
token = R2.10-D3-A3-M0I-b4e2d691
```

Not authorized: RGBA materialization, reconstruction, rendering, scoring, review, D3-B, or holdout access.

`holdout100 = SEALED`.
