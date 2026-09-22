# R2.10-D3-N1 — REPO-GOV-V2 Local Runtime Evidence Binding Repair

Date: 2026-09-22

Classification: **REPO_GOV_V2_LOCAL_RUNTIME_EVIDENCE_RELOCATION_BINDING_FAILURE**

Status: **BOUNDED PRE-MODEL PLUMBING REPAIR / SCIENTIFIC DESIGN UNCHANGED**

## Observed workstation stop

At HEAD `4cb5a7abee15101d8c7206c70a8da0e074f83b5f`:

- static tests passed: 8/8;
- execution stopped in `build_meta`;
- missing file: `r2_10_d2_b_dino_raw_scores.csv`;
- no model load or scientific computation began.

## Exact root cause

The previous repair correctly established that the historical D2 wrappers originally emitted D2-A/B/C/E artifacts at repository root, but it stopped one step too early.

The later **REPO-GOV-V2 migration** explicitly preserved every untracked legacy runtime artifact by moving it from repository root to:

`evidence/local/legacy-root/<original-relative-path>`

and intentionally ignored that directory in Git.

The tracked migration inventory:

`governance/migrations/repo_gov_v2_local_artifacts.json`

records `status=PRESERVED_LOCAL_NOT_COMMITTED`, `local_root=evidence/local/legacy-root`, and exact source→target paths, byte sizes and SHA-256 values.

For D3-N1 the inventory proves these required preserved artifacts:

- `evidence/local/legacy-root/r2_10_d2_a_render_result.json`
  - SHA-256 `02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62`
- `evidence/local/legacy-root/r2_10_d2_b_dino_raw_scores.csv`
  - SHA-256 `9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93`
- `evidence/local/legacy-root/r2_10_d2_c_xfeat_raw_scores.csv`
  - SHA-256 `473b29fb8757771f6327021ed1c21b7e1ff9750209175692cdb4e700c9aef16b`
- `evidence/local/legacy-root/r2_10_d2_e_joint_scores.csv`
  - SHA-256 `4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66`

This also matches the user's pre-migration worktree evidence, which showed the same files as untracked at repository root before migration.

## Repair

The runner now:

1. binds D3-A2 runtime evidence to `evidence/local/legacy-root`;
2. binds and checks the exact tracked migration-inventory Git blob;
3. verifies inventory status/root;
4. verifies source path, preserved target path and expected SHA-256 for all four required artifacts;
5. verifies the local preserved file exists and rehashes it before any model load.

The previous historical-path repair remains useful provenance but is superseded for the **current filesystem location** by this REPO-GOV-V2-aware repair.

## Scientific boundary

Still unchanged:

- IRCA controls and calibration formula;
- SCPC metric;
- `Q_dev=min(F,G)`;
- CAL/GEO/ARCH gates;
- DINO/XFeat identities;
- exact20 pilot;
- development score freeze before labels/mappings;
- no candidate freeze;
- no fresh confirmation;
- no threshold/product-risk;
- `holdout100 = SEALED`.

The failed invocation did not load DINO/XFeat, generate controls, run SCPC, read labels/mappings or access holdout.

The same D3-N1 development authorization therefore continues.
