# R2.10 D3-B2 — Spent-Development Evaluation Authorization

**Date:** 2026-09-23  
**Status:** `SCOPE_AUTHORIZED / EVALUATOR BINDING REQUIRED / NO LABEL READ YET`

## Purpose

This authorization freezes the exact post-score-freeze D3-B2 development evaluation plane.

It does **not** read labels or private mappings and does not compute any metric in this step.

Phase-S has already been formally closed. Its A/B/C/CONTROL scores are immutable.

## Frozen score evidence

Exactly 200 cases / 20 original object clusters:

- A: `c0f8679d10069517c68a359f9a33c33c9cfefc6924630a9ac09a9b71fb02d85c`
- B: `d472d15cf2485bf601af4e775ee83b4e622ec42d2788ec23b2ab70f6a800fae2`
- C: `3249cd3dddc3ac5f084e4aa283ffdbca1a2eb381f2dd7dabd1ac218e05be0bbf`
- CONTROL: `1ef3b384e8fdc14feb83b7d88ea93c1afc29a4ebe059f48fbb0ff02c80c84190`

No score recomputation or mutation is authorized.

## Exact spent outcomes

### D3-A2

D3-A2 uses the preserved **diagnostic contaminated development labels** by explicit D3-B2 specification design. They are not confirmatory evidence.

- repo labels: `evidence/r2_10_d3_a2_assistant_review_diagnostic.csv`
- Git blob: `627e1547530e254c6519c3e553ab9c77a1a5347c`
- raw CSV SHA-256: `27d8f7146d8b99548c786b4cc8b62d01e453d6bfbc6b8f7c54f2ad09dab20e38`
- label-set SHA-256: `6f1faed4f9381b05b6a320d5b07622f5e779f8d70c4fbfdf9572e806aafdf72d`
- private mapping preferred path: `D:\I2A\r2_10_d3_a2_private\private_mapping.json`
- private mapping SHA-256: `ea85b0c00fc5741bb4d964d48e8f747c9100b5df65141dc214386d65ac49a320`

### D3-A3

- repo labels: `evidence/r2_10/d3/a3/d3_a3_primary_review_labels.csv`
- Git blob: `1a6d7fa06c5e48e4ae3301a27b696feae6d6a833`
- raw CSV SHA-256: `9e8e65271ae3b4e142ad2d1ced4eab5d25ff3b8b03998350fc27b18e2b97bb6d`
- label-set SHA-256: `0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e`
- private mapping preferred path: `D:\I2A\r2_10_d3_a3_review_package\private\private_mapping.json`
- private mapping SHA-256: `b30c53d62c721e5bc5a8a657409b427a2341c1e28982bac29efc04dcf8dc9e9a`

A preferred local mapping path may be replaced only by a file with the exact frozen SHA-256. Mapping may never be inferred from row order.

Utility:

- reject = 0
- borderline = 1
- accept = 2

## Primary metric

`cross_object_ordinal_pairwise_concordance`

Use unordered case pairs only.

A pair is eligible iff:

1. the **original** `<cohort>::<object_id>` differs; and
2. utilities differ.

Contribution:

- correct score direction = 1;
- score tie = 0.5;
- wrong direction = 0.

Higher score = higher utility remains frozen.

## Bootstrap clarification — now frozen before outcomes

The specification fixed 10,000 paired object-cluster bootstrap resamples and seed `2026092301`, but did not explicitly say whether duplicate draws should be treated as fictitious new cluster identities.

This authorization resolves that ambiguity **before any label join**.

Exact semantics:

1. original 20 cluster order = first occurrence in frozen score plane;
2. RNG = `numpy.random.Generator(numpy.random.PCG64(2026092301))`;
3. each replicate draws 20 cluster indices with replacement;
4. draws are converted to multiplicity weights `w_c` on the **original cluster identities**;
5. repeated draws do not create new object identities;
6. cross-object pairs still require different original cluster identities;
7. eligible pair weight = `w_i * w_j`;
8. arm and CONTROL use identical multiplicities;
9. no invalid replicate may be dropped/redrawn;
10. percentile CI uses `numpy.quantile(..., [0.025,0.975], method="linear")`.

This preserves the scientific estimand: transport across original object clusters.

## Gates

The evaluator must adjudicate exactly B2-G1..G6:

- G1 integrity;
- G2 `C_cross > 0.5`;
- G3 `Delta >= 0.05`;
- G4 bootstrap lower CI > 0;
- G5 positive arm-control cross-object delta separately in D3-A2 and D3-A3;
- G6 same-object concordance no worse than CONTROL minus 0.05.

No secondary metric may rescue a failed primary gate.

## Execution state

This document authorizes and freezes the **evaluation scope**, but label access is not active yet.

Current:

- `evaluation_scope_authorized = true`
- `evaluation_execution_authorized = false`
- labels read = false
- private mappings read = false
- metrics computed = false
- holdout100 = SEALED

## Next bounded step

Implement one exact evaluator/launcher and zero-science QA it using synthetic score planes, labels and mappings only.

Only after QA PASS may a governance-only activation bind those exact blobs and set `evaluation_execution_authorized=true`.

That activation may not alter any score, label/mapping identity, metric, bootstrap rule, gate or selection rule.
