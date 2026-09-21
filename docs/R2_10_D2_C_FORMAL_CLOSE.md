# R2.10-D2-C — Formal Close

Status: **FORMALLY CLOSED / RAW XFEAT PAIR + SCORE-PLANE EVIDENCE PASS**

## Bound evidence

- D2-C result SHA-256:
  `9334aedf51548c979c8f79240723af8a45aac0cc88978478ca8b78d77235c7be`
- independent D2-C audit SHA-256:
  `d97a7c93cf60b6b3f9c2ace9b6f1785bcfbc24efa5a4718f7742033094d3da6d`
- audit verdict:
  `D2_C_INDEPENDENT_RAW_XFEAT_PAIR_SCORE_AUDIT_PASS`
- cases verified: 100 / 100
- pair rows verified: 2,600 / 2,600
- low-match cases retained: 12
- max coverage formula abs diff: 0.0
- max view-score formula abs diff: 0.0
- max case-score abs diff: 0.0
- best-view mismatches: 0
- metadata mismatches: 0
- checks: 8 PASS / 0 FAIL
- canonical raw pair-set SHA-256:
  `29027c8699a757b5f396a60413d143f62b5a63bdbe82cd76cbb322a6f4e80dbe`
- canonical raw-XFeat score-set SHA-256:
  `6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82`

## Governance close

The audit was zero-model and independently recomputed the frozen formula/tie-break without importing the qualified adapter. It confirmed no case censoring, selective retry, ECDF/rank, joint score, labels, GT utility, threshold selection or holdout access.

The one-shot D2-C authorization remains consumed. Further fresh XFeat scoring is forbidden absent a new protocol.

## Next gate

D2-D may apply the already-preregistered frozen empirical midrank CDF independently to the formally closed raw-DINO and raw-XFeat planes.

D2-D must emit two separate rank planes and must not compute, materialize or inspect `min(dino_rank,xfeat_rank)`.
