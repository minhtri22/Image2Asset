# R2.10-D3-A3-M2 — Pre-model Harness Import Failure Adjudication

Date: 2026-09-22

Classification: **HARNESS_ENV_IMPORT_FAILURE_NO_CASE_ATTEMPT**

The authorized M2 launcher passed its six repository/contract tests and wrote the logical-attempt marker. It then stopped while importing the frozen historical `run_real_staging.py` module:

```text
ModuleNotFoundError: No module named 'trimesh'
```

The failure occurred inside `load_historical_execution()`, before construction of `ProcessReconstructionAdapter`, before construction of the model registry, before the case loop, and before any `.reconstruct(...)` call.

Therefore this event is **not** an explicit reconstruction case failure and is **not** a scientific outcome. No M2 case received a FAILED evidence record.

The root issue is an execution-harness interpreter/dependency qualification gap: the launcher invoked the orchestration runner with the repository's ambient `python`, while the frozen preserved TripoSR runtime is `D:\I2A\r1-xpu\venv\Scripts\python.exe`. The preflight verified the preserved worker interpreter's Python/Torch/XPU identity but did not verify that the interpreter used to import the historical staging module had all import-time dependencies such as `trimesh`.

## Governance decision

The reconstruction authorization is suspended. No reconstruction rerun is authorized yet.

The only open action is **M2-E0 harness interpreter/import qualification**. It may:

- probe the ambient Python for the observed missing dependency;
- probe the preserved worker Python for `numpy` and `trimesh`;
- import the exact frozen historical `run_real_staging.py` under the preserved worker Python;
- verify that `ProcessReconstructionAdapter` and `registry` symbols exist;
- write a qualification report.

It must not construct the reconstruction adapter, load the checkpoint for inference, invoke TripoSR, create a case directory, render, score, review, or access holdout.

If M2-E0 PASSes, a separate bounded harness repair may switch only the **orchestration interpreter** used to launch the already-frozen M2 runner. The M2 contract, input set, TripoSR commit, checkpoint, model parameters, device, timeout, concurrency, and scientific semantics must remain unchanged.

`holdout100 = SEALED`.
