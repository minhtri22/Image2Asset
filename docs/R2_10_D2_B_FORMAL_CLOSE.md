# R2.10-D2-B — Formal Close

Status: **FORMALLY CLOSED / RAW DINO SCORE-PLANE EVIDENCE PASS**

## Bound evidence

- D2-B result SHA-256:
  `a21540780faf898862cfb41d6cdc41b09baf14beb8bd722833b2ee52a4920cd3`
- independent score-plane audit SHA-256:
  `491e893e9d9ec4e07d4d15e1cc38b7976c30c2b53b46bde281db28c524285660`
- audit verdict:
  `D2_B_INDEPENDENT_RAW_DINO_SCORE_PLANE_AUDIT_PASS`
- cases verified: 100 / 100
- checks: 7 PASS / 0 FAIL
- raw score CSV SHA-256:
  `9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93`
- provenance JSON SHA-256:
  `04c17e39579f3bff12dd295b4cce4ddaabfe1a682af1ba374cb216418745f8e9`
- canonical raw-DINO score-set SHA-256:
  `e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88`

## Governance close

The independent audit loaded no model and performed no DINO/XFeat scoring. It confirmed no ECDF/rank, joint score, review labels, GT utility, threshold selection or holdout access.

D2-B one-shot authorization remains consumed. Further DINO scoring is forbidden absent a new protocol.

## Next gate

D2-C cannot directly execute the historical R2.6-XF0 / R2.7-A scripts because those scripts encode historical-study cardinalities (120 cases / 3,120 pairs) and the historical XF0 mechanical-feasibility adjudication.

Fresh candidate scoring must not drop or fail a case merely because XFeat correspondence is weak; weak correspondence is itself valid low structural evidence.

Therefore the next stage is **R2.10-D2-C0 — XFeat Fresh100 Compatibility Qualification**, zero-fresh and zero-model. Only after C0 PASS and independent adjudication may D2-C fresh XFeat execution be authorized.
