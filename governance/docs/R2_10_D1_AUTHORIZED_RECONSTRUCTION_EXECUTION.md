# R2.10-D1 — Authorized Reconstruction Execution

Status: **AUTHORIZED / EXACT HISTORICAL REUSE**

Authorization is external to the immutable preflighted D1 contract. The authorization artifact binds:

- contract SHA-256 `256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d`;
- D1 preflight report SHA-256 `be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e`;
- exact 100-case cohort;
- exact R2.0.4 historical adapter/worker;
- exact TripoSR commit/checkpoint/XPU parameters.

The execution harness imports the fingerprinted historical R2.0.4 `run_real_staging.py` only to reuse its exact `ProcessReconstructionAdapter` symbol and `registry()` metadata. It does not call the historical Blender, observable scoring, GT-metric or threshold paths.

Per case it calls the same historical reconstruction API:

`recon.reconstruct({normalized_path, normalized_uri, input_sha256}, registry, reconstruction_dir)`

with `normalized_uri = ycb://<case_id>`.

Execution is sequential, fail-fast and resumable. No automatic retry occurs. A later rerun may retry only the failed case under the identical frozen contract; prior successes are skipped only after input SHA, artifact SHA, contract SHA, preflight SHA and authorization token all validate.

A full 100/100 completion is reconstruction evidence only. It does not imply candidate quality PASS and does not authorize Blender/scoring/labels/GT/holdout.
