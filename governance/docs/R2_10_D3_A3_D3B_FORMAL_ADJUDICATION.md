# R2.10-D3-A3-D3-B — Formal Adjudication

Date: 2026-09-22

Status: **FORMALLY CLOSED — DISCRIMINATION_NOT_SUPPORTED**

The frozen candidate `PO-DINO-XFEAT-CONJ-v1` was scored on the fresh D3-A3 exact100 cohort and evaluated only after the score plane was frozen.

Workstation D3-B result SHA-256:

`f4a312364302d39313f33555777e5c780e79df219b53cc8bcd73038bcc69003d`

Frozen candidate score CSV SHA-256:

`0dd7921e81b3a93e0e1da622814f5061850a1a696855405c0824f2c07b20f265`

Joint score-set SHA-256:

`4d5d49d19089c3475d0ae2733350fa4cacb132076de5bd2d7c3688d0d8a6ff25`

Joint plane SHA-256:

`da70780e95dbbf49d51931464253a77c5aeaea4e0f71aaff305528c9eb462d87`

## Preregistered primary result

- ordinal pairwise concordance: **0.36749399519615694**
- eligible utility-different pairs: 1,249
- concordant: 450
- discordant: 781
- score ties: 18
- object-cluster bootstrap 95% CI: **[0.14552810646671965, 0.6554072880257071]**
- whole-object label-profile permutation one-sided p: **0.8095190480951905**

The preregistered support rule required all of:

1. point estimate > 0.5;
2. cluster-bootstrap lower 95% bound > 0.5;
3. one-sided cluster permutation p <= 0.05.

None of these support conditions is satisfied.

Secondary descriptive metrics also point in the same non-supporting direction:

- AUC accept vs rest: 0.28210526315789475
- AUC nonreject vs reject: 0.3712624584717608

These secondary metrics are descriptive only and do not alter the primary adjudication.

## Scientific consequence

The candidate is closed on this confirmatory cohort without same-cohort rescue.

The following remain **not authorized**:

- post-hoc orientation flip;
- alternate fusion search;
- ECDF refit;
- threshold selection;
- product-risk qualification;
- holdout opening.

R2.10-D3-C product-risk qualification remains blocked because D3-B did not PASS.

A read-only exploratory failure-decomposition study may use the already-frozen D3-A3 score plane and labels to understand mechanism and inform a **future candidate that must be validated on fresh evidence**. Such decomposition cannot retroactively rescue `PO-DINO-XFEAT-CONJ-v1` on D3-A3.

`holdout100 = SEALED`.
