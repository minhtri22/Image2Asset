# R2.1 Quality-Gate Strategy Review — QA

## Result

**PASS**

Executed before commit:

```text
review self-tests          9/9 PASS
Python compile             PASS
M0 calibration AUC         reproduced exactly
M0 validation AUC          reproduced exactly
M0 calibration LOOO AUC    reproduced exactly
holdout100 access          NO
new feature family         NO
```

The audit reproduces:

```text
calibration AUC        0.7884615384615384
validation AUC         0.8846153846153846
calibration LOOO AUC   0.6891025641025641
validation cross AUC   0.8986784140969163
LOOO cross AUC         0.6851642129105323
```

Scientific scope:

- uses only the frozen 120 reviewed rows already in Git;
- excludes borderline only where the existing binary M0 contract excludes it;
- adds no new quality feature;
- runs no reconstruction;
- accesses no dataset asset, GLB, or holdout;
- changes no frozen label;
- performs diagnostic decomposition only.

The resulting strategy decision is a governance/research-design decision, not a new model PASS.
