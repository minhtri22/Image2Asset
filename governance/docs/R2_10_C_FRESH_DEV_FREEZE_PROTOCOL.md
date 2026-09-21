# R2.10-C — Clean Fresh-Development Allocation and 10-View Freeze

Status: **PREREGISTERED / PREFLIGHT ONLY**

Date frozen: 2026-09-20

## Trigger

R2.10-B reconstructed the source-view contract and found that five identities in the original R2.10-A allocation had historical pilot inference/quality exposure. That allocation was invalidated before use.

No fresh case and no fresh label has been created.

## Clean identity allocation

Use the canonical YCB inventory pinned at:

```text
kwonathan/ycb_urdfs
8439cc67e8d8fb580ed9d25bf3a54dab8e9f92ea
```

Sort canonical singleton object IDs numerically. Exclude:

- all 20 development-visible identities;
- all 5 sealed holdout identities;
- historical pilot-only identities `010,014,015,017,021`;
- variant families such as `063-a/063-b`.

Choose the first 10 remaining singleton identities:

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
```

No labels or utility outcomes participate in this selection.

## Frozen 10-view rule

R2.10-B reconstructed:

```text
NP1..NP5 × [0,90,180,267] = 20 views
```

For fresh development, retain every camera position and take the two maximally separated available angles `0°` and `180°`:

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

This is a deterministic, label-independent halving of the reconstructed source-view contract.

## Preflight only

Expected exact raw paths:

```text
raw/<object>/<object>/<camera>_<angle>.jpg
raw/<object>/<object>/masks/<camera>_<angle>_mask.pbm
```

The workstation preflight must:

1. verify all 100 RGB files exist;
2. verify all 100 PBM masks exist;
3. SHA256 every source file;
4. emit an exact 100-case source manifest;
5. fail closed on any missing path;
6. never substitute `N` for `NP` or select a different angle.

## Boundary

R2.10-C does **not** stage RGBA inputs, reconstruct assets, score candidates, or request human labels.

Only `SOURCE_COHORT_PREFLIGHT_PASS` may authorize the next stage that materializes the frozen 100-case fresh-development input set.

`holdout100` remains SEALED.
