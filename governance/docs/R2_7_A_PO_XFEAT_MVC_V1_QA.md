# R2.7-A — PO-XFEAT-MVC-v1 QA

Status: **PRE-RUN QA CONTRACT**

Date: 2026-09-20

QA establishes implementation integrity only; QA PASS is not a scientific candidate PASS.

Required checks:

- candidate contract is frozen and XFeat-only;
- XF0 result/provenance are validated before scoring;
- exact 120 × 26 = 3120 pair rows are required;
- duplicate (review_id, view_id) rows fail closed;
- mutual_matches must not exceed either keypoint count;
- median cosine must be finite when matches exist;
- score generation contains no label access, DINO input, GT metric input, or holdout input;
- case score is exactly max of the 26 frozen view scores;
- deterministic tie-break is frozen;
- labels are attached only after the unlabeled score/provenance files are written;
- evaluator is unchanged QG-TARGET-EVAL-v1.0;
- adjudicator maps only the frozen group-discrimination boolean to PASS/FAIL;
- holdout100 remains SEALED.

Required CI:

```text
Python compile
R2.7-A contract tests
existing quality-gate evaluator tests
```
