# R2.10-D2-C — Formal Execution Adjudication

Status: **RAW XFEAT SCORING PASS / INDEPENDENT PAIR+SCORE-PLANE AUDIT REQUIRED**

## Bound workstation evidence

- D2-C result SHA-256:
  `9334aedf51548c979c8f79240723af8a45aac0cc88978478ca8b78d77235c7be`
- status: `COMPLETE`
- verdict: `D2_C_RAW_XFEAT_SCORING_PASS`
- cases: 100
- views per case: 26
- pair rows: 2,600
- low-match cases (<8 max mutual matches): 12
- raw pair CSV SHA-256:
  `d9c868f04f560e6c87fc9774c5fa16dd350819c973dc11dbab4de1f27adc2df6`
- diagnostic CSV SHA-256:
  `ba0b46b70fa60d3459d06aa176607389304bf2d808d979e9144c1b6f3048072a`
- raw score CSV SHA-256:
  `473b29fb8757771f6327021ed1c21b7e1ff9750209175692cdb4e700c9aef16b`
- provenance JSON SHA-256:
  `03177c0b343e04c79251a27223b1ec82887480c18cc1d1d1a543b4991572f2da`
- raw pair-set SHA-256:
  `29027c8699a757b5f396a60413d143f62b5a63bdbe82cd76cbb322a6f4e80dbe`
- raw XFeat score-set SHA-256:
  `6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82`
- raw score range:
  `[0.05117556175948297, 0.359661562043641]`

## Governance

The result explicitly records:

- no case censoring;
- no selective retry;
- no ECDF;
- no XFeat or DINO rank;
- no joint score;
- no review labels;
- no GT utility;
- no threshold selection;
- no holdout access.

The 12 low-match cases were retained as required.

## Adjudication

`D2_C_RAW_XFEAT_SCORING_PASS_PENDING_INDEPENDENT_PAIR_SCORE_AUDIT`

The one-shot D2-C authorization is consumed and disabled. No XFeat rerun is authorized.

## Next gate

Run a zero-model independent audit over pair CSV, diagnostic CSV, case-score CSV, provenance and result.

The audit must independently recompute the frozen XFeat formula and case-selection tie-break from raw pair evidence. It must not import the qualified adapter or load XFeat/Torch.

PASS makes D2-C close-eligible only. ECDF/rank and conjunctive composition remain separately gated.
