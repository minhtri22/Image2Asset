# R2.10-D2-E — Deterministic Conjunctive Composition Only

Status: **FROZEN / ONE-SHOT AUTHORIZED / LABEL-FREE**

## Scientific purpose

Materialize the preregistered candidate score for `PO-DINO-XFEAT-CONJ-v1` only after both specialist raw planes and both frozen-ECDF rank planes are independently closed.

Frozen candidate equation:

`joint_score = min(dino_rank, xfeat_rank)`

No learned weights, no score search, no threshold search and no current-label fitting are permitted.

## Frozen inputs

Fresh cohort manifest SHA-256:

`706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`

D2-D independent audit SHA-256:

`5b3068b6cab1c8c870ea02d63a6b3ba4877496019daa2bc9881a4657e96bfbed`

DINO rank plane:

- CSV SHA-256: `462d72ffe84bcd5fe10a7300827633c773b7efe180e087af0f93f7500da552d0`
- rank-set SHA-256: `2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212`

XFeat rank plane:

- CSV SHA-256: `c33bb6d713ee72b5ef32f60d56dd51e47e3622264c49359ee8af90fc18025a2e`
- rank-set SHA-256: `a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3`

Candidate preregistration source:

`docs/R2_10_A_CONJUNCTIVE_CANDIDATE_PROTOCOL.md`

## Exact composition rule

For every case in exact fresh-manifest order:

1. require DINO/XFeat case/review/object/outer-fold metadata identity;
2. parse each frozen ECDF rank and require finite `[0,1]`;
3. if `dino_rank < xfeat_rank`, joint score is the exact DINO rank string and bottleneck = `DINO`;
4. if `xfeat_rank < dino_rank`, joint score is the exact XFeat rank string and bottleneck = `XFEAT`;
5. if equal, joint score uses that exact shared rank string and bottleneck = `BOTH`.

This preserves the exact already-audited rank serialization rather than introducing a new floating-point formatting layer.

## Output

Exactly one 100-row file:

`r2_10_d2_e_joint_scores.csv`

Columns:

- review_id
- case_id
- object_id
- dino_rank
- xfeat_rank
- joint_score
- bottleneck
- outer_fold

Also write provenance and canonical hashes.

Canonical joint score-set digest:

`SHA256(case_id NUL joint_score newline)`

Canonical composed-plane digest:

`SHA256(case_id NUL dino_rank NUL xfeat_rank NUL joint_score NUL bottleneck newline)`

## Forbidden

- any model load or specialist scoring;
- ECDF recomputation/refit;
- alternate fusion rules;
- weights or weighted sums;
- threshold selection;
- publish/reject decision;
- product-risk adjudication;
- review labels;
- GT utility;
- holdout100.

A D2-E execution PASS does not authorize label evaluation. The joint-score plane must first pass an independent composition audit.
