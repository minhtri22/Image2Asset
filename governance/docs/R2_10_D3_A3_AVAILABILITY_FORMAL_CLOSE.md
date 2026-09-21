# R2.10-D3-A3.2 — Fresh-Cohort Availability Audit Formal Close

Date: 2026-09-21

Status: **FORMALLY CLOSED — PASS**

The repaired Windows PowerShell launcher executed at exact repo HEAD:

```text
6accc03d503bd1222f4d6aa44f5a70b3db7380ea
```

Static tests passed:

```text
4 passed
```

The network-probe-only audit returned:

```text
D3_A3_FRESH_COHORT_AVAILABILITY_PASS
reachable_with_positive_size = 12
```

`028_skillet_lid` was unreachable in this invocation. The deterministic preregistered rule therefore selects the first 10 reachable canonical identities:

```text
051_large_clamp
052_extra_large_clamp
054_softball
055_baseball
056_tennis_ball
057_racquetball
058_golf_ball
059_chain
061_foam_brick
062_dice
```

No archive body was downloaded, no extraction or image inspection occurred, and reconstruction/scoring/review/private-mapping/holdout access all remained false.

A3.2 is closed. The selected identities and exact ordered 100-case ID set are frozen for A3.4. Actual RGB/PBM source SHA-256 values remain legitimately pending until the next separately authorized selective-acquisition stage; they must be frozen before any primary review.

`holdout100 = SEALED`.
