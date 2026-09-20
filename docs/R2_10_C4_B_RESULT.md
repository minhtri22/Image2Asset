# R2.10-C4-B — Workstation result adjudication

Status: **PASS_REPORTED / MANIFEST_AUDIT_PENDING**

Date: 2026-09-20

The workstation result reports `FRESH_RGBA_MATERIALIZATION_PASS` with:

- case_count = 100
- png_count = 100
- source_hash_mismatches = 0
- degenerate_masks = []
- reopen_mismatch_pixels = 0
- reconstruction/scoring/review-label/GT-utility/holdout access = false

Canonical workstation result SHA-256:

`179b262f3c5abe43a307ed5524d1dc8b3798197fd42719bfc3fa2b5b72e6d0fc`

Reported fresh manifest:

- path: `D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json`
- SHA-256: `706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`

## Adjudication boundary

The summary fields satisfy the preregistered numeric C4-B PASS conditions. However, the fresh manifest bytes were not supplied with this evidence handoff, so the independent audit of exact repaired identities, frozen views, unique case IDs, per-source hashes, foreground fractions, raw RGBA hashes, PNG hashes, background policy, and governance flags is still pending.

Therefore C4-B is **not formal-closed yet** and reconstruction remains unauthorized.

Next scientifically valid step: obtain the exact manifest whose SHA-256 is `706f2a2e...551d7`, verify it against the frozen C4-B contract, then either formal-close C4-B or classify the discrepancy before opening R2.10-D.
