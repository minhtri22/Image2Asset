# R2.10-D3-A3-D3B Failure Decomposition — Formal Close

Date: 2026-09-22

Status: **FORMALLY CLOSED / EXPLANATORY DECOMPOSITION COMPLETE**

Workstation result SHA-256:

`ea3336b702033a00572fe769e089f95d776e9784696ee8b7e2bfbf158f6f8604`

Exact evidence file:

`evidence/r2_10/d3/a3/d3_b_failure_decomposition.json`

## Main finding

The failed global candidate is not simply "bad everywhere." It shows a strong split between **within-object utility ordering** and **cross-object calibration**.

For the conjunctive joint score:

- all-pairs concordance: `0.36749399519615694`
- same-object concordance: `0.7441860465116279`
- cross-object concordance: `0.33963886500429924`
- eligible pairs: 1,249 total; 1,163 cross-object

Thus about 93.1% of all utility-different pairs are cross-object, and those pairs dominate the global failure.

The same pattern appears in both components:

- DINO: same-object `0.5755813953488372`, cross-object `0.3030954428202923`
- XFeat: same-object `0.8023255813953488`, cross-object `0.3710232158211522`

XFeat preserves substantial within-object ordering, but neither component is globally calibrated across object identity.

## Object-baseline evidence

Several all-reject objects have very high score baselines:

- `062_dice`: joint median = `1.0`
- `061_foam_brick`: joint median = `0.9416666666666667`
- `057_racquetball`: joint median = `0.8875`

Meanwhile the mixed-label `054_softball` object, which contains four accepts and one borderline, has joint median only `0.225`.

The two clamp objects have perfect within-object joint concordance (`1.0`) between reject and borderline labels despite much lower absolute score levels.

This is consistent with a **Simpson-like object-identity/calibration confound**: absolute feature-agreement score level is strongly object-dependent, while some useful local ordering survives within an object.

## Reverse-orientation diagnostic

Global reverse-joint concordance is `0.6325060048038431`, but this does **not** justify flipping the score.

Within-object joint concordance is already positive (`0.7441860465116279`). A global orientation flip would therefore destroy useful local ordering while exploiting the between-object confound.

The confirmatory candidate remains closed:

`PO-DINO-XFEAT-CONJ-v1 = CLOSED_DISCRIMINATION_NOT_SUPPORTED`

## Scientific consequence

The next candidate must not be a same-cohort weight/fusion tweak.

The mechanism to address is **cross-object calibration / object-conditioned difficulty**, ideally with an additional geometry-specific consistency signal that does not collapse object identity and 3D quality into the same scalar.

Any new candidate may be developed only on spent/development evidence and must be frozen before fresh non-holdout validation.

D3-C remains blocked.

`holdout100 = SEALED`.
