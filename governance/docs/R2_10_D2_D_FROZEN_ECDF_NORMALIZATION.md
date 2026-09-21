# R2.10-D2-D — Frozen ECDF Normalization Only

Status: **FROZEN / ONE-SHOT AUTHORIZED / NO JOINT COMPOSITION**

## Purpose

Transform each already-closed raw specialist plane into its preregistered empirical-rank plane using the frozen unlabeled R2.10-A ECDF reference.

This stage is a deterministic normalization step, not candidate evaluation.

## Frozen raw inputs

DINO:

- raw CSV SHA-256:
  `9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93`
- raw score-set SHA-256:
  `e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88`
- independent audit SHA-256:
  `491e893e9d9ec4e07d4d15e1cc38b7976c30c2b53b46bde281db28c524285660`

XFeat:

- raw CSV SHA-256:
  `473b29fb8757771f6327021ed1c21b7e1ff9750209175692cdb4e700c9aef16b`
- raw score-set SHA-256:
  `6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82`
- independent audit SHA-256:
  `d97a7c93cf60b6b3f9c2ace9b6f1785bcfbc24efa5a4718f7742033094d3da6d`

Both must match the exact 100-case fresh manifest order.

## Frozen ECDF reference

Artifact:

`evidence/r2_10_a/ECDF_REFERENCE.json`

Exact Git blob:

`3459bf51b8c0656e831902909ea5e7d86f9647e2`

The artifact contains exactly 120 sorted DINO values and exactly 120 sorted XFeat values, generated label-free before fresh-development candidate scoring.

Frozen definition:

`F_ref(s) = (count(ref < s) + 0.5 * count(ref == s)) / 120`

No reference update, refit, interpolation, smoothing, learned calibration, percentile-library substitution or current-fresh-data fitting is permitted.

## Output separation

Write two independent artifacts:

1. `r2_10_d2_d_dino_rank.csv`
2. `r2_10_d2_d_xfeat_rank.csv`

Each contains the exact case metadata/order, exact raw score string, and one ECDF rank.

Do not create a file containing both ranks on the same row in D2-D. This prevents accidental conjunctive composition before normalization evidence is independently audited.

## Required implementation checks

- exact reference Git blob;
- exactly 120 finite sorted reference values per specialist;
- exact fresh manifest and raw CSV hashes;
- exact raw score-set digests;
- exact case order/metadata;
- finite raw scores;
- rank finite and within [0,1];
- deterministic boundary tests:
  - below reference minimum -> 0;
  - above reference maximum -> 1;
  - exact unique reference value -> `(index + 0.5)/120`;
  - synthetic duplicate tie -> exact midrank.

## Forbidden

- joint score;
- `min(dino_rank,xfeat_rank)`;
- combining the two rank planes into one case table;
- labels;
- GT utility;
- threshold selection;
- risk-budget evaluation;
- holdout100.

A D2-D PASS does not authorize composition. Both rank planes require an independent normalization audit first.
