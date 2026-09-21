# R2.10-D2-D — Independent Frozen-ECDF Normalization Audit

Status: **FROZEN / ZERO-MODEL / NO-JOINT**

## Frozen evidence

D2-D result SHA-256:

`3a014da7344231a01959df4fbd4cf7bc579f3c969ef8bb545b7bd80d08fab9f5`

DINO rank CSV SHA-256:

`462d72ffe84bcd5fe10a7300827633c773b7efe180e087af0f93f7500da552d0`

DINO rank-set SHA-256:

`2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212`

XFeat rank CSV SHA-256:

`c33bb6d713ee72b5ef32f60d56dd51e47e3622264c49359ee8af90fc18025a2e`

XFeat rank-set SHA-256:

`a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3`

Provenance SHA-256:

`5c01dfceb4e4341b7a9598b20fb6f6732be33ecd25daad2efa3024d6c2d52ab2`

Frozen ECDF reference Git blob:

`3459bf51b8c0656e831902909ea5e7d86f9647e2`

## Independent formula

For each specialist and each raw score `s`:

`F_ref(s) = (count(ref < s) + 0.5 * count(ref == s)) / 120`

The auditor implements this independently with lower/upper binary-search boundaries. It must not import `run_d2_d_ecdf_normalization.py`.

## Required checks

1. exact D2-D result/artifact hashes;
2. exact consumed D2-D authorization;
3. exact D2-B and D2-C independent-audit bindings;
4. exact fresh100 manifest identity;
5. exact raw DINO and raw XFeat CSV hashes and canonical raw score-set digests;
6. exact frozen ECDF Git blob and label-free/no-refit provenance;
7. exactly 120 finite sorted reference values for each specialist;
8. deterministic mathematical guards:
   - below minimum = 0;
   - above maximum = 1;
   - exact unique/tied value = exact empirical midrank;
   - synthetic duplicate tie = exact midrank;
9. exactly 100 rows in each separate rank plane, exact fresh-manifest order;
10. rank schemas contain one specialist rank only; no second-specialist/joint column;
11. raw score strings in rank planes exactly equal the corresponding raw CSV score strings;
12. exact case/review/object/outer-fold/best-view metadata preservation;
13. independently recompute all 100 DINO ranks and all 100 XFeat ranks;
14. exact rank-string parity with the emitted CSVs;
15. recompute DINO and XFeat rank-set SHA-256 values;
16. recompute rank minima/maxima and match the result;
17. provenance confirms no refit/joint/combined table/labels/GT/threshold/holdout;
18. result governance and downstream locks remain false.

## Forbidden

- importing the D2-D runner;
- model inference;
- recomputing DINO/XFeat raw features;
- combining the two rank planes into one case table;
- joint score;
- `min(dino_rank,xfeat_rank)`;
- labels;
- GT utility;
- threshold/risk-budget evaluation;
- holdout100.

PASS only makes D2-D formal-close eligible.
