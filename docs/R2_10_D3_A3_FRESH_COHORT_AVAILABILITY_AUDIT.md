# R2.10-D3-A3.2 — Fresh Non-Holdout Cohort Availability Audit

Date: 2026-09-21

Status: **PREREGISTERED / NETWORK-PROBE ONLY**

## Purpose

Determine whether at least 10 clean YCB singleton identities remain available for a new D3-A3 primary-review cohort after D3-A2 exact100 was spent by review contamination.

This stage performs **no image download or inspection**.

## Upstream universe

R2.10-C1 froze 23 eligible singleton identities after excluding:

- development-visible identities;
- sealed holdout identities;
- historical-pilot-only identities;
- multi-variant families.

D3-A2 used:

```text
022_windex_bottle
030_fork
031_spoon
032_knife
033_spatula
038_padlock
040_large_marker
042_adjustable_wrench
043_phillips_screwdriver
044_flat_screwdriver
```

Those identities are spent for a clean D3-A3 primary review.

The remaining eligible identities are frozen as:

```text
028_skillet_lid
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

## Source family

Only Berkeley/YCB `berkeley_rgbd` archives are eligible.

Canonical URL:

```text
http://ycb-benchmarks.s3-website-us-east-1.amazonaws.com/data/
  berkeley/<object>/<object>_berkeley_rgbd.tgz
```

## Audit operation

For each of the 13 remaining identities:

1. HEAD the canonical archive URL;
2. if unsupported, GET only `Range: bytes=0-0`;
3. record requested/final URL, HTTP status, probe method, and positive archive size;
4. do not download an archive body beyond the one-byte fallback.

No image member is listed, extracted, opened, rendered, scored or reviewed.

## Deterministic selection rule

If at least 10 identities are reachable with positive size:

1. sort reachable identities by canonical numeric ID;
2. select the first 10;
3. freeze exactly those 10 for the next cohort specification.

If fewer than 10 are reachable:

```text
D3_A3_FRESH_COHORT_AVAILABILITY_INSUFFICIENT
```

No ad-hoc source substitution, identity replacement, holdout use, or same-cohort reuse is permitted.

## Boundary

- no download beyond probe byte;
- no extraction;
- no materialization;
- no reconstruction;
- no scoring;
- no labels;
- no private mapping;
- no holdout access.

`holdout100 = SEALED`.
