# R2.10-D1-F1 — Independent Failure Adjudication

Status: **FORENSICS COMPLETE / TRANSIENT-RUNTIME HYPOTHESIS SUPPORTED / ONE REPLAY AUTHORIZED**

## Canonical evidence

- D1 partial aggregate SHA-256: `54a65c66db5fd9720d8ac20b6946e44838c3537ce430850fed7a54bd7dd97a6b`
- F1 canonical forensic report SHA-256: `38b1600bca022d427f5eb3e9ccba06dc09a83bc908c98c746fab887fbce2a7df`
- failed case: `022_windex_bottle__v08`
- attempt: 1
- input SHA-256: `19b9256238ecb9355cb974b0e1ce0d4f7cfa382346d53c59195c26db602520a6`
- worker status: `3221227274 = 0xC000070A`

## Collector false-negative

The F1 collector's only non-PASS gating entry was `failed_D1_CASE`. This was a tooling/schema defect: the Python dict literal used the key `status` twice. The intended check-level `status=PASS` was overwritten by the observed case-level `status=FAILED`.

The source has been corrected by renaming the case field to `case_status`, with a regression test. The canonical forensic report itself is preserved and is not regenerated.

## Failure localization

The evidence supports a process/runtime crash before inference completion:

1. exact frozen input SHA, contract SHA, preflight SHA, authorization token and checkpoint identity were preserved;
2. deterministic `prepared_input.png` exists;
3. worker `request.json` is valid and points to the frozen case/model;
4. `result.json` does not exist;
5. TripoSR stdout is empty;
6. stderr stops at `Initializing model ...` plus deprecation warnings;
7. Windows Application Error records `python.exe` faulting in `ntdll.dll` with exception `0xc000070a`;
8. post-failure runtime probe still reports Python 3.12.10, Torch 2.13.0+xpu and Intel Arc 140V XPU available.

This makes input-quality failure unsupported by the observed evidence. It also does not prove an Intel GPU driver root cause. The supported classification is:

`PROCESS_RUNTIME_CRASH_BEFORE_INFERENCE / TRANSIENT-HYPOTHESIS`

Historical R2 evidence observed the same `0xC000070A` signature and later produced replay GLBs for the previously failed cases, which motivates a single exact replay as the discriminating experiment.

## Decision

Authorize exactly **one replay** of `022_windex_bottle__v08` under the identical frozen D1 pipeline.

The replay must:

- use the same input bytes;
- use the same TripoSR source/checkpoint/runtime/XPU/device/parameters;
- use a separate replay output root so attempt-1 evidence is immutable;
- perform no automatic retry;
- run no other fresh-development case;
- run no Blender, DINO, XFeat, labels, GT utility, threshold or holdout.

Interpretation:

- replay PASS -> classify attempt 1 as replay-resolved transient runtime event; full-cohort resume still requires independent authorization;
- replay same runtime signature/failure -> classify as repeatable under the frozen lane and stop D1 for a dedicated reliability study;
- any identity drift -> replay invalid, no scientific adjudication.
