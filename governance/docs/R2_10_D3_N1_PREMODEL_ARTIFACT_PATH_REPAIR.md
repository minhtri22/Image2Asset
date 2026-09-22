# R2.10-D3-N1 — Pre-Model Historical Artifact Path Repair

Date: 2026-09-22

Classification: **PRE_MODEL_HISTORICAL_RUNTIME_ARTIFACT_PATH_BINDING_FAILURE**

Status: **BOUNDED PLUMBING REPAIR / SCIENTIFIC DESIGN UNCHANGED**

## Observed workstation stop

At repository HEAD `c59790be949cdfcfcd061ff6d073b6528bc517d5`:

- D3-N1 static tests passed: 7/7.
- The scientific runner entered `build_meta`.
- It stopped on the first historical D3-A2 raw-score file open:
  `research\archive\r2_10_d2_b_dino_raw_scores.csv`.
- Exception: `FileNotFoundError`.

The stop occurred before:

- DINO model load;
- XFeat model load;
- IRCA control inference;
- SCPC materialization;
- feasibility pilot execution;
- development score-plane materialization;
- spent-label read;
- private mapping read;
- candidate freeze;
- fresh validation;
- holdout access.

The D3-A2 manifest metadata had been hash-checked/read before the missing-file open. No source image was opened by the failed execution.

## Root cause

The D3-N1 runner confused **archived source-code location** with **historical runtime-evidence location**.

Git history independently shows that the original workstation wrappers used `$root=Split-Path -Parent $MyInvocation.MyCommand.Path` and emitted the relevant runtime artifacts at repository root:

- D2-A: `$root\r2_10_d2_a_render_result.json`
- D2-B: `$root\r2_10_d2_b_dino_raw_scores.csv`
- D2-C: `$root\r2_10_d2_c_xfeat_raw_scores.csv`
- D2-E: `$root\r2_10_d2_e_joint_scores.csv`

The later repository-governance migration moved historical **code** into `research/archive`; it did not redefine the historical workstation output paths.

A second static defect was found at the same boundary: the runner invoked `a.d3a2_render_result` and `a.d3a3_render_inventory` but had not declared those argparse options. This would have caused a later pre-model stop.

## Repair

The repair is intentionally limited to orchestration/input binding:

1. restore the D3-A2 D2-A/B/C/E default runtime-evidence paths to repository-root filenames;
2. add `--d3a2-render-result` with default `r2_10_d2_a_render_result.json`;
3. add `--d3a3-render-inventory` with the already-frozen canonical path
   `D:\I2A\r2_10_d3_a3_m3_final\m3_canonical_render_inventory.json`;
4. add a static regression test for these bindings.

Unchanged:

- IRCA positive/negative controls;
- IRCA H/L/calibration formula;
- SCPC definition;
- `Q_dev=min(F,G)`;
- CAL/GEO/ARCH gates;
- model/weight identities;
- all frozen evidence SHA-256 bindings;
- pilot identities and resource limits;
- score-freeze-before-label boundary;
- fresh-validation/candidate-freeze prohibitions;
- `holdout100 = SEALED`.

## Governance decision

Because no scientific computation began, this is not a consumed scientific attempt.

The same D3-N1 development authorization continues after the bounded repair. Existing valid checkpoints, if any, remain reusable only under the exact design/input identities.

No new candidate or hypothesis has been introduced.
