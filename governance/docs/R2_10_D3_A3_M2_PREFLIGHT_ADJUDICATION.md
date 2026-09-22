# R2.10-D3-A3-M2-P0 — Zero-Reconstruction Preflight Adjudication

Date: 2026-09-22

Verdict: **D3_A3_M2_ZERO_RECONSTRUCTION_PREFLIGHT_PASS**

Workstation artifact SHA-256:

```text
5c89c79e71e86423019eabfcfc135fba69e79bd791e949e8e780ab893337ab77
```

The preflight passed 13/13 checks.

It independently confirmed:

- M2 execution was still closed at preflight time;
- exact frozen M1 result/manifest/marker hashes;
- exact100 inventory/contract identity and 100/100 PNG hashes;
- exact historical package and TripoSR runtime hashes;
- TripoSR Git commit `4feebafc0d09fb7006deec09d25a978b03e793de`;
- checkpoint SHA-256 `429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee`;
- Python 3.12.10, Torch 2.13.0+xpu, one Intel Arc 140V XPU;
- disk floor PASS with 44,732,866,560 bytes free;
- no prior M2 execution artifacts;
- reconstruction/rendering/scoring/review/holdout boundaries remained closed.

No reconstruction occurred during preflight.

This PASS is sufficient to open a **separate bounded M2 reconstruction-only execution authorization**. It does not authorize rendering, scoring, review, D3-B, threshold work, or holdout access.

`holdout100 = SEALED`.
