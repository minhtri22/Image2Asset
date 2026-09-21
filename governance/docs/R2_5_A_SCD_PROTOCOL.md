# R2.5-A-SCD — Spatial Correspondence Diagnostic

Status: **PREREGISTERED_DIAGNOSTIC_NOT_RUN**

Date frozen: 2026-09-19

Parent evidence:

- `PO-DINO-MVC-v1` — CLOSED / FAIL_GROUP_DISCRIMINATION_GATE
- `R2.4-B-FMD` — COMPLETE
- H-FM1 representation / tested-summary insufficiency — SUPPORTED
- H-FM2 max-view opportunism — NOT SUPPORTED
- H-FM3 object/morphology confound — NOT SUPPORTED under the frozen conjunction

## Scientific question

Does the existing DINO patch correspondence contain useful **spatial coherence** information that the current unordered nearest-neighbor cosine score discards?

The current parent score uses cosine nearest-neighbor matches over foreground patch token sets. The final scalar depends on token similarities but not on the coordinates of the matched patches.

This stage tests spatial coherence as a mechanism only. It does not define or promote a production candidate.

## Frozen inputs

Use exactly:

- the same 120 development-visible cases;
- the same staged500 source images;
- the same frozen 26 neutral renders from R2.4-B;
- the same local `facebook/dino-vitb16` snapshot;
- the same revision `f010b0593df30cda23c40c5fb62811f21e53f5ec`;
- the same preprocessing and foreground patch mask;
- the exact frozen R2.4-B-FMD `PER_VIEW_SCORES.csv` artifact;
- the parent best view chosen by the maximum existing cosine view score.

No view may be re-selected using the new spatial diagnostic.

## Label-free extraction

For each case:

1. choose the parent best view from frozen `PER_VIEW_SCORES.csv`;
2. re-encode the source image and that exact render;
3. reproduce the parent symmetric patch nearest-neighbor cosine score;
4. record the cosine nearest-neighbor patch assignments in both directions;
5. convert selected patch indices to normalized 2D grid coordinates;
6. fit a 2D similarity Procrustes transform separately in each direction;
7. compute normalized RMS residual in each direction;
8. define:

```text
spatial_distortion = mean(forward_normalized_rms, backward_normalized_rms)
spatial_coherence  = -spatial_distortion
```

Higher `spatial_coherence` means more spatially coherent correspondence.

The Procrustes fit allows translation, isotropic scale, rotation, and reflection. Allowing reflection reduces nuisance from image-plane handedness and keeps the diagnostic focused on spatial coherence rather than orientation convention.

## Extraction output

Exactly 120 rows:

```text
review_id
case_id
object_id
best_view
parent_view_score
recomputed_view_score
spatial_distortion
spatial_coherence
forward_distortion
backward_distortion
source_patch_count
render_patch_count
```

Forbidden during extraction:

- review labels;
- human utility labels;
- GT mesh metrics;
- holdout information;
- learned fitting;
- label-selected thresholding;
- alternate view selection.

## Consistency gates

Before any label analysis:

1. frozen per-view artifact SHA256 must equal

```text
31a5d72c6cb3022cda279cff1491b9853725e910271703275758a3d9b4852fcf
```

2. every case must have exactly 26 frozen view rows;
3. recomputed best-view cosine score must satisfy

```text
abs(recomputed_view_score - parent_view_score) <= 1e-6
```

for all 120 cases.

Failure of any consistency gate terminates the stage as engineering/reproducibility failure with no mechanism verdict.

## Frozen diagnostic evaluation

After the 120-row extraction artifact is frozen, labels may be attached for diagnostic evaluation only.

Use `spatial_coherence` as the scalar score and reuse QG-TARGET-EVAL-v1.0 definitions:

- ACCEPT vs non-ACCEPT object-balanced AUC;
- REJECT vs non-REJECT object-balanced AUC;
- ordinal object-balanced concordance;
- object-cluster bootstrap, 2000 resamples.

Bootstrap seed:

```text
20260921
```

## Primary hypothesis

### H-SCD1 — missing spatial-coherence signal

Support H-SCD1 only if both conditions hold:

```text
REJECT object-balanced AUC lower 95% CI > 0.5
ordinal object-balanced concordance lower 95% CI > 0.5
```

The ACCEPT metric is reported but is not part of the H-SCD1 support rule because the parent family already showed ACCEPT-side signal and the unresolved target is reject/ordinal quality ordering.

## Interpretation

If H-SCD1 is supported:

- conclude that spatial coherence in existing DINO patch matches carries utility-relevant signal discarded by the unordered parent scalar;
- do not retrofit PO-DINO-MVC-v1;
- design a new spatially-aware candidate prospectively;
- require fresh object identities for any confirmatory candidate claim.

If H-SCD1 is not supported:

- close the spatial-correspondence rescue hypothesis for this patch-matching family;
- do not try additional spatial penalties on the current 120 labels;
- move to a different representation family.

## Governance

- diagnostic only;
- no candidate promotion;
- no new score selection from current labels;
- `PO-DINO-MVC-v1` remains CLOSED;
- `holdout100` remains SEALED.
