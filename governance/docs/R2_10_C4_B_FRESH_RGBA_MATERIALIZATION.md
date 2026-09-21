# R2.10-C4-B — Fresh 100 RGBA Materialization

Status: **PREREGISTERED / NOT RUN**

Date frozen: 2026-09-20

## Trigger

R2.10-C4-A qualified the historical materializer on all 500 staged cases:

```text
RGBA_MATERIALIZER_QUALIFIED
derived background RGB policy = preserve_source_rgb
staged SHA mismatches          = 0
alpha mismatch pixels          = 0
foreground RGB mismatch pixels = 0
foreground fraction mismatches = 0
full RGBA mismatch pixels      = 0
```

Therefore the staging transform is no longer inferred; it is frozen from historical evidence.

## Frozen fresh cohort

10 repaired identities × 10 frozen views = **100 cases**.

No identity substitution and no post-view filtering are allowed.

## Exact materializer

For each frozen C3 RGB/PBM pair:

1. verify current RGB SHA256 equals its C3 evidence hash;
2. verify current PBM SHA256 equals its C3 evidence hash;
3. load RGB as 8-bit RGB;
4. load PBM as one-channel mask;
5. require identical image dimensions;
6. require at least one foreground and one background pixel;
7. alpha = 255 where PBM pixel != 255, else 0;
8. RGB is preserved **for every pixel**, including alpha=0 background;
9. output RGBA PNG;
10. reopen output and require pixel-exact equality;
11. record:
   - source hashes;
   - foreground fraction;
   - raw RGBA SHA256;
   - PNG SHA256;
   - output path.

The output is written to:

```text
<DatasetRoot>/fresh_dev100_r2_10/images/<object_id>__<view_id>.png
<DatasetRoot>/fresh_dev100_r2_10/manifest.json
```

## PASS

`FRESH_RGBA_MATERIALIZATION_PASS` requires:

- exactly 100 unique frozen case IDs;
- all 200 source hashes still match C3;
- zero degenerate masks;
- exactly 100 RGBA PNGs;
- every output reopens pixel-exactly;
- manifest describes exactly the frozen cohort.

## Boundary

C4-B performs **data materialization only**.

It does not:

- run TripoSR;
- render Blender views;
- compute DINO or XFeat;
- attach review labels;
- inspect GT utility metrics;
- open holdout100;
- select an operating threshold.

Only PASS permits R2.10-D reconstruction execution freeze.
