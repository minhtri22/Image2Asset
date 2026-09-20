# R2.10-D0 — Historical Reconstruction Pipeline Provenance Inventory

Status: PREREGISTERED / ZERO-RECONSTRUCTION / READY FOR WORKSTATION

Date frozen: 2026-09-20

## Purpose

Recover enough workstation provenance to determine whether the fresh R2.10 reconstruction can reuse the exact qualified R1/R2 TripoSR path or whether a changed implementation requires a separate qualification.

This stage is inventory only. It does not adjudicate exact reuse automatically.

## Frozen input integrity gate

The collector must first verify the fresh manifest at:

D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json

SHA-256 exactly equals:

706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7

If not, D0 stops before provenance inventory.

## Bounded search roots

Default roots:

- D:\WORK\RESEARCH\7.Image2Asset
- D:\I2A\models
- D:\I2A\r1-xpu

The collector records candidate historical source/config files, model/checkpoint files, run/source archives and text lines containing reconstruction provenance signals.

It does not scan the full drives.

## Scientific boundary

The collector may list/hash source/config/model/archive files and may read source/config text for provenance keywords.

It must not extract run archives, load a model, invoke TripoSR, run Blender reconstruction/quality rendering, read review labels, inspect GT utility metrics, or open holdout data.

Directories such as evidence, inputs, results and artifacts are excluded from source-text inspection; label/review/holdout directories are skipped.

## Output

r2_10_d0_historical_pipeline_provenance.json

The inventory reports current repo HEAD, fresh-manifest integrity, candidate source/config paths and hashes, checkpoint/model candidates and hashes, historical archive candidates and hashes, text provenance hits, and fail-closed governance flags.

The collector inventory verdict is only D0_PROVENANCE_INVENTORY_COLLECTED.

Independent review must assign one of:

- HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE
- HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE
- HISTORICAL_PIPELINE_CHANGED_REQUIRES_QUALIFICATION

## Workstation command

PowerShell:

cd D:\WORK\RESEARCH\7.Image2Asset\Image2Asset
git pull origin main
.\RUN_R2_10_D0_HISTORICAL_PIPELINE_AUDIT_WINDOWS.ps1

Return the generated JSON report; no large model or run archive is required.
