# R2.2 — Quality-Gate Target / Evaluation Redesign

## Status

**FROZEN PROTOCOL — no candidate feature family is promoted by this document.**

This redesign follows:

~~~text
R2.1-A silhouette      FAIL / CLOSED
R2.1-B part-topology   INCONCLUSIVE / NOT PROMOTED
M0                     offline oracle only
~~~

holdout100 remains sealed.

## 1. Target

The old forced binary framing is replaced with a three-state selective utility target:

~~~text
ACCEPT       safe to auto-publish as preview/generative 3D
BORDERLINE   uncertain/context-dependent → abstain
REJECT       must not auto-publish
~~~

A future candidate emits one scalar utility score u, where larger means more publishable:

~~~text
u <= tau_reject                  → REJECT
tau_reject < u < tau_publish     → ABSTAIN
u >= tau_publish                 → PUBLISH
~~~

A borderline item that is auto-published or auto-rejected counts as an error for that side. The desired outcome for a genuinely borderline item is abstention.

## 2. Signal governance

Offline oracle / diagnostic only:

- GT-mesh Chamfer
- GT-mesh surface p95
- GT-mesh F-score
- human review label
- object identity
- holdout-derived information

This formally reclassifies M0:

~~~text
M0 = offline research oracle / benchmark / diagnostic
M0 ≠ production quality gate
~~~

Production-observable candidates may use only information available before the publish decision:

- source image
- clean segmentation mask, if that mask is part of the production preprocessing contract
- generated 3D asset
- renders derived from the generated asset
- runtime/provenance metadata available at inference time

Every future candidate must pass an observability audit before performance is considered.

## 3. Current 120 labels become development-visible

The old five-object validation split has already been used repeatedly during R2 threshold work, R2.1-A.c, R2.1-A.d, R2.1-B, and the strategy review.

It is therefore no longer an independent confirmation set.

From R2.2 forward:

~~~text
current 120 reviewed cases
= development-visible evidence
~~~

The old calibration / validation columns remain for lineage and reproducibility only.

## 4. Development evaluation

Forbidden:

~~~text
random row/view cross-validation
~~~

Views from the same object are correlated and row-random CV leaks morphology.

Required:

~~~text
group = object_id
nested object-group evaluation
~~~

The outer loop produces predictions only for an object whose labels were unavailable to that outer training fold.

Feature selection, model selection, hyperparameter selection, calibration, and threshold search must happen strictly inside inner grouped training data.

## 5. Primary threshold-free metrics

Pooled AUC gave too much weight to favorable cross-object composition. R2.2 therefore uses object-balanced metrics.

Accept boundary:

~~~text
ACCEPT vs {BORDERLINE, REJECT}
~~~

Reject boundary:

~~~text
REJECT vs {BORDERLINE, ACCEPT}
~~~

Ordinal relationship:

~~~text
REJECT < BORDERLINE < ACCEPT
~~~

Object-pair cells receive equal weight rather than every individual view-pair receiving equal weight.

Candidate eligibility requires the 95% object-cluster-bootstrap lower bound to exceed 0.5 for all three:

- accept-vs-nonaccept object-balanced AUC
- reject-vs-nonreject object-balanced AUC
- object-balanced ordinal concordance

This is a candidate discrimination gate, not yet a deployment operating point.

## 6. Selective risk / coverage

A production gate must trade automation coverage against two different risks.

Publish error:

~~~text
P(label != ACCEPT | decision = PUBLISH)
~~~

Reject error:

~~~text
P(label != REJECT | decision = REJECT)
~~~

Coverage:

~~~text
(PUBLISH + REJECT) / all cases
~~~

The evaluator produces the Pareto frontier over tau_reject < tau_publish.

An operating point cannot be selected until three product-risk quantities are explicitly frozen:

~~~text
max_publish_error
max_reject_error
min_coverage
~~~

These are intentionally not invented from the current YCB data. They are product-risk tolerances, not scientific constants.

Once approved, the selection rule is fixed:

1. retain development-OOF operating points satisfying all three budgets
2. choose maximum coverage
3. tie-break by lower worst-side error
4. then lower total error

## 7. Fresh confirmation replaces the old validation role

Before opening holdout100, a new confirmation stage is required:

~~~text
10 new object identities
× 10 prospectively frozen views
= 100 fresh cases
~~~

The reason for 10 × 10 rather than repeating the old 5 × 20 pattern is the observed failure mode: object/morphology composition. For approximately the same 100-case review cost, more independent object groups are more informative than more repeated views from only five groups.

Requirements:

- identities must not appear in current calibration, validation, or sealed holdout
- identities and views are frozen before reconstruction
- candidate code, feature schema, model, and thresholds are frozen before labels are opened
- reviewers are blind to score and machine metrics
- no tuning is allowed after fresh-confirmation results are observed
- a changed candidate requires a new fresh confirmation set

## 8. Fresh-confirmation PASS gate

The frozen candidate must satisfy both layers.

Discrimination:

- 95% object-cluster-bootstrap lower bound > 0.5 for accept boundary
- 95% object-cluster-bootstrap lower bound > 0.5 for reject boundary
- 95% object-cluster-bootstrap lower bound > 0.5 for ordinal concordance

Operating point, using already-frozen thresholds:

- upper confidence bound of publish error <= approved publish budget
- upper confidence bound of reject error <= approved reject budget
- lower confidence bound of coverage >= approved minimum coverage

No threshold movement is allowed.

## 9. Exact prerequisites for opening holdout100

holdout100 may be opened only when all are true:

1. production-observability audit PASS
2. candidate implementation frozen by Git commit SHA
3. feature schema frozen
4. nested object-group development discrimination gate PASS
5. product risk budget explicitly approved and versioned
6. tau_reject and tau_publish frozen from development OOF predictions
7. fresh 10-object confirmation protocol frozen before data generation
8. fresh confirmation PASS with no tuning
9. QA and lineage committed
10. exactly one candidate and one operating point nominated for holdout

Then and only then:

~~~text
holdout100 → one-time final evaluation
~~~

If holdout fails, it is a failed final confirmation. It cannot be recycled into tuning evidence while still being called a holdout.

## 10. Consequences

Stop doing:

- adding another metric merely because M0 has room for improvement
- optimizing against the old five-object validation AUC
- treating GT-mesh metrics as deployable features
- discarding borderline examples from the final decision policy
- row-random CV
- opening holdout because a single pooled AUC looks strong

Start doing:

- require production-observability first
- evaluate unseen object identity as the primary generalization problem
- use three-state selective decisions
- report object-balanced discrimination
- report risk/coverage rather than a single binary threshold
- require fresh object-level confirmation before holdout

## 11. Current blocker

The redesign itself is complete.

The only intentionally unresolved governance input is:

~~~text
max_publish_error
max_reject_error
min_coverage
~~~

These values must represent intended product behavior. They cannot be inferred honestly from the current labels without inventing tolerance.

No fresh confirmation may start until that budget is frozen.

Canonical machine-readable contract:

[contracts/quality_gate_target_evaluation_v1.json](../contracts/quality_gate_target_evaluation_v1.json)
