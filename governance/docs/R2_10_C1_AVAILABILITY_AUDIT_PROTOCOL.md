# R2.10-C1 — Eligible Raw Availability Audit

Status: **PREREGISTERED / AUDIT ONLY**

Date frozen: 2026-09-20

## Trigger

R2.10-C exact-path preflight failed with:

```text
100 / 100 RGB missing
100 / 100 PBM missing
generation = false
substitution = false
labels = false
```

This is a local data-availability failure, not a candidate verdict.

## Frozen eligible universe

Use only singleton canonical YCB identities absent from:

- development-visible 20;
- sealed holdout 5;
- historical-pilot-only 5 discovered in R2.10-B;
- multi-variant families.

The frozen eligible identities are:

```text
022_windex_bottle
028_skillet_lid
030_fork
031_spoon
032_knife
033_spatula
038_padlock
040_large_marker
042_adjustable_wrench
043_phillips_screwdriver
044_flat_screwdriver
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
071_nine_hole_peg_test
077_rubiks_cube
```

## Frozen view contract

Do not change R2.10-C views:

```text
NP1: 0,180
NP2: 0,180
NP3: 0,180
NP4: 0,180
NP5: 0,180
```

## Availability definition

An identity is `fully_available` only if all exact files exist:

```text
10 RGB JPG
10 PBM masks
```

No alternative camera prefix, angle, view, object alias, or replacement path is allowed.

## Selection rule frozen before audit

If at least 10 eligible identities are fully available:

1. sort fully available identities by canonical numeric ID;
2. select the first 10;
3. R2.10-C2 may freeze that deterministic allocation.

If fewer than 10 are fully available:

```text
AVAILABILITY_INSUFFICIENT_DATA_ACQUISITION_REQUIRED
```

No partial cohort and no ad-hoc replacement are allowed.

## Boundary

This audit performs no download, staging, reconstruction, scoring, or review.

`holdout100` remains SEALED.
