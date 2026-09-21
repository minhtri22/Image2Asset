# R2.10-D3-A — Fresh-Development Label Protocol Recovery / Freeze Gate

Status: **SPECIFICATION-ONLY / BLOCKED PENDING LABEL-RUBRIC PROVENANCE**

Date: 2026-09-21

## Trigger

R2.10-D2-E is formally closed with a fully audited label-free joint-score plane for `PO-DINO-XFEAT-CONJ-v1`.

The candidate has never been evaluated against the historical 120 review labels, as required by R2.10-A.

## Scientific question

Can the project define a fresh-development human-review target **without target drift caused by seeing the new candidate scores**?

## Evidence recovered from repository history

The canonical historical reviewed table contains exactly one categorical target column:

`review_label`

The existing evaluator accepts exactly three values:

- `accept`
- `borderline`
- `reject`

Historical code interprets these ordinally as:

`reject < borderline < accept`

and treats:

- publish-side correctness as `review_label == accept`;
- reject-side correctness as `review_label == reject`;
- `borderline` as the intended abstention/intermediate class.

However, neither the current tree nor the commit that originally froze the 120 reviewed rows contains an operational rubric explaining **what visual/utility evidence causes a reviewer to choose each class**.

Therefore the historical table is sufficient to recover the **schema**, but insufficient to recover the **labeling procedure**.

## Governance consequence

It is scientifically invalid to invent an operational rubric now while looking at:

- DINO scores;
- XFeat scores;
- ECDF ranks;
- joint scores;
- bottleneck identities;
- candidate ordering;
- prospective thresholds or risk-budget outcomes.

Doing so could redefine the target around the observed candidate.

## Frozen D3-A rules

Before opening any fresh100 reconstruction for human review, one of exactly two paths must occur:

### Path A — provenance recovery

Recover a pre-existing review rubric from evidence that predates R2.10 candidate evaluation.

The recovered artifact must be fingerprinted and shown to define the historical `accept / borderline / reject` semantics.

### Path B — prospective new rubric

If no historical rubric can be recovered, author a new rubric prospectively.

It must be frozen **without inspecting any fresh100 case or any fresh100 candidate score**.

The new rubric must explicitly define:

- `accept`;
- `borderline`;
- `reject`;
- what visual evidence is presented to a reviewer;
- whether the source image is visible;
- whether neutral multiview renders are visible;
- whether the GLB may be interactively inspected;
- whether GT mesh or GT-derived metrics are forbidden (default: forbidden unless separately justified);
- treatment of hidden-surface uncertainty;
- treatment of missing thin parts / local geometry collapse;
- treatment of texture/appearance versus geometry;
- reviewer disagreement / uncertainty policy;
- whether one or multiple reviewers are required.

## Mandatory blindness

During label generation the reviewer must not receive:

- DINO raw score/rank;
- XFeat raw score/rank;
- joint score;
- bottleneck identity;
- score ordering;
- threshold candidates;
- risk/coverage results;
- historical candidate outcomes;
- GT oracle metrics.

Case presentation order must be frozen before review and independent of all candidate scores.

## Fresh label artifact contract

Only after the rubric itself is frozen may a separate authorization create a label artifact.

The eventual label artifact must contain exactly 100 rows in the frozen fresh-development cohort and minimally:

`review_id,case_id,object_id,review_label`

with `review_label ∈ {accept,borderline,reject}`.

No DINO/XFeat/joint score column may be present in the reviewer-facing artifact.

## Downstream separation

After fresh labels are complete:

1. independent label-integrity audit;
2. freeze label artifact SHA-256;
3. only then attach the immutable label table to the immutable joint-score plane;
4. first evaluation stage must be **discrimination-only**;
5. threshold search / product-risk frontier remains a later, separately authorized stage.

This prevents one labeled run from simultaneously defining the target, assessing discrimination and selecting an operating point.

## Explicitly forbidden now

- opening fresh100 cases for review;
- creating fresh labels;
- attaching labels to joint scores;
- running the historical evaluator;
- bootstrap/AUC calculation;
- threshold enumeration;
- risk/coverage frontier;
- operating-point selection;
- GT metrics;
- holdout100.

## Current adjudication

`D3_A_LABEL_PROTOCOL_RECOVERY_REQUIRED`

Label materialization authorization: **FALSE**.

Label evaluation authorization: **FALSE**.

Threshold-selection authorization: **FALSE**.

Risk-budget evaluation authorization: **FALSE**.

`holdout100`: **SEALED**.
