# R2.6-XF0 — XFeat Label-Free Feasibility Protocol

Status: **PREREGISTERED_NOT_RUN**

Date frozen: 2026-09-19

## Purpose

Determine whether a dedicated local-feature representation can produce non-degenerate source/render correspondences on the existing production-observable Image2Asset inputs.

This stage is not a quality candidate evaluation.

## Frozen implementation identity

Official repository:
https://github.com/verlab/accelerated_features

Required source commit:
e92685f57f8318b18725c5c8c0bd28c7fe188d9a

Required official weights:
weights/xfeat.pt
Git blob SHA1 9da942e9c7406b8add3746bf98d4b1840233cd92

The local runner must fail closed if either Git HEAD or the weight Git blob identity differs.

## Inputs

Use exactly:
- the same 120 development-visible source images;
- the same existing 26 neutral renders per case;
- no review labels;
- no GT mesh metrics;
- no holdout data.

Unlike R2.4-B, XF0 does not inherit DINO best-view selection.

Every source image is paired with all 26 frozen renders.

Total: 120 × 26 = 3120 source/render pairs.

## Frozen preprocessing

For both source and render:
1. use the existing R2.4-B RGBA alpha crop contract;
2. composite to RGB128 background;
3. keep RGB rather than convert to grayscale;
4. resize square to 256 × 256;
5. convert to uint8 RGB NumPy input accepted by XFeat.

Reason: XFeat is a new representation family; its first feasibility probe should use native RGB local-feature behavior rather than inherit DINO grayscale normalization.

This preprocessing is frozen before any utility-label access.

## Frozen extractor

Use XFeat detectAndCompute with:
top_k = 1024
detection_threshold = 0.05

These are representation/extraction settings, not quality thresholds.

For each pair:
- extract source keypoints/descriptors/reliability;
- extract render keypoints/descriptors/reliability;
- calculate descriptor cosine matrix;
- calculate mutual-nearest-neighbor matches with no cosine cutoff;
- record match cosine values.

No RANSAC or geometry model is used in XF0.

## Output per source/render pair

Exactly 3120 rows:
review_id
case_id
object_id
view_id
source_keypoints
render_keypoints
mutual_matches
mean_match_cosine
median_match_cosine
q10_match_cosine
source_match_coverage
render_match_coverage

Coverage:
source_match_coverage = mutual_matches / source_keypoints
render_match_coverage = mutual_matches / render_keypoints

If either image has zero detected keypoints, counts/coverage are recorded rather than silently dropping the pair.

## Case-level label-free summaries

For each of 120 cases report:
- number of 26 views with at least one mutual match;
- maximum mutual-match count;
- median mutual-match count;
- maximum source match coverage;
- maximum render match coverage;
- best match-cosine median;
- direction attaining maximum mutual-match count.

These are feasibility descriptors only.

## Feasibility adjudication

XF0 does not define a scientific quality PASS/FAIL from utility labels.

It produces one of:
FEASIBLE_FOR_CANDIDATE_DESIGN
REPRESENTATION_FEASIBILITY_FAILURE

A case is mechanically matchable if at least one of its 26 views has at least 8 mutual correspondences.

The value 8 is not a quality threshold; it is the minimum correspondence count needed by the classical eight-point epipolar formulation and is used only as a non-degeneracy criterion.

XF0 is FEASIBLE_FOR_CANDIDATE_DESIGN only if all 120 cases are mechanically matchable.

If any case is not mechanically matchable:
REPRESENTATION_FEASIBILITY_FAILURE

No utility labels are consulted in either verdict.

## After XF0

If feasible:
- freeze a new candidate contract prospectively;
- do not evaluate candidate selection on the current 120 labels;
- build a fresh object-identity confirmation set.

If infeasible:
- close plain XFeat representation;
- do not tune top_k/detection_threshold/cosine cutoff on current data;
- decide prospectively whether to escalate to a dedicated matcher family such as Tiny RoMa or LightGlue.

## Governance

review labels accessed = NO
GT mesh metrics accessed = NO
holdout100 accessed = NO
quality score fitted = NO
candidate promoted = NO
