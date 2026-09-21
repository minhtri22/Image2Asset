# R2.10-D2-D — Formal Execution Adjudication

Status: **FROZEN ECDF NORMALIZATION PASS / INDEPENDENT NORMALIZATION AUDIT REQUIRED**

## Bound workstation evidence

- D2-D result report SHA-256:
  `3a014da7344231a01959df4fbd4cf7bc579f3c969ef8bb545b7bd80d08fab9f5`
- status: `COMPLETE`
- verdict: `D2_D_FROZEN_ECDF_NORMALIZATION_PASS`
- cases: 100
- DINO rank CSV SHA-256:
  `462d72ffe84bcd5fe10a7300827633c773b7efe180e087af0f93f7500da552d0`
- DINO rank-set SHA-256:
  `2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212`
- XFeat rank CSV SHA-256:
  `c33bb6d713ee72b5ef32f60d56dd51e47e3622264c49359ee8af90fc18025a2e`
- XFeat rank-set SHA-256:
  `a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3`
- normalization provenance SHA-256:
  `5c01dfceb4e4341b7a9598b20fb6f6732be33ecd25daad2efa3024d6c2d52ab2`
- DINO rank range: `[0.0, 0.975]`
- XFeat rank range: `[0.0, 1.0]`

The result binds the already-audited DINO/XFeat raw planes and exact frozen ECDF reference blob:

`3459bf51b8c0656e831902909ea5e7d86f9647e2`

## Governance

The result records:

- no ECDF refit;
- no joint-score computation;
- no combined rank table;
- no review labels;
- no GT utility;
- no threshold selection;
- no holdout access.

Joint score and label evaluation remain unauthorized.

## Adjudication

`D2_D_FROZEN_ECDF_NORMALIZATION_PASS_PENDING_INDEPENDENT_AUDIT`

The one-shot D2-D authorization is consumed and disabled. No normalization rerun is authorized.

## Next gate

Run an independent zero-model normalization audit. It must recompute all 200 ECDF ranks directly from the formally closed raw score planes and the frozen 120-row reference arrays, without importing the D2-D runner.

PASS makes D2-D close-eligible only. It does not authorize conjunctive composition.
