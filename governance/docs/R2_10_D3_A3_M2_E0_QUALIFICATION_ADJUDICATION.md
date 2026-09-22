# R2.10-D3-A3-M2-E0 — Harness Environment Qualification Adjudication

Date: 2026-09-22

Verdict: **D3_A3_M2_HARNESS_ENV_QUALIFICATION_PASS**

Workstation artifact SHA-256:

```text
0517ea19f6d01a4dfa62ebf9e39e7c5fee970648cd137732506d211de494b476
```

The qualification passed 4/4 checks.

It reproduced the exact observed ambient gap: the repository ambient interpreter is Python 3.13.12 and does not contain `trimesh`.

It also proved that the preserved worker interpreter is Python 3.12.10 with Torch 2.13.0+xpu, one Intel Arc 140V XPU, NumPy 1.26.4 and trimesh 4.0.5, and that this interpreter can import the exact frozen historical `run_real_staging.py` with both `ProcessReconstructionAdapter` and `registry` symbols present.

No adapter was constructed, no registry was constructed, no checkpoint inference was loaded, no `.reconstruct(...)` call occurred, and no case output was created.

Therefore the earlier stop is confirmed as an orchestration-interpreter mismatch, not a scientific reconstruction failure.

## Bounded repair

The M2 runner, M2 contract, exact100 inputs, historical package, TripoSR commit, checkpoint, reconstruction parameters, timeout and concurrency remain unchanged.

The only executable repair is in the PowerShell launcher:

```text
before: ambient python -> run_d3_a3_m2_reconstruction.py
after:  D:\I2A\r1-xpu\venv\Scripts\python.exe -> run_d3_a3_m2_reconstruction.py
```

The existing logical-attempt marker and original scientific execution token `R2.10-D3-A3-M2-E-5c89c79e` are preserved. No new scientific attempt is created.

The same logical attempt is reauthorized for reconstruction only. Rendering, Blender, scoring, review, D3-B, threshold work and holdout access remain closed.

`holdout100 = SEALED`.
