# R2.1-B Plan — Visible Part-Topology Adequacy

## Project need

Image2Asset needs a production quality gate that rejects 3D assets which are structurally unusable even when global surface metrics look acceptable.

R2.1-A tested global silhouette similarity and failed to provide incremental value.

R2.1-B tests one different hypothesis only:

> Local visible part/topology preservation (holes, branch-like protrusions, thin-part survival) captures reject-worthy failures that global 3D distance metrics miss.

## Frozen

- 120 reviewed utility labels.
- 4 existing global 3D metrics.
- calibration/validation split.
- existing `final.glb` artifacts.
- R2.1-A.d best-view direction for every case.
- labels and all prior evidence.
- holdout100 remains sealed.

## Changed variable

Only the measurement feature family changes.

## Features

Measured on the source silhouette and the A.d-frozen best-view projected mesh silhouette:

1. hole-count delta;
2. hole-area fraction delta;
3. skeleton endpoint-count delta;
4. skeleton branch-cluster delta;
5. normalized skeleton-length log delta;
6. multi-scale erosion area-survival L1 difference;
7. multi-scale erosion component-count L1 difference;
8. concavity-ratio delta.

## Comparison

- M0: existing four 3D metrics.
- M1b: part-topology features only.
- M2b: M0 + part-topology.

Evaluation:
- calibration fit only;
- calibration leave-one-object-out AUC;
- validation AUC;
- validation balanced accuracy;
- validation reject recall.

## Predeclared verdict gate

PASS_PROMOTE:
- M2b validation AUC - M0 >= 0.03;
- M2b calibration LOOO AUC - M0 >= 0.02;
- and validation balanced accuracy >= +0.03 OR reject recall >= +0.10;
- M1b validation AUC >= 0.60.

FAIL_PART_TOPOLOGY:
- M2b validation AUC uplift <= 0.01;
- M2b calibration LOOO uplift <= 0.01;
- M1b validation AUC < 0.60.

Otherwise: INCONCLUSIVE.

No further metric family may be opened automatically after this run.

## Rasterization

Use direct orthographic triangle-fill from `final.glb` faces. Surface-point sampling is forbidden for topology features because sampling gaps can create false holes/branches.

## Source mask

Use only the staged RGBA alpha mask from `staged500/images`. Do not infer foreground from prepared RGB. This keeps R2.1-B inside the frozen `reconstruction-quality-conditioned-on-clean-segmentation` scope.
