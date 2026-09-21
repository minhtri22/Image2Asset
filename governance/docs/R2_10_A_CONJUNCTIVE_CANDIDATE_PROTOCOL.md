# R2.10-A — Prospective Conjunctive Specialist Candidate

Status: **PREREGISTERED / LABEL-FREE REFERENCE ONLY**

Date frozen: 2026-09-20

## Trigger

The sequence now establishes:

```text
DINO standalone            FAIL discrimination
XFeat standalone           PASS discrimination
XFeat product-risk         FAIL
R2.9-B blocker             PUBLISH_SIDE_STRUCTURAL_BLOCKER
DINO–XFeat complementarity MULTI_TARGET_COMPLEMENTARITY
simple margin gate         NOT QUALIFIED
```

The current 120 labels are exhausted for further gate search.

## Candidate hypothesis

```text
PO-DINO-XFEAT-CONJ-v1
```

Use DINO only as frozen semantic/appearance evidence and XFeat as frozen local-correspondence evidence.

Normalize each raw score with an empirical **midrank CDF** computed from the 120 existing **unlabeled** score values:

```text
F_ref(s) = (count(ref < s) + 0.5 * count(ref == s)) / 120
```

Then:

```text
dino_rank  = F_DINO(dino_raw)
xfeat_rank = F_XFEAT(xfeat_raw)

joint_score = min(dino_rank, xfeat_rank)
```

This is an AND-like evidence composition: a case cannot receive a high joint score unless both specialist families are high.

No learned weights, no current-label fitting, and no score search are permitted.

## Critical evaluation boundary

The candidate **must not be evaluated against the current 120 review labels**.

Current development-visible data may be used only to freeze the two unlabeled ECDF reference distributions.

The first labeled evidence for this candidate must come from an independent fresh-development cohort.

## Fresh-development allocation

Ten object identities are frozen prospectively and label-independently.

The cohort is for candidate development/qualification, **not** product confirmation.

Planned size:

```text
10 fresh identities × 10 source views = 100 cases
```

A later product confirmation still requires a distinct power-qualified 200-case cohort.

## Source-view stop gate

Object identities are frozen now, but the 10 source views are deliberately **not frozen yet**.

Reason: the repository does not currently contain enough provenance to prove how `staged500` source views were generated.

Before any new reconstruction or human review:

1. audit existing staged500 source-view inventory;
2. inspect repository history for staging/camera/view-generation provenance;
3. identify or reconstruct the source-view contract;
4. freeze the 10-view rule prospectively;
5. only then authorize fresh case generation.

No substitute view rule may be invented merely because provenance is missing.

## Holdout

`holdout100` remains SEALED.
