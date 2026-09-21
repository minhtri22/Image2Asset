# R2.10-D2-C — Independent Raw-XFeat Pair + Score-Plane Audit

Status: **FROZEN / ZERO-MODEL / INDEPENDENT FORMULA RECOMPUTE**

## Frozen evidence

Result SHA-256:

`9334aedf51548c979c8f79240723af8a45aac0cc88978478ca8b78d77235c7be`

Raw pair CSV SHA-256:

`d9c868f04f560e6c87fc9774c5fa16dd350819c973dc11dbab4de1f27adc2df6`

Diagnostic CSV SHA-256:

`ba0b46b70fa60d3459d06aa176607389304bf2d808d979e9144c1b6f3048072a`

Raw score CSV SHA-256:

`473b29fb8757771f6327021ed1c21b7e1ff9750209175692cdb4e700c9aef16b`

Provenance JSON SHA-256:

`03177c0b343e04c79251a27223b1ec82887480c18cc1d1d1a543b4991572f2da`

Raw pair-set SHA-256:

`29027c8699a757b5f396a60413d143f62b5a63bdbe82cd76cbb322a6f4e80dbe`

Raw XFeat score-set SHA-256:

`6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82`

## Independent recompute

From each raw pair row, the auditor independently computes:

`coverage_sym = mutual_matches / sqrt(source_keypoints * render_keypoints)`

for positive counts, otherwise 0.

For positive matches:

`view_score = coverage_sym * median_match_cosine`

and for zero matches:

`view_score = 0`.

For each exact case, select the best of the exact frozen 26 views with tie-break:

1. higher view score;
2. higher mutual match count;
3. higher median match cosine;
4. lexicographically smaller view ID.

The auditor must not import `xfeat_fresh_adapter.py`, `score_from_xf0.py`, Torch or XFeat.

## Required checks

1. exact result/artifact hashes;
2. exact fresh100 manifest identity and 100-case order;
3. exactly 2,600 unique case/view pair rows;
4. exact 26-view set for every case;
5. all raw keypoint/match counts non-negative and mutual matches do not exceed either keypoint count;
6. matched median cosine finite and in [-1,1];
7. independently recomputed diagnostic coverage/view-score agrees within 2e-15;
8. independently recomputed 100 case scores agree within 2e-15;
9. all best views reproduce exactly;
10. metadata/order/outer-fold reproduce exactly;
11. recompute low-match case count (<8 max mutual matches) = 12 without removing those cases;
12. recompute raw pair-set digest;
13. recompute raw XFeat score-set digest from exact serialized case-score strings;
14. provenance matches pinned XFeat commit/weights/top_k/threshold/device/formula and records no label/GT/holdout/composition;
15. result governance remains all locked.

## PASS gate

`D2_C_INDEPENDENT_RAW_XFEAT_PAIR_SCORE_AUDIT_PASS`

requires zero failed checks.

PASS closes only raw XFeat evidence; it does not authorize ECDF, rank transform, joint score, labels, GT, threshold selection or holdout.
