# R2.10-D3-A3-M0 — Formal Close

Date: 2026-09-22

Status: **FORMALLY CLOSED — PASS**

Acquisition verdict:

```text
D3_A3_SELECTIVE_SOURCE_ACQUISITION_PASS
```

Independent byte-integrity verdict:

```text
D3_A3_M0_SOURCE_INTEGRITY_AUDIT_PASS
```

Canonical source-manifest SHA-256:

```text
b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a
```

Integrity-audit artifact SHA-256:

```text
0d45b0a179f4659b27b27c4e7c78eb7781c2b02a5dcf58bffd8f82fc9ca2f2b7
```

Verified facts:

- 10/10 frozen objects complete;
- exact 100 RGB + 100 PBM source files;
- all 200 source files re-hashed directly from local bytes;
- 200/200 byte hashes matched the frozen manifest;
- acquisition-result SHA and attempt-marker SHA matched the frozen bindings;
- archive evidence matched for all 10 source archives;
- no image decode occurred during the integrity audit;
- no network access occurred during the integrity audit;
- no RGBA generation, reconstruction, rendering, scoring or review occurred;
- `holdout100 = SEALED`.

M0 is complete. This close does **not** authorize reconstruction.

The next scientifically valid stage is a bounded M1 RGBA-materialization specification using the already-qualified historical pixel transform:

```text
PBM 255            -> background
PBM pixel != 255   -> foreground
alpha foreground   -> 255
alpha background   -> 0
RGB                -> preserve source RGB on every pixel
```

Execution remains closed until M1 zero-materialization QA passes and a separate authorization is issued.
