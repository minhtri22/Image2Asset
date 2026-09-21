# R2.10-D2-D — Formal Close

Status: **FORMALLY CLOSED / FROZEN ECDF NORMALIZATION EVIDENCE PASS**

## Bound evidence

- D2-D execution result SHA-256:
  `3a014da7344231a01959df4fbd4cf7bc579f3c969ef8bb545b7bd80d08fab9f5`
- independent normalization-audit SHA-256:
  `5b3068b6cab1c8c870ea02d63a6b3ba4877496019daa2bc9881a4657e96bfbed`
- audit verdict:
  `D2_D_INDEPENDENT_FROZEN_ECDF_NORMALIZATION_AUDIT_PASS`
- DINO cases verified: 100 / 100
- XFeat cases verified: 100 / 100
- DINO max rank abs diff: 0.0
- XFeat max rank abs diff: 0.0
- checks: 8 PASS / 0 FAIL
- canonical DINO rank-set SHA-256:
  `2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212`
- canonical XFeat rank-set SHA-256:
  `a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3`

The audit independently recomputed all 200 ranks from the two closed raw specialist planes and frozen ECDF reference Git blob:

`3459bf51b8c0656e831902909ea5e7d86f9647e2`.

## Governance close

The independent audit loaded no model, performed no specialist scoring, did not import the D2-D runner, did not refit ECDF, did not create a combined rank table or joint score, and did not access labels, GT utility, thresholds or holdout.

D2-D one-shot authorization remains consumed. Further normalization is forbidden absent a new protocol.

## Next gate

R2.10-D2-E may materialize exactly one deterministic conjunctive joint-score plane:

`joint_score = min(dino_rank, xfeat_rank)`

from the two formally closed rank planes.

D2-E remains label-free composition only. It may not evaluate thresholds, product risk, labels, GT utility or holdout.
