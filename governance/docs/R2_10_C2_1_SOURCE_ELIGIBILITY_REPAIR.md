# R2.10-C2.1 — Canonical RGBD Source-Eligibility Repair

Status: **PREREGISTERED / NOT RUN**

Date frozen: 2026-09-20

## Trigger

R2.10-C2 remote preflight reached 9/10 archives. The only failed target was:

```text
028_skillet_lid
HEAD      -> 404
Range GET -> 404
```

No archive was downloaded.

Independent verification against the official YCB download index shows:

```text
028_skillet_lid   RGBD = N/A
044_flat_screwdriver RGBD = available
```

Therefore the C2 failure is a source-family eligibility defect in the allocation, not a transient URL alias and not a candidate result.

## Frozen repair rule

Add one label-independent eligibility criterion:

```text
scientifically eligible identity
AND official YCB RGBD archive exists
```

Then sort by canonical numeric object ID and select the first ten.

The repaired allocation is:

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

Only one identity changes:

```text
remove 028_skillet_lid
add    044_flat_screwdriver
```

The frozen 10-view rule remains unchanged.

## Validation

Probe all ten repaired Berkeley RGBD archive URLs using the exact C2 network method:

1. HEAD;
2. if unsupported, GET Range bytes=0-0;
3. require positive compressed size.

PASS:

```text
REPAIRED_REMOTE_PREFLIGHT_PASS
```

only if 10/10 are reachable with positive size.

## Boundary

No archive download, extraction, image generation, reconstruction, labels, or holdout access in C2.1.
