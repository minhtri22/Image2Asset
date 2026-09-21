# R2.10-D1-F1 — Replay Adjudication and Cohort Resume Decision

Status: **REPLAY_RESOLVED_TRANSIENT_RUNTIME_EVENT / RESUME-95 ELIGIBLE**

## Canonical replay evidence

- replay report SHA-256: `fe2a56a3c387432f156fd5192576dbde0e664f3137c6f875830e7388953ce07d`
- case: `022_windex_bottle__v08`
- attempt: 2
- status: `SUCCESS`
- artifact SHA-256: `7358fd634a1840145fb2e3bbeac7bd2fe039b07840576530b294b0fcfb919e87`
- artifact bytes: `1890048`
- input SHA-256: `19b9256238ecb9355cb974b0e1ce0d4f7cfa382346d53c59195c26db602520a6`
- contract SHA-256: `256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d`
- preflight SHA-256: `be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e`
- F1 forensic report SHA-256: `38b1600bca022d427f5eb3e9ccba06dc09a83bc908c98c746fab887fbce2a7df`

Pre-replay identity remained Python 3.12.10, Torch 2.13.0+xpu, Intel Arc 140V XPU. Worker runtime remained XPU, marching-cubes 256, chunk 4096, TripoSR commit `4feebafc0d09fb7006deec09d25a978b03e793de`.

No other case executed. No automatic retry, Blender, scoring, labels, GT utility, threshold selection or holdout access occurred.

## Adjudication

Attempt 1 failed before inference completion with Windows `0xC000070A`. Attempt 2 succeeded under the identical frozen input, source, checkpoint, runtime lane, device and parameters.

Therefore the failure classification advances from:

`PROCESS_RUNTIME_CRASH_BEFORE_INFERENCE / TRANSIENT-HYPOTHESIS`

to:

`REPLAY_RESOLVED_TRANSIENT_RUNTIME_EVENT`

This adjudication is bounded. It does not establish a population-level XPU reliability rate and does not prove a specific Intel driver root cause.

## Resume decision

The completed reconstruction evidence set is now:

- original D1 successes: 4 cases;
- replay-resolved success: 1 case;
- not yet executed: 95 cases.

Authorize a **resume-95** execution only. The resolved first five cases are immutable and must not be executed again.

The resume remains:

- exact historical TripoSR reuse;
- sequential concurrency 1;
- fail-fast;
- resumable only for already-successful resume cases;
- no retry of any newly failed case without a new adjudication;
- no Blender / DINO / XFeat / labels / GT utility / thresholds / holdout100.

A 100/100 reconstructed cohort, if reached, is still reconstruction-completion evidence only. It does not adjudicate candidate quality.
