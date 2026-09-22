# R2.10-D3-A3-M3-F0 — Timeout Forensic Adjudication

Date: 2026-09-22

Verdict: **D3_A3_M3_TIMEOUT_FORENSIC_AUDIT_PASS**

Workstation forensic-audit SHA-256:

```text
43690c07ff18248886abd49182e206063a5413554a585f62d09386fb0d9a5fa2
```

The read-only forensic gate passed 9/9 checks.

Observed materialization state:

```text
PREFIX_PARTIAL
complete cases  = 93
partial cases   = 1
untouched cases = 6
valid PNGs      = 2420 / 2600
```

The render root contains only expected case directories. All 2,420 discovered PNGs passed structural PNG/IHDR validation, with zero malformed or unexpected files. The output is a strict sequential prefix: there are no completed cases after the boundary and no touched cases after the single partial boundary case.

Because `93 × 26 = 2418`, the single partial boundary case contains exactly **2 valid frozen views**. The canonical set therefore lacks exactly **180 PNGs**:

```text
boundary missing = 24
6 untouched × 26 = 156
total remaining  = 180
```

The frozen partial-render inventory SHA-256 is:

```text
af348857a1faa19d3e03d2c2e7df3628329b0325a0403265b9a9fb6d6b913b4c
```

No Blender process remained active when the forensic snapshot was taken. The forensic gate did not render, mutate files, visually inspect outputs, score, review, or access holdout.

## Governance decision

Do **not** rerun the original one-shot renderer and do not delete the 2,420 verified PNGs.

A bounded continuation is scientifically admissible in principle because the partial state is a clean deterministic prefix. However, execution is not yet authorized: the exact boundary case, its two frozen existing view IDs/hashes, the 24 missing boundary views and the six untouched case IDs must first be derived from the exact frozen partial inventory.

The only next gate is **M3-F1 continuation-plan derivation**, read-only.

A scientifically conservative continuation design, if M3-F1 PASSes, is:

1. preserve all 2,420 canonical PNG bytes unchanged;
2. use the exact historical renderer on only the boundary case + six untouched cases into a **separate temporary continuation root**;
3. render full 26-view sets there, producing 182 temporary PNGs;
4. require the two overlapping boundary views to hash-match the frozen canonical copies exactly;
5. admit only the 180 previously missing files into the canonical root, with no overwrite of existing files;
6. then independently audit the final 2,600-file set.

This design changes no camera, lighting, material, geometry normalization, renderer code, Blender family, inputs, or frozen view semantics.

`holdout100 = SEALED`.
