# Image2Asset R2.1-B — Visible Part-Topology Adequacy

R2.1-A is closed: global silhouette features did not improve the current quality gate.

R2.1-B tests one new hypothesis only:

> Local visible part/topology preservation can detect reject-worthy failures such as missing handles, holes, protrusions, branches, or thin parts that global surface metrics miss.

## Repository workflow

This repository is now the canonical source handoff point from **R2.1-B forward**.

Initial clone:

```powershell
git clone https://github.com/minhtri22/Image2Asset.git
cd Image2Asset
```

For later experiment packages and fixes:

```powershell
git pull origin main
```

Large datasets, model caches, GLBs, historical run ZIPs, and local evidence remain outside Git. See `docs/REPOSITORY_SYNC_STATUS.md`.

## Frozen inputs

- same 120 reviewed cases;
- same 4 global 3D metrics;
- same calibration/validation split;
- same existing `final.glb` artifacts;
- exact `mv_best_direction` per case from the completed R2.1-A.d;
- holdout100 remains sealed.

## Added features

- hole-count delta;
- hole-area delta;
- skeleton endpoint delta;
- skeleton branch delta;
- normalized skeleton-length delta;
- multi-scale erosion area-survival delta;
- multi-scale erosion component delta;
- concavity delta.

## Models

- M0: 4 global 3D metrics.
- M1b: part-topology only.
- M2b: combined.

## Run

```powershell
.\RUN_R2_1_B_WINDOWS.ps1 `
  -DatasetRoot "D:\I2A\r2-ycb" `
  -CalibrationZip "D:\WORK\RESEARCH\7.Image2Asset\runs\image2asset_implementation_v2.0.3-r2\r2-results-20260918-033113-xpu-calibration400.zip" `
  -ReplayZip "D:\WORK\RESEARCH\7.Image2Asset\runs\image2asset_implementation_v2.0.4-r2\r2-results-20260918-130914-xpu-replay4.zip"
```

No TripoSR inference is run.

## Evidence returned after a workstation run

Expected small result files:

- `part_topology_features.csv`
- `feature_provenance.json`
- `model_comparison.csv`
- `univariate_diagnostics.csv`
- `R2_1_B_VERDICT.json`
- `R2_1_B_ANALYSIS.md`
- `lineage_append_r2_1_b.md`

These can be sent back in chat or committed as a small evidence snapshot. Do not commit large GLB/dataset/model artifacts.

If R2.1-B fails, the package deliberately stops. It does not automatically open another metric family.

## Rasterization contract

Part-topology is measured from exact orthographic triangle-union silhouettes of `final.glb`; no stochastic surface sampling is used.

## Source-mask contract

The source silhouette is **not re-segmented from RGB**. It is read from the alpha channel of:

`<DatasetRoot>\staged500\images\<case_id>.png`

This is the same official YCB clean-segmentation contract used by R2 staging. RGB thresholding is forbidden because it can create false holes when object pixels resemble the neutral background.
