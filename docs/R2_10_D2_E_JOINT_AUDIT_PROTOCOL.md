# R2.10-D2-E — Independent Joint-Plane Audit

Status: **FROZEN / ZERO-MODEL / ZERO-EVALUATION**

## Frozen evidence

D2-E result SHA-256:

`781f64cd8e98f5e0de2eec64adab42b62dce9414d3b07730d6fa8ddd1cab9cde`

Joint CSV SHA-256:

`4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66`

Joint score-set SHA-256:

`1eecdb59755745cda65bc015028367828b03a97538e769c4dcb67b0c2cef3831`

Joint plane SHA-256:

`cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520`

Provenance SHA-256:

`32b9e29e5d25422931c647247c24416663e3aa07de1c1c4f5a9d1afb6db5b58a`

Closed rank planes:

- DINO CSV SHA-256:
  `462d72ffe84bcd5fe10a7300827633c773b7efe180e087af0f93f7500da552d0`
- DINO rank-set SHA-256:
  `2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212`
- XFeat CSV SHA-256:
  `c33bb6d713ee72b5ef32f60d56dd51e47e3622264c49359ee8af90fc18025a2e`
- XFeat rank-set SHA-256:
  `a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3`

D2-D independent normalization audit SHA-256:

`5b3068b6cab1c8c870ea02d63a6b3ba4877496019daa2bc9881a4657e96bfbed`

## Independent composition

For each exact case in fresh-manifest order:

- parse DINO and XFeat ranks and require finite [0,1];
- independently choose numeric minimum;
- preserve the exact selected frozen rank string;
- assign bottleneck:
  - DINO if DINO rank is lower;
  - XFEAT if XFeat rank is lower;
  - BOTH if numerically equal, with identical frozen rank strings required.

The auditor must not import `run_d2_e_joint_composition.py`.

## Required checks

1. exact D2-E result identity and PASS verdict;
2. D2-E one-shot authorization is consumed;
3. exact D2-D independent-audit binding;
4. exact fresh100 manifest identity;
5. exact DINO/XFeat rank CSV hashes and canonical rank-set digests;
6. exact joint CSV/provenance hashes;
7. exactly 100 rows in all three case planes;
8. exact fresh-manifest case order;
9. exact review/case/object/outer-fold metadata agreement;
10. exact rank strings in joint CSV equal the closed specialist rank-plane strings;
11. independently recompute all 100 joint scores and require exact joint-score strings;
12. independently recompute all 100 bottleneck labels;
13. bottleneck counts reproduce DINO=92 / XFeat=7 / BOTH=1;
14. recompute canonical joint score-set digest;
15. recompute canonical full joint-plane digest;
16. recompute joint score min/max;
17. provenance binds candidate/rule/rank planes/joint artifacts and confirms zero evaluation;
18. result governance and all downstream authorization locks remain false.

## Forbidden

- importing D2-E runner;
- model or specialist scoring;
- ECDF recomputation/refit;
- alternate fusion;
- labels;
- GT utility;
- threshold selection;
- publish/reject decisions;
- risk-budget evaluation;
- holdout100.

PASS only makes D2-E formal-close eligible.
