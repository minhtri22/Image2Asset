# R2.1-B Analysis

## Result
**INCONCLUSIVE**

```text
M0 validation AUC          0.8846
M1b validation AUC         0.5769
M2b validation AUC         0.9000

M0 calibration LOOO        0.6891
M2b calibration LOOO       0.5769

M2b-M0 validation AUC      +0.0154
M2b-M0 calibration LOOO    -0.1122
M2b-M0 val bal-accuracy    -0.1173
M2b-M0 reject recall       +0.1500
```

## Decision
do not promote; stop for explicit review before any further feature family.

R2.1-B changed only the measurement feature family and reused the exact best-view direction frozen by R2.1-A.d.
No reconstruction, labels, split, or holdout was changed.
