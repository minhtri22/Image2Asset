# R2.10-C3 — Selective Berkeley RGB-D Acquisition

Status: **PREREGISTERED / NOT RUN**

Date frozen: 2026-09-20

## Trigger

R2.10-C2.1 workstation result:

```text
REPAIRED_REMOTE_PREFLIGHT_PASS
10 / 10 archives reachable
total compressed bytes = 6,460,481,421
max single archive     = 661,259,024
archive download       = false
extraction             = false
labels / holdout       = false
```

The trailing rc=2 was caused by an obsolete verdict-string comparison after the correct PASS JSON had already been written. This is an implementation false-negative, not a protocol failure.

## Frozen identities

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

## Frozen views

```text
NP1: 0,180
NP2: 0,180
NP3: 0,180
NP4: 0,180
NP5: 0,180
```

## Acquisition

For each identity, sequentially:

1. download exactly one `<object>_berkeley_rgbd.tgz`;
2. require downloaded bytes to equal the frozen C2.1 Content-Length;
3. SHA256 the archive;
4. locate exactly one JPG and one PBM member per frozen view;
5. extract only those 20 members to the exact local raw layout;
6. SHA256 all extracted files;
7. delete the archive.

No full-archive extraction is permitted.

## Resume rule

Skip an already completed identity only when its per-object evidence exists and all 20 extracted files still match recorded SHA256 values. Otherwise reacquire it.

## PASS

`SELECTIVE_ACQUISITION_PASS` requires all 10 identities, 100 RGB, 100 PBM, exact archive byte counts, verified hashes, and no temporary archive remaining.

## Boundary

No RGBA materialization, reconstruction, scoring, labels, GT utility metrics, or holdout access in C3.
