# R2.10-D0.1 — Exact Historical Pipeline Fingerprint

Status: **PREREGISTERED / ZERO-RECONSTRUCTION**

D0 recovered the historical pipeline but missed the actual shared TripoSR model root. D0.1 repairs only that provenance gap.

Frozen targets:

- historical package: `D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2`;
- runtime: `D:\I2A\r1-xpu`;
- shared models: `D:\I2A\r1\models`;
- TripoSR commit: `4feebafc0d09fb7006deec09d25a978b03e793de`;
- `model.ckpt` SHA-256: `429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee`.

D0.1 verifies exact hashes of the historical R2.0.4 runner, reconstruction worker, setup script, model-selection/source-evidence documents, R2 calibration protocol and pyproject; then verifies the preserved runtime Git HEAD, commit marker, key patched TripoSR source files, checkpoint bytes, Python/Torch/XPU availability, and model-directory inventory.

No model is loaded and no reconstruction is performed.

Allowed final verdicts remain:

- `HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE`
- `HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE`
- `HISTORICAL_PIPELINE_CHANGED_REQUIRES_QUALIFICATION`

Only PASS_EXACT_REUSE authorizes D1 execution freeze. It still does not authorize reconstruction.
