# R2.10-D2-E — Formal Execution Adjudication

Status: **DETERMINISTIC CONJUNCTIVE COMPOSITION PASS / INDEPENDENT JOINT-PLANE AUDIT REQUIRED**

## Bound workstation evidence

- result report SHA-256:
  `781f64cd8e98f5e0de2eec64adab42b62dce9414d3b07730d6fa8ddd1cab9cde`
- status: `COMPLETE`
- verdict: `D2_E_DETERMINISTIC_CONJUNCTIVE_COMPOSITION_PASS`
- candidate: `PO-DINO-XFEAT-CONJ-v1`
- composition rule: `joint_score=min(dino_rank,xfeat_rank)`
- cases: 100
- joint CSV SHA-256:
  `4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66`
- joint score-set SHA-256:
  `1eecdb59755745cda65bc015028367828b03a97538e769c4dcb67b0c2cef3831`
- full joint-plane SHA-256:
  `cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520`
- provenance JSON SHA-256:
  `32b9e29e5d25422931c647247c24416663e3aa07de1c1c4f5a9d1afb6db5b58a`
- joint score range:
  `[0.0, 0.9333333333333333]`
- bottleneck counts:
  - DINO: 92
  - XFeat: 7
  - BOTH: 1

## Governance

The result records no model load, specialist scoring, ECDF recomputation, alternate fusion search, labels, GT utility, threshold selection, risk-budget evaluation or holdout access.

Label evaluation, threshold selection and risk-budget evaluation remain unauthorized.

## Adjudication

`D2_E_DETERMINISTIC_CONJUNCTIVE_COMPOSITION_PASS_PENDING_INDEPENDENT_JOINT_AUDIT`

The one-shot D2-E authorization is consumed and disabled. No composition rerun is authorized.

## Next gate

Run a zero-model independent joint-plane audit that recomputes the exact candidate score from the two formally closed rank planes:

`joint_score = min(dino_rank,xfeat_rank)`

The auditor must independently verify exact frozen rank-string preservation, bottleneck attribution, case order/metadata and both canonical joint digests without importing the D2-E runner.

PASS makes D2-E formal-close eligible only. It does not authorize label evaluation, threshold search, product-risk adjudication or holdout.
