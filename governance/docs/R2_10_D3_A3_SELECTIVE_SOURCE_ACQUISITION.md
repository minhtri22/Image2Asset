# R2.10-D3-A3-M0 — Selective Source Acquisition Specification

Date: 2026-09-21

Status: **FROZEN SPECIFICATION / EXECUTION NOT AUTHORIZED**

## Purpose

Acquire only the exact raw RGB/PBM members needed to materialize the frozen D3-A3 fresh100 source cohort.

This is a source-integrity stage only. It does not reconstruct, render, score or review any case.

## Frozen identities

Exactly:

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

The set was selected prospectively by the A3.2 rule: first 10 reachable remaining eligible identities in canonical numeric order.

## Frozen views

Exactly:

```text
v00 NP1 0
v02 NP1 180
v04 NP2 0
v06 NP2 180
v08 NP3 0
v10 NP3 180
v12 NP4 0
v14 NP4 180
v16 NP5 0
v18 NP5 180
```

Expected source members per identity:

- 10 RGB JPG;
- 10 PBM masks.

Total after PASS:

```text
10 identities
100 RGB
100 PBM
```

## Frozen archive byte counts

```text
051_large_clamp       632215639
052_extra_large_clamp 634199073
054_softball           656793009
055_baseball           654921973
056_tennis_ball        651430233
057_racquetball        652713029
058_golf_ball          652869828
059_chain              636365010
061_foam_brick         631243997
062_dice               651661648
```

Archive download bytes must equal the corresponding frozen A3.2 Content-Length exactly.

## Selective-acquisition behavior

For each identity, sequentially:

1. download exactly the canonical Berkeley RGB-D archive;
2. require exact frozen compressed byte count;
3. SHA-256 the archive while downloading;
4. locate exactly one frozen JPG and one frozen PBM member per frozen view;
5. extract only those 20 members;
6. SHA-256 every extracted file;
7. write per-object evidence;
8. delete the temporary archive.

No full archive extraction is allowed.

## Resume rule

Resume is allowed only for a completed identity whose 20 extracted files still exist and match their recorded SHA-256 values. Otherwise reacquire that identity.

This is deterministic recovery from transport interruption, not cohort substitution.

## PASS

`D3_A3_SELECTIVE_SOURCE_ACQUISITION_PASS` requires:

- exact 10 selected identities;
- 100 RGB files;
- 100 PBM files;
- every archive byte count exact;
- every extracted source file hash verified;
- zero temporary TGZ archives remaining.

## Boundary

This stage must record all of the following as false:

- RGBA generation;
- reconstruction;
- neutral rendering;
- candidate scoring;
- review-label access;
- private review mapping access;
- GT utility access;
- holdout access.

Successful source acquisition does **not** authorize reconstruction or review. The resulting source hashes must first be frozen into the D3-A3 cohort binding.

`holdout100 = SEALED`.
