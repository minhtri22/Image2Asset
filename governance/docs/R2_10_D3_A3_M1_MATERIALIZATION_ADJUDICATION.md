# R2.10-D3-A3-M1 RGBA Materialization — Adjudication

Date: 2026-09-22

Verdict: **D3_A3_M1_RGBA_MATERIALIZATION_PASS**

Frozen returned hashes:

```text
materialization_result_sha256 = 03a451c607e1e3465576cb452351a8aeca7bfe337b213a688ebf506712ec1399
materialization_manifest_sha256 = 78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a
attempt_marker_sha256 = cee81cb2d529d613942f85f07183701e81366d2d85c6c4640f67fa0485d8e689
source_manifest_sha256 = b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a
```

Observed execution facts: exact100 cases; 100 PNG outputs; zero source hash mismatches; zero degenerate masks; zero reopen mismatch pixels.

No reconstruction, neutral rendering, scoring, review-label access, GT utility access, or holdout access occurred.

The exact100 per-case output hashes are bound by the frozen M1 manifest SHA-256 above. They must now be independently reverified from local source/output bytes before M1 can formally close.

Authorized next gate:

```text
R2.10-D3-A3-M1-INTEGRITY
token = R2.10-D3-A3-M1I-03a451c6
```

This audit may decode images by machine for deterministic pixel comparison, but no human/assistant visual review is permitted. Reconstruction remains closed.

`holdout100 = SEALED`.
