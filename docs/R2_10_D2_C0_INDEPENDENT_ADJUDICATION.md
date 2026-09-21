# R2.10-D2-C0 — Independent Adjudication

Status: **PASS / FRESH D2-C ELIGIBLE / COMPOSITION STILL LOCKED**

## Bound qualification evidence

- C0 result report SHA-256:
  `8ef6dbbc70aa5ffaff322bf2e2d795407cbc39536cd621af5930361cc571f8e1`
- verdict:
  `D2_C0_XFEAT_COMPATIBILITY_QUALIFICATION_PASS`
- historical pair rows: 3,120
- historical cases: 120
- views per case: 26
- max coverage formula absolute difference: 0.0
- max view-score formula absolute difference: 0.0
- case-score mismatches: 0
- best-view mismatches: 0
- metadata mismatches: 0
- qualified adapter Git blob:
  `7b7468f2ca03aa1cd333907d73887c76533cfc5e`

The C0 report records zero fresh100 access, zero model load, zero XFeat extraction, and no labels/GT/ECDF/joint-score/holdout access.

## Decision

C0 independently demonstrates that the fresh-cohort adapter preserves the frozen historical XFeat scoring semantics while parameterizing cohort cardinality only and removing historical feasibility censoring.

Authorize exactly one **D2-C fresh100 raw XFeat extraction/scoring** attempt under the qualified adapter blob.

D2-C remains feature generation only. Low-match or zero-match cases must remain in the exact 100-case cohort and receive their frozen structural score. No case may be removed, replaced, retried selectively or failed because of weak XFeat correspondence.

ECDF/rank transform, DINO/XFeat fusion, joint score, labels, GT utility, threshold selection and holdout100 remain forbidden.
