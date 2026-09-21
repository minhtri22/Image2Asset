# R2.10-D0 — Independent adjudication

Status: **HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE / REPAIRABLE**

Date: 2026-09-20

The workstation D0 inventory completed successfully and preserved the zero-reconstruction boundary.

Recovered historical reconstruction identity is strong:

- R2.0.4 historical runner SHA-256: `c411561f...`;
- reconstruction worker SHA-256: `6f2f6bda...`, unchanged across R2.0.0 through R2.0.4;
- TripoSR source commit: `4feebafc0d09fb7006deec09d25a978b03e793de`;
- checkpoint expected SHA-256: `429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee`;
- XPU reconstruction lane;
- `mc_resolution=256`;
- `chunk_size=4096`;
- `foreground_ratio=0.85`;
- historical per-case timeout = 1200 seconds;
- R2 protocol preserves the same deterministic worker/preprocessing contract.

However D0 searched `D:\I2A\models` as its model root. Historical R1/R2 evidence instead points to the shared TripoSR model root `D:\I2A\r1\models`. Therefore D0 did not fingerprint the actual `triposr-model\model.ckpt`; its three model candidates were only DINO/XFeat artifacts.

This prevents a formal `PASS_EXACT_REUSE` at D0 even though the historical identity is otherwise recoverable.

Verdict:

`HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE`

This is a provenance-collection incompleteness, not a reconstruction or scientific failure.

Next: R2.10-D0.1 performs a narrow zero-reconstruction exact-pipeline fingerprint against the historical R2.0.4 package, current preserved TripoSR runtime, shared model checkpoint and XPU runtime. Only D0.1 PASS may open D1 execution freeze.
