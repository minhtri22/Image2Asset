# R2.10-D3-A1 — Operational Reviewer Rubric

Status: **FROZEN PENDING INDEPENDENT ZERO-FRESH QA**

Date: 2026-09-21

## Governing product target

This rubric operationalizes, and does not redefine, `QG-TARGET-EVAL-v1.0`:

- **accept** — safe for automatic publish as preview/generative 3D without major geometry repair;
- **borderline** — abstain; manual review, retry, or fallback is required;
- **reject** — must not publish automatically.

The target scope is reconstruction quality conditioned on clean segmentation.

## What the reviewer sees

For each blinded case:

1. one exact source RGBA reconstruction input;
2. exactly 26 canonical neutral multiview renders of the generated GLB.

The 26 views use the frozen renderer:

- `r2_4_b/blender/render_neutral_multiview.py`
- Git blob `0fb056cd1982769720e7a8f085e19f424858d2f5`
- Blender 5.2 / Eevee
- orthographic camera
- 224×224 RGBA
- neutral white material
- all 26 non-zero directions in {-1,0,+1}³ in frozen renderer order.

Primary review is non-interactive. The reviewer does not rotate the GLB or search for favorable/unfavorable views.

## What the reviewer does NOT see

The reviewer must not see:

- case/object/dataset identity;
- DINO raw score or rank;
- XFeat raw score or rank;
- joint score;
- bottleneck identity;
- score ordering;
- thresholds;
- risk/coverage results;
- historical review labels;
- GT mesh or GT-derived metrics;
- holdout information.

Only an opaque review ID is visible.

## Operational terms

**Major geometry repair** means repair requiring rebuilding, replacing, substantially reshaping, or structurally reconnecting a major semantic component; materially correcting global form/proportion/silhouette; or repairing a substantial geometric region before automatic publication.

**Minor local cleanup** means localized cleanup that preserves all major components and global form.

**Major semantic component** means a visually or functionally defining component whose absence, gross deformation, duplication, disconnection, or implausible attachment materially changes recognizable structure.

**Hidden-surface uncertainty** is expected in single-image reconstruction. It is not a reject condition by itself.

**Appearance/material mismatch** is not a reject condition by itself under this geometry-repair target.

## Review procedure

For each complete evidence bundle:

1. Compare source reference with generated multiview geometry.
2. Assess global form and major semantic components.
3. Look for affirmative major-repair triggers.
4. If none exist, decide whether remaining defects are only minor cleanup and whether evidence is sufficient for confident auto-publish.
5. Assign exactly one label using the precedence below.

### Reject

Assign **reject** if there is affirmative evidence that major geometry repair is required, including one or more of:

- materially wrong global form, dominant proportions, or recognizable silhouette family;
- missing, grossly malformed, duplicated, disconnected, or implausibly attached major component;
- severe collapse, fusion, stretching, implosion, holes, disconnected chunks, or comparable deformation materially damaging major structure;
- internally incoherent multiview geometry requiring substantial mesh rebuilding;
- otherwise structurally unusable geometry for automatic preview/generative publication.

Do not reject solely because:

- the source is ambiguous;
- hidden surfaces are not verifiable;
- color/material/texture differs.

### Accept

Assign **accept** only if all of the following are affirmatively true:

- no major-repair trigger is present;
- global form is coherent with the source;
- major components are present and plausibly arranged;
- any visible defect is at most minor local cleanup;
- evidence is sufficient to affirm safe automatic preview/generative publication without major geometry repair.

Accept is not the default merely because reject is absent.

### Borderline

Assign **borderline** whenever:

- no reject condition is established but accept cannot be defended confidently;
- repair burden appears moderate or uncertain;
- a thin/small component is ambiguous or partially degraded enough to warrant manual review/retry/fallback;
- source ambiguity prevents a confident accept/reject judgment;
- hidden-surface or multiview uncertainty prevents confident auto-publish without establishing major failure.

**Borderline is the mandatory default for unresolved utility uncertainty.**

## Evidence integrity rule

If the source or any required canonical view is missing/corrupt, **do not label the case**. Return it to evidence-bundle QA.

## Blind order

Cases are ordered independently of candidate scores:

`SHA256("R2.10-D3-A2-BLIND-ORDER-v1" + NUL + case_id)`

ascending by hex digest.

After ordering, reviewer-facing IDs are assigned `H001..H100`; source case/object IDs are not shown.

## Reviewer protocol

- one primary blinded human reviewer;
- one primary pass;
- no numeric confidence score;
- optional short defect note only;
- no post-hoc relabeling based on candidate performance;
- any optional reliability study must be separately preregistered and cannot overwrite primary labels.

## Contamination

If a reviewer sees a candidate score/rank/bottleneck, GT/oracle information, or historical label before assigning the primary label, that case is contaminated and cannot silently be substituted or relabeled.

D3-A2 exact100 PASS requires all 100 frozen fresh-development cases to be reviewed under uncontaminated blindness.

## Still forbidden at rubric-lock stage

- fresh100 evidence materialization for review;
- fresh100 human review;
- label creation/attachment;
- discrimination evaluation;
- threshold selection;
- product-risk evaluation;
- holdout access.
