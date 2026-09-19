# R2.1-A.d Analysis

## Result
**FAIL_SILHOUETTE_FAMILY**

R2.1-A.c canonical silhouette used a fixed diagonal render camera and was confounded by source-view mismatch.

### View-normalization test
```text
A.c M1 canonical validation AUC      0.6308
A.d M1 multiview validation AUC      0.5000
delta                                -0.1308

A.c M1 canonical calibration LOOO    0.5748
A.d M1 multiview calibration LOOO    0.5705
delta                                -0.0043
```

### Incremental value over current baseline
```text
M0 validation AUC                    0.8846
M2d validation AUC                   0.8538
delta                                -0.0308

M0 calibration LOOO                  0.6891
M2d calibration LOOO                 0.6795
delta                                -0.0096

validation balanced-accuracy delta   -0.0500
validation reject-recall delta       -0.1000
```

## Decision
reject silhouette family for current quality gate and move to one salient-part-sensitive hypothesis.

No reconstruction, label, baseline metric, split, or holdout was changed.
`holdout100` remains sealed.
