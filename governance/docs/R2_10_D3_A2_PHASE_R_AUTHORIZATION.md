# R2.10-D3-A2 Phase R — Human Review Authorization

Date: 2026-09-21

Status: **AUTHORIZED — PRIMARY BLINDED HUMAN REVIEW ONLY**

## Prerequisite

Phase B formally closed with:

```text
D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS
```

Bound workstation audit report SHA-256:

```text
f73838e2989db0e0484b9b397e621ee1e832b534194451c50e403903b43f6ce8
```

Reviewer bundle set SHA-256:

```text
068aebadd2e9a52445e6ff5cf11fdf395ff4438192eaf6d568d6270d9574dee0
```

## Authorized action

One human reviewer may now inspect exactly the blinded reviewer bundles H001..H100 and assign exactly one frozen D3-A1 label to each:

- `accept`
- `borderline`
- `reject`

The review is one pass only and must use the frozen D3-A1 operational reviewer rubric.

The primary label record must contain only:

```csv
review_id,review_label
H001,...
...
H100,...
```

Optional notes, if used, must be kept in a separate opaque-ID-only file and are excluded from the primary label digest.

## Reviewer blindness

During the primary review the reviewer must not inspect or query:

- `D:\I2A\r2_10_d3_a2_private`;
- private mapping/provenance;
- case IDs/object IDs/dataset identities;
- DINO/XFeat raw scores or ranks;
- joint scores or bottleneck identity;
- thresholds or risk/coverage outputs;
- historical labels;
- GT mesh/metrics;
- holdout data.

Do not rename, replace, rerender or rescore reviewer cases.

## Still unauthorized

- label validation/canonicalization;
- Hxxx-to-case mapping join;
- candidate-score attachment;
- discrimination evaluation;
- threshold selection;
- product-risk evaluation;
- holdout100 access.

After all H001..H100 labels are complete, STOP. The next gate is Phase L: opaque-label freeze, reviewer attestation, and independent label-integrity audit.
