# R2.10-D3-A3-M1 — Formal Close

Date: 2026-09-22

Status: **FORMALLY CLOSED — PASS**

Materialization verdict:

```text
D3_A3_M1_RGBA_MATERIALIZATION_PASS
```

Independent output-integrity verdict:

```text
D3_A3_M1_OUTPUT_INTEGRITY_AUDIT_PASS
13 / 13 checks
100 / 100 cases independently recomputed
```

Frozen hashes:

```text
materialization_result_sha256 = 03a451c607e1e3465576cb452351a8aeca7bfe337b213a688ebf506712ec1399
materialization_manifest_sha256 = 78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a
attempt_marker_sha256 = cee81cb2d529d613942f85f07183701e81366d2d85c6c4640f67fa0485d8e689
output_hash_inventory_sha256 = 69fccdec1f8d3864c40907d0d61d09730543936df4ffd168e85762270eb154ff
integrity_audit_sha256 = 03c2b86e3a9a272535cdc02250c07f679667462086a0a869d4d6b8208225e929
source_manifest_sha256 = b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a
```

The independent audit verified the exact 100 case identities, exact 100 PNG file set, exact frozen materialization result/manifest/marker hashes, exact transform contract, and exact pixel reconstruction for all 100 cases.

The committed JSON copies are repository-normalized text; the SHA-256 values above are the hashes of the original workstation-return artifacts.

No visual review, network access, reconstruction, neutral rendering, scoring, review, or holdout access occurred during the M1 integrity audit.

`holdout100 = SEALED`.

M1 is complete. This close does not authorize reconstruction.

Next stage: **M2 reconstruction specification + zero-reconstruction workstation preflight** using exact historical TripoSR reuse. Reconstruction execution remains closed until that preflight is independently adjudicated PASS and a separate execution authorization is issued.
