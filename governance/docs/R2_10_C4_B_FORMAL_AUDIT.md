# R2.10-C4-B — Formal independent manifest audit

Status: **FORMAL CLOSED / PASS**

Date: 2026-09-20

## Evidence identity

Workstation materialization result SHA-256:

`179b262f3c5abe43a307ed5524d1dc8b3798197fd42719bfc3fa2b5b72e6d0fc`

Workstation fresh manifest SHA-256:

`706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`

The SHA-256 of the uploaded manifest bytes exactly matched the SHA recorded by the workstation result.

The repository copy `manifest.normalized.json` is a semantic JSON archival copy normalized to LF/newline formatting. Its Git blob/file bytes are not claimed to be the original workstation bytes. The original workstation artifact identity remains the SHA-256 above.

## Independent manifest audit

PASS:

- declared case count = 100 and actual case rows = 100;
- exact repaired identity set = 10/10;
- exact frozen view set = 10/10;
- every identity has exactly 10 frozen views;
- 100 unique case IDs and exact 10 × 10 Cartesian cohort;
- no duplicate output path;
- every case contains RGB hash, PBM hash, foreground fraction, raw RGBA hash, PNG hash, dimensions and output path;
- all hash fields are syntactically valid SHA-256 values;
- all foreground fractions are strictly between 0 and 1;
- materializer contract = PBM background 255, foreground !=255, alpha foreground=255/background=0;
- background RGB policy = `preserve_source_rgb`;
- manifest integrity reports source hash mismatches = 0, degenerate masks = [], reopen mismatch pixels = 0, PNG count = 100, unique IDs = true;
- governance keeps reconstruction/scoring/review labels/GT utility/holdout/threshold selection all false.

## Independent C3 source-hash reconciliation

A canonical digest was computed over sorted records:

`object_id|view_id|kind|sha256`

for all 100 RGB + 100 PBM source files.

Fresh C4-B manifest digest:

`5199d908b4f786503d8e4b1d0780487b427420e8702cb2b341ac208f39c0b239`

Canonical C3 evidence digest:

`5199d908b4f786503d8e4b1d0780487b427420e8702cb2b341ac208f39c0b239`

Therefore all 200 C4-B source hashes reconcile exactly with canonical R2.10-C3 evidence.

## Verdict

`R2.10-C4-B = FRESH_RGBA_MATERIALIZATION_PASS / FORMAL CLOSED`

This is a data/materialization verdict only. It is **not** a quality verdict for `PO-DINO-XFEAT-CONJ-v1`.

C4-B closure authorizes opening the reconstruction execution-freeze stage, not reconstruction itself.

Next scientifically valid stage:

`R2.10-D — Fresh-Development Reconstruction Execution Freeze`
