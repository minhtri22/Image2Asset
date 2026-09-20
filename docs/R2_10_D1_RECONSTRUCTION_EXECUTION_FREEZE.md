# R2.10-D1 — Fresh 100 Reconstruction Execution Freeze

Status: **FROZEN / PREFLIGHT REQUIRED / NO RECONSTRUCTION YET**

## Purpose

Bind the exact 100 fresh-development RGBA inputs to the exact historical R2 TripoSR reconstruction path before any model execution.

## Input freeze

- exact workstation manifest SHA-256: `706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`;
- exactly 100 cases;
- every case ID and input PNG SHA-256 is embedded in `contracts/r2_10_d1_reconstruction_execution.json`;
- no substitution or post-view filtering.

## Historical pipeline freeze

The frozen execution path is the R2.0.4 historical package and preserved R1-XPU runtime already qualified by D0.1:

- TripoSR commit `4feebafc0d09fb7006deec09d25a978b03e793de`;
- checkpoint SHA-256 `429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee`;
- worker SHA-256 `6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810`;
- XPU / Torch 2.13.0+xpu;
- marching-cubes resolution 256;
- chunk size 4096;
- foreground ratio 0.85;
- offline model mode.

Historical input transformation remains:

`C4-B RGBA -> alpha bounding-box fit 0.85 -> RGB(128,128,128) -> pinned TripoSR --no-remove-bg`.

Historical reconstruction API remains:

`ProcessReconstructionAdapter([worker_python, triposr_worker.py], timeout_s=1200)`

with per-case payload exactly `normalized_path`, `normalized_uri`, `input_sha256`. The observed worker CLI is `--manifest request.json --result result.json`.

## D1 preflight

The preflight is zero-reconstruction. It verifies:

1. canonical D0.1 report bytes and PASS verdict;
2. exact local fresh manifest hash;
3. all 100 case IDs/input PNG hashes;
4. exact historical package source hashes;
5. exact preserved TripoSR source hashes and Git commit;
6. exact checkpoint hash;
7. Python/Torch/XPU identity;
8. output free-space floor;
9. governance boundaries.

It writes `r2_10_d1_preflight_result.json`.

A PASS result is necessary but not sufficient for execution. Independent review must still flip the D1 contract's execution authorization in Git before any reconstruction wrapper is exposed.

## Execution policy after authorization

- sequential only, concurrency = 1;
- timeout = 1200 s/case;
- resume only from hash-valid success under the same contract;
- retry only with identical input/model/runtime/parameters and explicit attempt logging;
- no Blender processing;
- no DINO/XFeat scoring;
- no labels or GT utility;
- no threshold selection;
- `holdout100` remains SEALED.

## Current decision

`reconstruction_authorized = false`

Next scientifically valid action: run D1 zero-reconstruction preflight on the workstation and independently adjudicate its evidence.
