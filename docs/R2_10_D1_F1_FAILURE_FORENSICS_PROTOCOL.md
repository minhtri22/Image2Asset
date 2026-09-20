# R2.10-D1-F1 — First Reconstruction Failure Forensics

Status: **OPEN / ZERO-RECONSTRUCTION / RETRY FORBIDDEN**

## Trigger

The authorized D1 run stopped fail-fast after four successful cases when
`022_windex_bottle__v08` failed inside the TripoSR subprocess.

Observed aggregate evidence:

- aggregate report SHA-256: `54a65c66db5fd9720d8ac20b6946e44838c3537ce430850fed7a54bd7dd97a6b`
- success: 4
- failed: 1
- failed case: `022_windex_bottle__v08`
- worker return code: `3221227274 = 0xC000070A`

The frozen contract, preflight and authorization identifiers in the aggregate report remained unchanged.

## Historical relevance

The same Windows status `0xC000070A` was observed in the prior R2 calibration program. Historical analysis classified it as a process/runtime failure signature (`STATUS_THREADPOOL_HANDLE_EXCEPTION`), not proof of an Intel XPU driver root cause. The later replay4 program produced four replay GLBs for the four failed calibration cases. This is relevant precedent, but it does not by itself classify the present failure as transient.

## Forensics question

Is the D1 failure best supported as:

1. a transient/replay-resolvable runtime event;
2. a repeatable case-dependent failure;
3. input/artifact corruption;
4. runtime drift after preflight;
5. insufficient evidence?

## Frozen rules

No model/checkpoint/source/device/parameter change.
No automatic retry.
No Blender.
No DINO/XFeat scoring.
No labels or GT utility.
No threshold selection.
No holdout100 access.

The current execution authorization is suspended before collection.

## Evidence to collect

- exact aggregate report SHA and contents;
- failed `D1_CASE.json`;
- failed reconstruction request/result if present;
- full `triposr.stdout.log` and `triposr.stderr.log`;
- recursive failed-case inventory with SHA-256;
- failed input identity and manifest metadata;
- equivalent metadata/log fingerprints from the four preceding success cases;
- post-failure Torch/XPU availability probe (torch import only; no TripoSR model load);
- bounded Windows Application/System event evidence near the failure time;
- current disk availability.

The collector emits:

- `r2_10_d1_f1_failure_forensics.json`
- `r2_10_d1_f1_failure_forensics.zip`

A collector PASS does not authorize retry. Independent adjudication is required first.
