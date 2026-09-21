# R2.10-D3-A3 — Reviewer-Modality Reset / Fresh-Cohort Plan

Date: 2026-09-21

Status: **SPECIFICATION-ONLY / NO DATA EXECUTION AUTHORIZED**

## Purpose

Recover a clean utility-label path after D3-A2 exact100 review contamination without rescuing the candidate on the contaminated cohort.

## Fixed scientific distinction

D3-A3 will not claim to be the original D3-A2 human-primary confirmation.

If the project owner selects an assistant/model reviewer as primary, the resulting labels are explicitly:

```text
assistant-rubric utility labels
```

not independently observed human utility labels.

Any future claim of human-utility alignment requires a separately frozen human-validation study.

## Required pre-exposure locks

1. **Reviewer modality lock**
   - choose exactly one primary reviewer modality before seeing any fresh case;
   - no reviewer substitution after outcomes are observed;
   - if assistant/model reviewer is selected, record product/model identity and known reproducibility limitations.

2. **Presentation lock**
   - same evidence semantics as D3-A1: source RGBA + 26 frozen neutral views;
   - enlarged/cropped display may improve visibility only if it is deterministic and does not add evidence;
   - no interactive GLB rotation and no rerendering.

3. **Fresh-cohort lock**
   - current D3-A2 exact100 is spent for confirmatory review;
   - current holdout100 remains sealed;
   - cohort must be non-holdout and not previously case-reviewed by the selected primary reviewer;
   - exact case set and hashes frozen before review.

4. **Contamination lock**
   - no prior labels linked to new review IDs;
   - no candidate scores/ranks/joint scores;
   - no private mapping;
   - no GT/historical labels;
   - no threshold/risk outcomes.

5. **Zero-review QA**
   - verify all locks before materialization/review;
   - no execution authorization until QA PASS.

## Finite roadmap

```text
D3-A2 contaminated exact100 formally stopped
        ↓
D3-A3 reviewer modality specification
        ↓
fresh non-holdout cohort availability audit
        ↓
freeze modality + presentation + cohort + contamination contract
        ↓
zero-review QA
        ↓
explicit one-shot materialization authorization
        ↓
independent bundle audit
        ↓
explicit primary-review authorization
        ↓
primary labels frozen
        ↓
independent label-integrity audit
        ↓
ONLY THEN discrimination-only evaluation may be reconsidered
```

## Current authorization

None of the D3-A3 execution steps are authorized yet.

`holdout100 = SEALED`.
