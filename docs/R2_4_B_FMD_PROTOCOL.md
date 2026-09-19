# R2.4-B-FMD — Failure-Mechanism Diagnostic Protocol

Status: **PREREGISTERED_DIAGNOSTIC_NOT_RUN**

Date frozen: 2026-09-19

Parent candidate: PO-DINO-MVC-v1 — **CLOSED / FAIL_GROUP_DISCRIMINATION_GATE**

## Purpose

Distinguish three non-exclusive mechanisms behind the R2.4-B failure without modifying or rehabilitating the closed candidate:

- H-FM1 — representation / tested-summary insufficiency: the DINO patch-similarity view vector does not contain enough quality ordering for the tested summary family;
- H-FM2 — max-view opportunism: max(view_score) systematically hides bad reconstruction evidence available in other views;
- H-FM3 — object/morphology confound: scores are driven more by object identity/morphology than by reconstruction utility.

This stage is diagnostic only. It cannot promote an operating score or open holdout100.

## Frozen inputs

Use exactly the existing R2.4-B development-visible assets:

- same 120 reviewed cases / 20 object identities;
- same staged500 source images;
- same already-rendered 26 neutral views per case;
- same facebook/dino-vitb16 weights;
- same frozen revision f010b0593df30cda23c40c5fb62811f21e53f5ec;
- same image preprocessing, alpha crop, patch foreground threshold, and symmetric patch-NN cosine view score;
- no GT mesh metrics;
- no holdout access.

## Extraction boundary

The extraction phase is label-free.

Output exactly 120 cases × 26 directions = 3120 rows with columns:

    review_id
    case_id
    object_id
    view_id
    view_score

Forbidden during extraction:

- review_label;
- human labels;
- GT Chamfer / p95 / F-score;
- holdout-derived information;
- any learned or label-selected aggregation.

The extractor must record labels_accessed_during_extraction=false and holdout_accessed=false.

## Frozen label-blind case summaries

After the 3120 view scores are frozen, derive these summaries per case without labels:

- max
- mean
- median
- q25 using NumPy linear quantile
- q10 using NumPy linear quantile
- min
- population std (ddof=0)
- range = max - min
- top1_minus_top2
- top1_minus_median

Only max, mean, median, q25, and q10 are evaluated as diagnostic scalar summaries against labels. The others are mechanism descriptors, not candidate scores.

## Extraction consistency gate

The regenerated max must reproduce the archived R2.4-B max score for all 120 cases:

    abs(new_max - archived_max) <= 1e-6

If this fails for any case, FMD is an engineering/reproducibility failure and no mechanism adjudication is allowed.

## Diagnostic evaluation

For each frozen diagnostic scalar summary, reuse QG-TARGET-EVAL-v1.0 definitions:

- ACCEPT vs non-ACCEPT object-balanced AUC;
- REJECT vs non-REJECT object-balanced AUC;
- ordinal object-balanced concordance;
- object-cluster bootstrap with 2000 resamples.

FMD bootstrap seed:

    20260920

These results are diagnostic and cannot make a new candidate eligible.

## Paired max-vs-robust bootstrap

Using identical object-cluster bootstrap draws, calculate paired differences summary_metric - max_metric for median and q25 on:

- REJECT object-balanced AUC;
- ordinal object-balanced concordance.

### H-FM2 support rule

Support max-view opportunism only if all four paired 95% CIs have lower bound > 0:

- median − max, REJECT;
- median − max, ordinal;
- q25 − max, REJECT;
- q25 − max, ordinal.

This conservative rule prevents choosing a single post-hoc aggregator winner.

## H-FM1 support rule

Support representation / tested-summary insufficiency if:

1. H-FM2 is not supported; and
2. for every one of max, mean, median, q25, q10, the lower 95% CI is <= 0.5 for both REJECT discrimination and ordinal concordance.

This claim is limited to the tested DINO view-score summary family.

## H-FM3 support rule

For max, median, and q25, calculate:

- eta-squared of score by object identity;
- eta-squared of score by review label;
- within-object vs cross-object cell means for REJECT AUC;
- within-object vs cross-object cell means for ordinal concordance.

Support object/morphology confound if, for all three summaries:

- object eta-squared > label eta-squared;
- within-object REJECT cell mean < cross-object REJECT cell mean;
- within-object ordinal cell mean < cross-object ordinal cell mean.

## Governance

- PO-DINO-MVC-v1 remains CLOSED regardless of FMD outcome.
- Do not select or promote mean, median, q25, or q10 as a production score from these 120 labels.
- Any new score definition requires a new candidate ID and preregistration.
- Any confirmatory claim for a new candidate requires fresh object identities.
- holdout100 remains SEALED.
