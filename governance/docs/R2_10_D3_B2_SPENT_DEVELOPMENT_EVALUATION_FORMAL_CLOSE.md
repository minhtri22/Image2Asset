# R2.10 D3-B2 Spent-Development Evaluation — Formal Close

**Date:** 2026-09-23  
**Verdict:** `D3_B2_REPRESENTATION_COMPLEMENTARITY_NOT_SUPPORTED`

## Exact returned result

- file: `evidence/r2_10/d3/b2/d3_b2_evaluation_result.json`
- returned SHA-256: `a3b732287e753962ef58fa5bffda5bb275b5153e054e0de223171f25e3a404ca`
- exact bytes: 3601
- activation commit: `0dbceab687755f69f25f1efaec6fad807c819cf9`
- active authorization blob: `646b724a746dc9e13942d8a326d04e381646cad9`
- frozen scope-lock: `fd63e3024356e620b1aeb2b791966f01dd4c3c1b`
- evaluator: `95bdf31430154a4507a0b7639f8113945537308e`
- launcher: `cb560460375389e110a90bdbe3cffbe56db00b55`

## Gate adjudication

### Arm A

- `C_cross = 0.6029506093649776`
- `Delta = +0.07977870429762668`
- paired bootstrap 95% CI = `[-0.050928901524695036, 0.2271428394690543]`
- D3-A2 Delta = `-0.10823594880356147`
- D3-A3 Delta = `+0.24247635425623387`
- `C_same = 0.7370689655172413`
- PASS: G1, G2, G3, G6
- FAIL: G4, G5
- survivor = false

### Arm B

- `C_cross = 0.599903784477229`
- `Delta = +0.07673187940987813`
- paired bootstrap 95% CI = `[-0.014163487455229292, 0.1870355061184612]`
- D3-A2 Delta = `-0.04424040066777957`
- D3-A3 Delta = `+0.18830610490111782`
- `C_same = 0.7456896551724138`
- PASS: G1, G2, G3, G6
- FAIL: G4, G5
- survivor = false

### Arm C

- `C_cross = 0.5559653624118024`
- `Delta = +0.03279345734445149`
- paired bootstrap 95% CI = `[-0.07899654310899924, 0.16565099023114294]`
- D3-A2 Delta = `-0.09376739009460211`
- D3-A3 Delta = `+0.1281169389509888`
- `C_same = 0.75`
- PASS: G1, G2, G6
- FAIL: G3, G4, G5
- survivor = false

## Scientific interpretation

All three representation-level arms improve pooled cross-object concordance over CONTROL to some degree, and all preserve same-object ordering under G6.

However, none passes the preregistered transportability evidence requirements:

1. every bootstrap lower bound crosses zero (G4 failure);
2. every arm has negative Delta on D3-A2 while positive Delta on D3-A3 (G5 failure);
3. Arm C also misses the minimum pooled Delta of 0.05 (G3 failure).

Therefore the frozen D3-B2 hypothesis is **not supported on this spent-development plane**.

This does not establish that representation complementarity is impossible in general. It establishes that the three preregistered CSP-14 fusion mechanisms do not survive the frozen D3-B2 development gates.

## Governance consequence

There is no development survivor.

Therefore:

- no fresh confirmation is opened;
- no threshold/product-risk work is opened;
- holdout100 remains SEALED;
- no same-plane arm mutation, orientation change, normalization repair, fourth arm, or metric reinterpretation is permitted;
- no tie-break is applicable because zero arms survive.

D3-B2 is formally closed at this result.
