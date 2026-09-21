# Image2Asset — Research Lineage

> **North Star:** Biến một ảnh 2D thành tài sản 3D có thể kiểm chứng, tái lập và hướng tới triển khai production trên phần cứng phổ thông — không đánh đổi độ tin cậy lấy một demo “trông có vẻ chạy”.

## Governance

This repository was bootstrapped at **R2.1-B v2.2.0**.

The original workstation keeps the historical run ZIPs, large GLBs, datasets, model caches, and earlier source packages. Git does **not** pretend those missing source snapshots were historical commits.

From this bootstrap forward:

- lineage is append-only;
- failures remain recorded;
- architecture, quality, and performance evidence remain separate;
- one variable changes per experiment;
- no holdout is opened before a candidate gate is frozen;
- no result is promoted from an unrun or failed gate.

## R1 — Real model integration

Model family: TripoSR.

Pinned source/model provenance was frozen before controlled experiments.

### R1 CPU smoke

Observed:

- 3/3 cases completed;
- completion = 1.0;
- structural = 1.0;
- architecture gate PASS;
- median model runtime approximately 38.1 s;
- median total runtime approximately 44.7 s.

Conclusion:

```text
REAL MODEL INTEGRATION: PASS
```

### R1 controlled24

24 synthetic controlled cases, 8 classes × 3 viewpoints.

Observed:

- 24/24 completed;
- median ICP-aligned Chamfer ≈ 0.0893;
- p90 ≈ 0.1404;
- median F@0.10 ≈ 0.7052.

No arbitrary production quality threshold was declared.

### R1 preprocessing A/B

A preprocessing-mismatch hypothesis was tested.

Result:

```text
NO SYSTEMATIC PREPROCESSING UPLIFT
```

Some classes improved and others regressed. Preprocessing mismatch was not supported as the principal explanation for hard-surface quality failures.

### R1 XPU

Intel Arc XPU path was isolated from the preserved CPU runtime.

Observed:

- paired smoke 3/3 PASS;
- structural parity PASS;
- practical geometry parity PASS;
- median model speedup ≈ 3.19×;
- median total speedup ≈ 2.70×.

Historical XPU controlled24 was **not run** and must not be retroactively marked PASS.

---

## R2 — Real staging and quality calibration

Purpose:

> determine whether the system can decide whether a generated asset is good enough to publish or should be rejected/retried.

Primary real dataset: YCB Object and Model Set.

Scope of quality calibration:

```text
reconstruction-quality-conditioned-on-clean-segmentation
```

Not a final production background-removal threshold.

### R2 staging

Frozen split design:

```text
calibration  300 / 15 object identities
validation   100 / 5 object identities
holdout      100 / 5 object identities
```

Split is by object identity.

A pilot initially contaminated the original holdout identities. The protocol was repaired before threshold fitting by replacing the affected holdout identities.

Repaired prepare result:

```text
500 staged cases
300 calibration
100 validation
100 fresh sealed holdout
0 duplicate IDs
0 rejected source masks
```

### R2 calibration400

Initial reliability:

```text
396 / 400 = 99%
```

Four cases failed during the original run.

This historical reliability remains immutable.

### R2 replay4

The four missing calibration cases were replayed once under frozen conditions.

Result:

```text
4 / 4 PASS
```

Interpretation:

- historical reliability remains 396/400;
- quality-calibration matrix becomes 400/400 metric rows after the predeclared replay merge;
- replay recovery does not identify the original runtime root cause.

### Human-reviewed utility labels

A blind agent-prelabel pass was manually inspected/confirmed by the project owner.

For the current metric research the labels are classified as:

```text
AGENT-PRELABELED
+ HUMAN-AUDITED / HUMAN-CONFIRMED
```

Frozen review set:

```text
120 cases
31 accept
17 borderline
72 reject
```

Binary model fitting excludes borderline:

```text
70 calibration binary rows
33 validation binary rows
```

The independent agent-vs-human inter-rater question is not used as a blocker for this R2 metric-calibration chain.

---

## R2.1-A — Global silhouette family

Question:

> Do source/render silhouette features add utility-predictive value beyond the four global 3D metrics?

Baseline metrics:

- ICP-aligned Chamfer;
- surface p95;
- F@0.05;
- F@0.10.

### R2.1-A.c

Canonical-render silhouette features were tested.

Observed:

```text
M0 baseline validation AUC       0.8846
M1 silhouette-only validation    0.6308
M2 combined validation           0.8385

M2-M0 validation AUC            -0.0462
M2-M0 calibration LOOO          +0.0043
M2-M0 balanced accuracy         -0.0769
M2-M0 reject recall             +0.0000
```

Frozen verdict:

```text
INCONCLUSIVE
```

A specific nuisance was identified: source views varied while the canonical Blender render used a fixed diagonal camera.

### R2.1-A.d

Targeted follow-up changed only viewpoint nuisance handling.

The existing `final.glb` was projected from a frozen 26-direction camera set and matched to the source view before evaluating silhouette features.

Observed:

```text
M0 baseline validation AUC       0.8846
M1d multiview silhouette         0.5000
M2d combined                     0.8538

A.d vs A.c M1 validation        -0.1308
A.d vs A.c M1 calibration LOOO  -0.0043

M2d-M0 validation AUC           -0.0308
M2d-M0 calibration LOOO         -0.0096
balanced accuracy               -0.0500
reject recall                   -0.1000
```

Frozen verdict:

```text
FAIL_SILHOUETTE_FAMILY
```

Decision:

```text
CLOSE R2.1-A
DO NOT PROMOTE GLOBAL SILHOUETTE FEATURES
```

This result is immutable historical evidence.

---

## R2.1-B — Visible part-topology adequacy

Current active stage at repository bootstrap.

Hypothesis:

> Local visible part/topology preservation can detect reject-worthy failures such as missing handles, holes, protrusions, branch-like structures, or thin parts that global surface metrics miss.

Changed variable:

```text
measurement feature family only
```

Frozen:

- 120 reviewed labels;
- four baseline 3D metrics;
- calibration/validation object split;
- existing `final.glb` artifacts;
- exact R2.1-A.d `mv_best_direction` per case;
- holdout100 sealed.

Source-mask contract:

```text
staged500 RGBA alpha > 0
```

Mesh projection contract:

```text
exact orthographic triangle-union silhouette
```

Surface-point sampling is forbidden for topology extraction because QA showed that sparse point sampling can create false holes.

RGB re-segmentation is forbidden because neutral-background-colored object pixels can create false internal holes.

Features:- hole-count delta;- hole-area delta;
- skeleton endpoint delta;
- skeleton branch-cluster delta;
- normalized skeleton-length log delta;
- multi-scale erosion area-survival delta;
- multi-scale erosion component delta;
- concavity delta.

Models:

```text
M0  = baseline four 3D metrics
M1b = part-topology only
M2b = M0 + part-topology
```

Predeclared verdicts:

```text
PASS_PROMOTE
FAIL_PART_TOPOLOGY
INCONCLUSIVE
```

QA before workstation execution:

```text
self-test                   7/7 PASS
synthetic integration      24/24 PASS
real replay4 GLB smoke      2/2 PASS
final QA                   32/32 PASS
holdout100 accessed           NO
```

Status at repository bootstrap:

```text
R2.1-B CODED
QA PASS
WORKSTATION EXPERIMENT NOT YET INGESTED INTO THIS LINEAGE
HOLDOUT100 SEALED
```

## Repository history boundary

The Git commit history starts from the R2.1-B bootstrap because complete earlier source snapshots are not all available in the current synchronized workspace.

Historical run artifacts remain backed up on the project workstation.

Future experiments should be committed normally so Git history itself becomes the authoritative implementation history from this point forward.

---

## R2.1-B — Actual workstation result

Evidence bundle:

```text
r2_1_b_results.zip
SHA256 8ad7c6d4a31dfcb9b153974bd91a099959c7ccb5bb7a1a747d49d3697c629f02
```

Feature provenance preserved:

```text
calibration artifact SHA256
0fbc46b31adf8fa4bb5bb576306dac3fe39611f86416679c7a4065868c4a44c5

replay4 artifact SHA256
f1841c590c8779271d43f4b9a34f427de638fc28d8c16bb276484b7b3dc46967

cases                120
artifact origin       118 calibration400 + 2 replay4
holdout accessed      NO
```

Frozen verdict:

```text
INCONCLUSIVE
```

Observed:

```text
M0 baseline validation AUC       0.8846
M0 calibration LOOO AUC          0.6891
M0 validation balanced accuracy  0.8481
M0 validation reject recall      0.8500

M1b topology validation AUC      0.5769
M1b calibration LOOO AUC         0.4455

M2b combined validation AUC      0.9000
M2b calibration LOOO AUC         0.5769
M2b validation balanced accuracy 0.7308
M2b validation reject recall     1.0000
```

Incremental M2b minus M0:
```text
validation AUC              +0.0154
calibration LOOO AUC        -0.1122
validation balanced accuracy -0.1173
validation reject recall    +0.1500
```

Interpretation:

- the preregistered PASS gate was not met;
- the preregistered FAIL gate was not met;
- part-topology alone generalized weakly;
- the combined model increased reject recall on the fixed validation split, but this came with substantially lower balanced accuracy and materially worse object-level calibration LOOO AUC;
- therefore the part-topology family is **not promoted** into the production quality gate;
- no additional feature family is opened automatically.

Decision:

```text
R2.1-B = INCONCLUSIVE
DO NOT PROMOTE M1b/M2b
STOP FOR EXPLICIT QUALITY-GATE STRATEGY REVIEW
HOLDOUT100 REMAINS SEALED
```

Small evidence snapshots are committed under `evidence/r2_1_b/`.

The local full calibration ZIP path is not required to interpret this completed experiment. Its content identity is preserved by SHA256 above. If a future reproduction requires the original asset bundle and it is no longer present, recovery must be treated as a separate artifact-reconstruction task rather than silently substituting another ZIP.


---

## R2.1 Quality-Gate Strategy Review — COMPLETE

Trigger:

```text
R2.1-A silhouette      FAIL / CLOSED
R2.1-B part-topology   INCONCLUSIVE / NOT PROMOTED
```

No new feature family was introduced.
No reconstruction was run.
`holdout100` was not accessed.

The review reproduced M0 exactly from the frozen 120-case table:

```text
M0 calibration AUC           0.7885
M0 validation AUC            0.8846
M0 calibration LOOO AUC      0.6891
mixed-object-fold macro AUC   0.6270
```

### Pair decomposition

Validation:

```text
within-object AUC     0.7879
within pairs          33
cross-object AUC      0.8987
cross pairs           227
cross-pair fraction   0.873
```

Calibration leave-one-object-out:

```text
within-object AUC     0.7547
cross-object AUC      0.6852
cross-pair fraction   0.943
```

Interpretation:

The fixed validation AUC is dominated by cross-object comparisons. The five validation identities line up favorably with the learned M0 score, while unseen calibration identities expose weaker transfer.

Concrete mixed-label held-out failures include:

```text
013_apple    AUC 0.50
016_pear     AUC 0.00
048_hammer   AUC 0.17
```

The aggregate metric direction is not invariant across objects. In both calibration and validation, human ACCEPT rows have higher median Chamfer/p95 and lower median F-scores than REJECT rows. This is opposite to a simple universal geometric-quality interpretation.

M0 does not receive object identity explicitly, but its GT metric vector encodes object morphology / reconstruction difficulty strongly enough to behave as an object-conditioned proxy.

### Collinearity

Approximate VIF on calibration:

```text
Chamfer   26.99
p95       14.74
F@0.05     6.29
F@0.10    14.34
```
Therefore individual coefficient signs must not be interpreted as stable physical effects.
### Operational strategy finding

M0 depends on GT mesh:

- Chamfer
- surface p95
- F-score

A production user supplies an image, not a ground-truth mesh.

Therefore:

```text
M0 ROLE = OFFLINE RESEARCH ORACLE / DIAGNOSTIC ONLY
M0 MUST NOT BE FROZEN AS THE PRODUCTION QUALITY GATE
```

### Strategy decision

```text
R2.1-A silhouette       CLOSED / DO NOT PROMOTE
R2.1-B part-topology    INCONCLUSIVE / DO NOT PROMOTE
M0                      OFFLINE ORACLE ONLY
holdout100              REMAINS SEALED
```

Do not open another feature family yet.

The next scientific task is:

```text
QUALITY-GATE TARGET / EVALUATION REDESIGN
```

This redesign must freeze, before any new feature experiment:

1. offline-oracle-only signals;
2. production-observable signals;
3. object-group generalization as a primary selection gate;
4. secondary fixed-validation use;
5. abstain / borderline policy;
6. operating-point selection rule;
7. exact prerequisites for opening `holdout100`.

Evidence and reproducible audit code:

- `docs/R2_1_QUALITY_GATE_STRATEGY_REVIEW.md`
- `docs/R2_1_QUALITY_GATE_STRATEGY_REVIEW_QA.md`
- `analysis/r2_1_quality_gate_review/`
- `evidence/r2_1_quality_gate_review/M0_GENERALIZATION_AUDIT.json`


---

## R2.2 — Quality-Gate Target / Evaluation Redesign — COMPLETE

Trigger:

~~~text
R2.1-A silhouette      FAIL / CLOSED
R2.1-B part-topology   INCONCLUSIVE / NOT PROMOTED
M0                     offline oracle only
~~~

No new feature family was introduced.
No reconstruction was run.
holdout100 was not accessed.

### Target redesign

The production gate is no longer a forced binary accept/reject classifier.

Frozen target:

~~~text
ACCEPT       → eligible for automatic publish
BORDERLINE   → ABSTAIN / manual review / retry / fallback
REJECT       → must not publish
~~~

A future candidate emits a scalar utility score u:

~~~text
u <= tau_reject                  → REJECT
tau_reject < u < tau_publish     → ABSTAIN
u >= tau_publish                 → PUBLISH
~~~

A borderline case auto-published or auto-rejected counts as an error for that side.

### Signal governance

Oracle-only:
- GT-mesh Chamfer- GT-mesh surface p95
- GT-mesh F-score- human review label
- object identity
- holdout-derived information

Production candidates may use only signals available before the publish decision:
- source image
- clean segmentation if part of the production preprocessing contract
- generated 3D asset
- renders derived from that asset
- runtime/provenance metadata available at inference time

Therefore:

~~~text
M0 = OFFLINE RESEARCH ORACLE / DIAGNOSTIC
M0 ≠ PRODUCTION QUALITY GATE
~~~

### Data-governance redesign

The previously fixed five-object validation split has been examined repeatedly during R2 and R2.1.

It is therefore reclassified as development-visible.

From R2.2 forward:

~~~text
current 120 reviewed cases
= development-visible evidence
~~~

The historical calibration/validation labels remain for lineage only.

Random row/view CV is forbidden.

Development evaluation must use nested grouping by object identity.

### Primary evaluation

Candidate selection uses outer object-group OOF predictions.

Primary threshold-free metrics:

- object-balanced AUC: ACCEPT vs {BORDERLINE, REJECT}
- object-balanced AUC: REJECT vs {BORDERLINE, ACCEPT}
- object-balanced ordinal concordance

Object-pair cells are equally weighted so repeated views from a few object identities cannot dominate the score.

Eligibility gate:

~~~text
95% object-cluster-bootstrap lower bound > 0.5
~~~

must hold for all three discrimination metrics.

### Selective risk / coverage

Production operating-point evaluation uses:

~~~text
publish_error = P(label != ACCEPT | PUBLISH)
reject_error  = P(label != REJECT | REJECT)
coverage      = (PUBLISH + REJECT) / all cases
~~~

The evaluator produces the risk/coverage frontier for tau_reject < tau_publish.

The following product-risk values are intentionally unresolved:

~~~text
max_publish_error
max_reject_error
min_coverage
~~~

They must be explicitly approved before fresh confirmation. They are not inferred from current data because they represent product policy, not a scientific constant.

### Fresh confirmation

The old five-object validation role is replaced with a prospective confirmation set:

~~~text
10 new object identities
x 10 frozen views
= 100 fresh cases
~~~

The identities must be absent from all current calibration, validation, and sealed holdout identities.

For approximately the same 100-case review cost, this doubles independent object groups relative to the old five-object design because object/morphology composition is the observed generalization failure mode.

Candidate code, feature schema, model, and thresholds must be frozen before fresh labels are opened.

A changed candidate cannot reuse a failed confirmation set as if it were fresh.

### Holdout opening prerequisites

holdout100 may be opened only after:
1. production-observability audit PASS
2. candidate implementation frozen by commit SHA
3. feature schema frozen
4. nested object-group development discrimination gate PASS
5. product risk budget approved and versioned
6. tau_reject / tau_publish frozen from development OOF predictions
7. fresh 10-object confirmation protocol frozen before data generation
8. fresh confirmation PASS without tuning
9. QA and lineage committed
10. one candidate and one operating point nominated

Then and only then:

~~~text
holdout100 → one-time final evaluation
~~~

### Implementation / QA

Machine-readable contract:

- contracts/quality_gate_target_evaluation_v1.json

Evaluator:

- analysis/quality_gate_eval/evaluate_selective_gate.py
- analysis/quality_gate_eval/test_evaluate_selective_gate.py

Documentation:

- docs/R2_2_QUALITY_GATE_TARGET_EVALUATION_REDESIGN.md
- docs/R2_2_QUALITY_GATE_TARGET_EVALUATION_QA.md

QA result:

~~~text
redesign evaluator tests     10/10 PASS
Python compile                    PASS
holdout100 access                   NO
new feature family                  NO
~~~

Decision:

~~~text
R2.2 TARGET / EVALUATION REDESIGN = COMPLETE
HOLDOUT100 = SEALED
NEXT BLOCKER = EXPLICIT PRODUCT RISK BUDGET
NEXT RESEARCH CANDIDATE MUST BE PRODUCTION-OBSERVABLE
~~~


---

## R2.3 — Evaluation qualification and confirmation-power review — COMPLETE

R2.2 redesigned the target and evaluator. R2.3 checked whether that evaluator is scientifically usable before investing in a new production candidate.

### R2.3-A — Oracle qualification

M0 was regenerated as object-held-out OOF scores across all 20 development-visible identities.

M0 remains GT-mesh-dependent and therefore oracle-only.

Observed under the redesigned object-balanced evaluator:

~~~text
ACCEPT vs non-ACCEPT OB-AUC      0.6898
95% object-bootstrap CI          [0.5279, 0.8284]

REJECT vs non-REJECT OB-AUC      0.6665
95% object-bootstrap CI          [0.5222, 0.7895]

ordinal concordance              0.6552
95% object-bootstrap CI          [0.5205, 0.7624]
~~~

All lower bounds exceed 0.5.

Decision:

~~~text
R2.2 EVALUATOR = QUALIFIED BY ORACLE REFERENCE
M0 ROLE = OFFLINE ORACLE ONLY
~~~

### R2.3-B — Legacy observable diagnostics

The already-existing production-observable diagnostics were tested in their original higher-is-better orientation:

- observable_fidelity
- silhouette_iou
- color_consistency
- edge_consistency

None passed the redesigned discrimination gate.

Decision:

~~~text
LEGACY OBSERVABLE v1 = FAIL
DO NOT PROMOTE~~~

A post-hoc inverted silhouette score numerically looked stronger, but this is diagnostic-only because the orientation was chosen after seeing results and R2.1-A had already closed the silhouette family.

### R2.3-C — Risk-budget power qualification
The prospective product-risk policy under review is:

~~~text
max_publish_error = 5%
max_reject_error  = 10%
min_coverage      = 50%
~~~

Zero-error one-sided 95% feasibility requires at least:

~~~text
publish decisions >= 59
reject decisions  >= 29
total side decisions >= 88
~~~

The previous 100-case fresh-confirmation design is underpowered for this policy at 50% minimum coverage.

Prospective revision:

~~~text
20 new object identities
x 10 frozen views
= 200 fresh confirmation cases
~~~

Status:

~~~text
RISK BUDGET = PROVISIONAL / AWAITING EXPLICIT OWNER APPROVAL
FRESH CONFIRMATION SIZE = PROVISIONALLY REVISED TO 200
HOLDOUT100 = SEALED
~~~

---

## R2.4-A — PO-META-v0 — FAIL

First preregistered production-observable candidate after R2.2.

Inputs were restricted to already-available production-time metadata / diagnostic observables:

- observable_fidelity
- silhouette_iou
- color_consistency
- edge_consistency
- model runtime
- total runtime
- triangle count
- GLB bytes

No GT mesh metric and no object identity was used as model input.

Fixed model:

~~~text
ridge ordinal regression
L2 = 1.0
REJECT=0, BORDERLINE=1, ACCEPT=2
outer evaluation = leave-one-object-out
no hyperparameter search
~~~

Observed:

~~~text
ACCEPT boundary OB-AUC       0.6614
95% CI                       [0.5134, 0.7989]

REJECT boundary OB-AUC       0.6032
95% CI                       [0.4926, 0.7014]

ordinal concordance          0.6141
95% CI                       [0.5076, 0.7089]
~~~

The reject-boundary lower confidence bound fails the >0.5 eligibility gate.

Decision:

~~~text
PO-META-v0 = FAIL_GROUP_DISCRIMINATION_GATE
DO NOT PROMOTE
DO NOT POST-HOC TUNE ON CURRENT 120 LABELS
~~~
Scientific consequence:

Cheap runtime / size / legacy observable metadata is insufficient. The next candidate must add genuinely new production-observable information.
---
## R2.4-B — PO-DINO-MVC-v1 — PREREGISTERED / READY FOR WORKSTATION RUN

New signal family:

~~~text
source image
vs
neutral multi-view renders of generated final.glb
using frozen DINO patch representation correspondence
~~~
Frozen before execution:

~~~text
encoder        facebook/dino-vitb16
revision       f010b0593df30cda23c40c5fb62811f21e53f5ec
fine-tuning    NO

source         staged RGBA alpha crop
preprocess     grayscale RGB, 224x224
views          fixed 26 directions
render         neutral geometry-only Blender render
patch mask     foreground occupancy >= 0.25
view score     symmetric nearest-neighbor cosine patch similarity
case score     max over 26 frozen views
label fitting  NO
~~~

Scientific hygiene:

- score generation receives a label-free case manifest;
- human labels are attached only after score generation;
- GT-mesh metrics are not read;
- object identity is metadata/grouping only, not a scoring feature;
- holdout100 remains sealed.

Pre-run QA:

~~~text
feature-library tests   6/6 PASS
governance tests        4/4 PASS
Python compile          PASS
real Blender/DINO run   NOT YET VERIFIED
~~~

Pass gate remains exactly R2.2:

~~~text
95% object-cluster-bootstrap lower bound > 0.5
for:
  ACCEPT boundary OB-AUC
  REJECT boundary OB-AUC
  ordinal concordance
~~~

If R2.4-B fails, the DINO model, view set, patch threshold, score definition, or preprocessing must not be tuned on the current labels under the same candidate ID.

Current state:

~~~text
R2.4-B = READY FOR WORKSTATION RUN
RISK BUDGET = STILL PROVISIONAL
HOLDOUT100 = SEALED
~~~

---

## R2.4-B — workstation attempt 1 — PRE-SCORE INFRASTRUCTURE FAILURE / NO SCIENTIFIC VERDICT

Date: 2026-09-19.

The first real workstation attempt reached artifact preparation:

~~~text
ASSET PREP PASS 120/120
~~~

but stopped before any PO-DINO score or R2.2 evaluation was produced.

Observed runtime failures:

~~~text
Blender 5.2.1 LTS
requested engine: BLENDER_EEVEE_NEXT
available Eevee identifier: BLENDER_EEVEE
result: Python TypeError before neutral rendering

facebook/dino-vitb16
requested revision: f010b0593df30cda23c40c5fb62811f21e53f5ec
local cache: missing
outgoing traffic: disabled because -AllowDownload was not supplied
result: model load failed before score generation
~~~

The log also exposed an execution-integrity defect: Blender could report a Python exception yet the parent orchestration continued to the DINO scoring command. Therefore the pre-score runtime boundary was not sufficiently fail-closed.

Scientific interpretation:

~~~text
PO-DINO-MVC-v1 scientific verdict = NOT YET EVALUATED
candidate ID                       = UNCHANGED
holdout100                         = SEALED
labels used for scoring            = NO
post-hoc tuning                    = NO
~~~

The candidate remains valid because no utility score was produced and no frozen scientific variable was changed after observing a result.
Runtime integrity patch:
- Blender 5.2 Eevee identifier fixed to `BLENDER_EEVEE`;
- Blender launched with `--python-exit-code 1`;
- stale render/score/evaluation outputs removed before rerun;
- render completeness gate requires exactly 120 cases × 26 frozen views = 3120 PNGs before scoring;- runtime-integrity self-test added; deleting one expected render must fail the gate;
- DINO model/revision, view set, preprocessing, patch occupancy threshold, scoring formula, max-view rule, label isolation, and R2.2 evaluation contract remain unchanged.

Static post-patch QA:

~~~text
runtime-integrity tests   5/5 PASS
Python syntax / AST           PASS
real Blender/DINO rerun   REQUIRED
~~~

Next action:

~~~text
git pull origin main
rerun the same R2.4-B candidate with -AllowDownload
audit provenance and apply the frozen R2.2 gate only after the run completes
~~~

---

## R2.4-B — pre-rerun runtime hardening — QA PASS

Date: 2026-09-19.

After the pre-score workstation failure was recorded, one additional execution-order risk was removed before rerun:

~~~text
previous order:
artifact prep → Blender 3120 renders → DINO load

hardened order:
artifact prep → pinned DINO model/revision preflight → Blender 3120 renders → score
~~~

Reason:

The first attempt already proved the local DINO cache was missing. Without an early preflight, a network/cache failure under `-AllowDownload` could occur only after the complete neutral-render stage, wasting the run while providing no scientific evidence.
This hardening does not read labels, GT metrics, object utility outcomes, or holdout data. It does not change the DINO model/revision, render views, preprocessing, patch threshold, scoring formula, or evaluation gate.

GitHub Actions verification:

~~~text
commit                     107d08bcf8e183549b91f5df0926e4ddb5961c5e
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    PASS
runtime-integrity count    6/6 PASS
~~~

Current state:

~~~text
PO-DINO-MVC-v1             NOT YET SCIENTIFICALLY EVALUATED
runtime hardening          PASS
workstation rerun          REQUIRED
rerun flag                 -AllowDownload
holdout100                 SEALED
~~~

---

## R2.4-B — workstation attempt 2 — PRE-SCORE DOWNLOAD ENVIRONMENT FAILURE / NO SCIENTIFIC VERDICT

Date: 2026-09-19.

Attempt 2 used the hardened preflight path and explicitly supplied `-AllowDownload`.

Observed:

~~~text
ASSET PREP PASS 120/120
DINO preflight executed before Blender
allow-download argument reached child process
facebook/dino-vitb16 cache missing
LocalEntryNotFoundError: outgoing traffic disabled or unavailable
Blender rendering did not start
no PO-DINO score produced
~~~

Independent repository verification confirmed that the frozen Hugging Face revision

~~~text
facebook/dino-vitb16
f010b0593df30cda23c40c5fb62811f21e53f5ec
~~~

exists and contains the expected model files. Therefore the failure is not attributable to an invalid frozen revision.

Scientific interpretation:

~~~text
PO-DINO-MVC-v1 scientific verdict = NOT YET EVALUATED
candidate ID                       = UNCHANGED
holdout100                         = SEALED
score generation                   = NOT REACHED
R2.2 evaluation                    = NOT REACHED
post-hoc tuning                    = NO
~~~

The failure occurred entirely before the scientific measurement boundary.

### Download-environment hardening

The runtime now gives `-AllowDownload` explicit subprocess semantics:

- when `-AllowDownload` is present, inherited `HF_HUB_OFFLINE` and `TRANSFORMERS_OFFLINE` are removed from the DINO subprocess environment;
- the same environment is used for the early model preflight and the later score-generation process;
- when `-AllowDownload` is absent, inherited offline flags remain untouched;
- no label, GT metric, holdout information, model parameter, render view, preprocessing rule, patch threshold, or score rule changes.

GitHub Actions verification:

~~~text
commit                     f3f3d4f11fde25958cd198b183df1b4bd81bf4a2
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    8/8 PASS
overall lightweight QA     PASS
~~~

Decision:

~~~text
ATTEMPT 2 = PRE_SCORE_DOWNLOAD_ENV_FAILURE
NO SCIENTIFIC VERDICT
RUNTIME FIX = QA PASS
NEXT = RERUN SAME CANDIDATE WITH -AllowDownload
IF PREFLIGHT STILL FAILS = INVESTIGATE EXTERNAL NETWORK / PROXY / FIREWALL
HOLDOUT100 = SEALED
~~~

---

## R2.4-B — workstation attempt 3 — EXTERNAL TLS RESET / NO SCIENTIFIC VERDICT

Date: 2026-09-19.

Attempt 3 reran the same frozen candidate after the download-environment patch.

Observed:

~~~text
ASSET PREP PASS 120/120
DINO DOWNLOAD POLICY remote enabled
cleared inherited offline flags:
  HF_HUB_OFFLINE
  TRANSFORMERS_OFFLINE

TLS/network request reached huggingface.co
ConnectionResetError [WinError 10054]
request aborted before config/model cache population
Blender stage NOT STARTED
PO-DINO scoring NOT STARTED
~~~

This attempt falsified the remaining runner-policy explanation for the download failure. The workstation process was no longer forced offline; the connection was reset on the external TLS/network path.

Scientific interpretation:

~~~text
PO-DINO-MVC-v1 scientific verdict = NOT YET EVALUATED
candidate ID                       = UNCHANGED
encoder identity                   = UNCHANGED
holdout100                         = SEALED
score generation                   = NOT REACHED
R2.2 evaluation                    = NOT REACHED
post-hoc tuning                    = NO
~~~

Therefore the next action must not alter model family, revision, preprocessing, views, patch threshold, score, or evaluation.

### Transport-only fallback — verified local snapshot

The frozen Hugging Face file metadata for `facebook/dino-vitb16` at revision

~~~text
f010b0593df30cda23c40c5fb62811f21e53f5ec
~~~

identifies `pytorch_model.bin` with SHA256:

~~~text
a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
~~~

A local-snapshot loading path was added solely to remove the network transport dependency.

Required local snapshot:
~~~text
config.json
pytorch_model.bin
~~~

Fail-closed verification:
1. `config.json` must match the frozen ViT-B/16 architecture fields;
2. `pytorch_model.bin` SHA256 must exactly equal the value above;
3. preflight verifies the snapshot before Blender;
4. scoring verifies it again immediately before model load;5. local load uses `local_files_only=True`;
6. provenance continues to record canonical model ID/revision and additionally records local load mode + weights SHA.

This is classified as:

~~~text
TRANSPORT CHANGE ONLY
SCIENTIFIC CANDIDATE CHANGE = NO
~~~

The PowerShell entry point now supports:

~~~text
-DinoModelDir <verified local snapshot directory>
~~~

and forbids combining it with `-AllowDownload`.

### QA

During implementation, intermediate commits `83a86ea...` and `cd7ebd9...` failed CI because the old runtime-integrity test still expected the previous preflight function signature. Those engineering integration failures were superseded by the updated test suite.

Final QA:

~~~text
commit                     ddfe0cad7a4a952ee9bc84d897603357778446d0
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    13/13 PASS
overall lightweight QA     PASS
~~~

Decision:

~~~text
ATTEMPT 3 = PRE_SCORE_EXTERNAL_TLS_RESET
NO SCIENTIFIC VERDICT
LOCAL VERIFIED SNAPSHOT PATH = READY
NEXT = ACQUIRE EXACT PINNED MODEL FILES → VERIFY SHA → RERUN SAME CANDIDATE
HOLDOUT100 = SEALED
~~~

---

## R2.4-B — workstation attempt 4 — POST-RENDER PATH RESOLUTION FAILURE / NO SCIENTIFIC VERDICT

Date: 2026-09-19.

Attempt 4 used the verified local DINO snapshot path and progressed through the full frozen neutral-render stage.

Observed:

~~~text
[120/120] R120 rendered 26 views
Blender quit

example Blender output path:
C:\r2_4_b_results\renders\R120\d+1+1+1.png
~~~

Immediately afterward, the verifier reported all 120 cases missing expected renders.

Root-cause analysis:

The run still passed a relative `out-dir` across the Python → Blender process boundary. Blender resolved the relative render root onto drive C:, while the Python orchestrator/verifier resolved its own relative path from the repository process on drive D:. The render job itself completed; the verifier was looking at a different filesystem root.

Classification:

~~~text
ATTEMPT 4 = POST_RENDER_PRE_SCORE_PATH_RESOLUTION_FAILURE
SCIENTIFIC VERDICT = NONE
PO-DINO SCORING = NOT REACHED
R2.2 EVALUATION = NOT REACHED
HOLDOUT100 = SEALED
~~~

No scientific candidate variable changed.

### Path fix and completed-render recovery

The runtime now:

1. resolves repository, output, render, and verifier paths to absolute paths before cross-process use;
2. prints the resolved output and render roots at run start;
3. supports `--existing-renders-dir` / PowerShell `-ExistingRendersDir`;
4. preserves existing renders and skips Blender when that recovery input is supplied;
5. requires exactly 120 cases × 26 frozen PNGs = 3120 files before scoring;
6. separates score/evaluation cleanup from render cleanup, so recovery cannot delete completed renders.

The completed attempt-4 renders under:

~~~text
C:\r2_4_b_results\renders
~~~

are therefore eligible for reuse, subject to the same exact 3120-file verifier.

QA:

~~~text
commit                     a2e7bc460a69bc856b6e98c923c2d3741cee936f
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    17/17 PASS
overall lightweight QA     PASS
~~~

Decision:

~~~text
DO NOT RENDER AGAIN
REUSE C:\r2_4_b_results\renders
NEXT = SAME VERIFIED DINO SNAPSHOT + EXISTING RENDERS → VERIFY 3120 → SCORE → R2.2 EVALUATION
CANDIDATE ID = UNCHANGED
HOLDOUT100 = SEALED
~~~

---

## R2.4-B — final workstation run — FAIL_GROUP_DISCRIMINATION_GATE

Date: 2026-09-19.

The hardened recovery path reused the completed frozen render set, passed the verified local DINO snapshot checks, completed label-free PO-DINO scoring for all 120 development-visible cases, attached labels only after scores were frozen, and reached the unchanged R2.2 evaluator.

Observed tail:

~~~text
[119/120] R119 score=0.493694 view=d+0+1+0
[120/120] R120 score=0.494890 view=d-1+0-1
LABEL ATTACH PASS 120
{
  "group_discrimination_eligible": false,
  "budget_complete": false,
  "selected_operating_point": null
}
R2.4-B complete
~~~

This is the first R2.4-B execution to cross the full scientific measurement boundary.

Frozen adjudication:

~~~text
PO-DINO-MVC-v1 = FAIL_GROUP_DISCRIMINATION_GATE
~~~

The reason is direct: under QG-TARGET-EVAL-v1.0, candidate eligibility requires the 95% object-cluster-bootstrap lower bound to exceed 0.5 for all three frozen discrimination metrics. The canonical evaluator returned:

~~~text
group_discrimination_eligible = false
~~~

The following fields do not alter that verdict:

~~~text
budget_complete          = false
selected_operating_point = null
~~~

because the R2.4-B candidate contract explicitly states that the product risk budget is not required for this discrimination stage.

Governance consequences:

~~~text
candidate                     CLOSED
post-hoc tuning               FORBIDDEN on current 120 labels
DINO model/revision changes   require NEW candidate
view-set changes              require NEW candidate
preprocessing changes         require NEW candidate
patch-threshold changes       require NEW candidate
view-score changes            require NEW candidate
case-score changes            require NEW candidate
holdout100                    SEALED
~~~

Exact metric values, confidence intervals, and scorer provenance are not present in the console excerpt and must still be ingested from the workstation result files before the evidence package is considered complete:

~~~text
r2_4_b_results/evaluation/QUALITY_GATE_EVAL.json
r2_4_b_results/po_dino_scores_unlabeled.csv.provenance.json
r2_4_b_results/po_dino_scores_unlabeled.csv
r2_4_b_results/po_dino_oof.csv
r2_4_b_results/evaluation/RISK_COVERAGE_FRONTIER.csv
~~~

Those files are required for detailed failure-mode analysis, but they are not required to decide PASS versus FAIL because the frozen evaluator's eligibility boolean already encodes the preregistered gate.

Decision:

~~~text
R2.4-B = FAIL_GROUP_DISCRIMINATION_GATE
CLOSE PO-DINO-MVC-v1
DO NOT TUNE SAME CANDIDATE
INGEST COMPLETE EVIDENCE
THEN ANALYZE FAILURE MODES AND DESIGN ANY NEXT CANDIDATE PROSPECTIVELY
HOLDOUT100 REMAINS SEALED
~~~

---

## R2.4-B — final evidence ingest and failure-mode decomposition — COMPLETE

Date: 2026-09-19.

The complete workstation evidence bundle was ingested after the frozen R2.2 evaluator had already adjudicated PO-DINO-MVC-v1 as FAIL_GROUP_DISCRIMINATION_GATE.

Original uploaded bundle:

~~~text
R2_4_B_FINAL_EVIDENCE.zip
SHA256 6fd3eb784ce555b3e32d21548e1e521ec9448592b28d27134a7a4f635a34ff65
~~~

Canonical evaluator result:

~~~text
ACCEPT vs non-ACCEPT object-balanced AUC
point 0.6441320518
95% CI [0.5306386187, 0.7554714102]
gate PASS

REJECT vs non-REJECT object-balanced AUC
point 0.5273598768
95% CI [0.3906067944, 0.6411529818]
gate FAIL

ordinal object-balanced concordance
point 0.5313070955
95% CI [0.4018241013, 0.6300704505]
gate FAIL
~~~

The exact frozen gate requires all three lower bounds > 0.5. Therefore the existing verdict remains immutable:

~~~text
PO-DINO-MVC-v1 = FAIL_GROUP_DISCRIMINATION_GATE
~~~

### Provenance audit

Observed:

~~~text
model                  facebook/dino-vitb16
requested revision     f010b0593df30cda23c40c5fb62811f21e53f5ec
load mode              local_verified_snapshot
weights SHA256          a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
device                 xpu
cases                  120
labels during scoring  false
holdout accessed       false
~~~

The local loader reports resolved_commit_hash = null, which is expected for a direct local path. The archived provenance does not include exact config.json SHA256. Runtime did validate frozen ViT-B/16 architecture fields, so the completed run is retained, but future local-snapshot stages must record config hash explicitly.

Repository evidence snapshots are normalized UTF-8 text copies. Original byte identities are frozen in:

~~~text
evidence/r2_4_b/final/EVIDENCE_HASHES.json
~~~

### Failure-mode decomposition

Label score means:

~~~text
ACCEPT       0.488945
BORDERLINE   0.466200
REJECT       0.465029
~~~

Object-balanced pairwise ordering:

~~~text
ACCEPT > BORDERLINE    0.678031
ACCEPT > REJECT        0.643283
BORDERLINE > REJECT    0.466837
~~~

Therefore the failure is concentrated at the BORDERLINE ↔ REJECT boundary. ACCEPT-side separation is materially stronger, while borderline and reject scores nearly collapse and are slightly inverted under the object-balanced pairwise diagnostic.

Descriptive variance decomposition:

~~~text
eta²(object_id)     0.433550
eta²(review_label)  0.055950
~~~

Cross-object vs within-object cell means:

~~~text
                    within      cross
ACCEPT AUC          0.488903    0.655220
REJECT AUC          0.435479    0.535350
ordinal             0.389805    0.543612
~~~

This supports a strong object/morphology confound interpretation. The scalar varies much more with object identity than with utility label, and within-object quality ordering is weak.

Severe rank inversions also exist:

~~~text
highest score:
R012 / 024_bowl__v12 / REJECT / 0.614022

low ACCEPT example:
R063 / 008_pudding_box__v09 / ACCEPT / 0.386159
~~~

The stored frontier is poor as a diagnostic as well: no point satisfies the provisional 5% publish / 10% reject / 50% coverage numbers. Those values remain non-operational because the owner risk budget is not approved and they are not used to reinterpret the frozen gate.

### Unresolved mechanism

The R2.4-B archive stores only the final max-over-26 score and best_view. It does not store the complete 26-view score vector.

Therefore the evidence does not yet distinguish:

~~~text
H-FM1  representation / tested-summary insufficiency
H-FM2  max-view opportunism
H-FM3  object/morphology confound
~~~

H-FM3 already has strong descriptive support, but representation-vs-aggregation remains unresolved.

---

## R2.4-B-FMD — preregistered diagnostic stage OPEN

R2.4-B-FMD is opened strictly as a diagnostic stage.

It does not reopen PO-DINO-MVC-v1 and does not create PO-DINO-MVC-v2.

Frozen extraction:

~~~text
same 120 development-visible cases
same staged500 sources
same frozen 26 neutral renders
same DINO model / weights / preprocessing / view score
labels forbidden during extraction
120 × 26 = 3120 per-view rows
holdout100 SEALED
~~~

Frozen label-blind case summaries:

~~~text
max
mean
median
q25
q10
min
population std
range
top1-minus-top2
top1-minus-median
~~~

The regenerated max must reproduce the archived R2.4-B score for every case within 1e-6 before diagnostic analysis is allowed.

Diagnostic hypothesis rules are frozen in:

~~~text
docs/R2_4_B_FMD_PROTOCOL.md
~~~

Governance:

~~~text
candidate promotion from FMD      FORBIDDEN
new score selection on 120 labels FORBIDDEN
new candidate                     NOT YET OPEN
fresh identities                  REQUIRED for any later confirmatory candidate
holdout100                        SEALED
~~~

Implementation:

~~~text
r2_4_b/diagnostics/extract_per_view_scores.py
r2_4_b/diagnostics/analyze_fmd.py
RUN_R2_4_B_FMD_WINDOWS.ps1
~~~

GitHub Actions on commit 4d71f113f656482e0c075462e5f87ad3904ed70b:

~~~text
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    PASS
FMD contract tests         PASSoverall lightweight QA     PASS
~~~

Decision:

~~~text
R2.4-B                   CLOSED / FAIL_GROUP_DISCRIMINATION_GATE
PO-DINO-MVC-v1           CLOSED
R2.4-B-FMD               PREREGISTERED / READY FOR WORKSTATION
PO-DINO-MVC-v2           NOT OPEN
holdout100               SEALED
NEXT                      EXTRACT 3120 PER-VIEW SCORES → RUN FROZEN FMD ADJUDICATOR
~~~

---

## R2.4-B-FMD — workstation attempt 1 — PRE-EXTRACTION PATH RESOLUTION FAILURE / NO DIAGNOSTIC VERDICT

Date: 2026-09-19.

The first FMD workstation attempt did not reach the diagnostic extraction loop.

Observed:

~~~text
=== R2.4-B-FMD LABEL-FREE EXTRACTION ===
local DINO snapshot loaded
FileNotFoundError:
C:\Users\minht\r2_4_b_results\assets\case_manifest.csv
~~~

Root cause:

The PowerShell wrapper kept the default CaseManifest, ArchivedOof, and OutDir as relative paths and then used .NET GetFullPath directly. On this workstation, the process current directory used by .NET was C:\Users\minht, not the repository root on D:. Therefore the default case-manifest path was resolved outside the repository.

Classification:

~~~text
PRE_EXTRACTION_PATH_RESOLUTION_FAILURE
NO DIAGNOSTIC VERDICT
~~~

Scientific boundary:

~~~text
case manifest read           NO
per-view extraction loop     NOT STARTED
3120 per-view score rows     NOT PRODUCED
labels used                  NO
H-FM1/H-FM2/H-FM3            NOT ADJUDICATED
PO-DINO-MVC-v1               REMAINS CLOSED
holdout100                   SEALED
~~~

The ViT loader emitted a warning that pooler weights were newly initialized. FMD and parent R2.4-B use last_hidden_state patch tokens only; the pooler output is not read. Therefore this warning does not alter the frozen measurement path and no loader/model change was made.

### Path fix

The wrapper now uses a repository-root-aware path resolver:

~~~text
relative path  → resolve against repository root
absolute path  → preserve as absolute
~~~

Resolved paths are validated before invoking the extractor.

The contract test additionally forbids regression to direct GetFullPath(CaseManifest) behavior.

QA:

~~~text
commit                     661f4615edca11251f58a709e08cff73a623e6f1
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    PASS
FMD contract tests         14/14 PASS
GitHub Actions             PASS
~~~

Decision:

~~~text
R2.4-B-FMD = PREREGISTERED / NOT YET SCIENTIFICALLY RUN
NEXT = RERUN SAME FROZEN FMD PROTOCOL
NO MODEL CHANGE
NO AGGREGATOR CHANGE
NO LABEL USE DURING EXTRACTION
HOLDOUT100 = SEALED
~~~

---

## R2.4-B-FMD — FINAL DIAGNOSTIC RESULT

Date: 2026-09-19.

The rerun completed the preregistered label-free extraction and the frozen diagnostic adjudicator.

Extraction:

~~~text
120 cases × 26 frozen views = 3120 rows
labels accessed during extraction = false
holdout accessed = false
~~~

Model provenance:

~~~text
facebook/dino-vitb16
revision f010b0593df30cda23c40c5fb62811f21e53f5ec
weights SHA256 a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
config SHA256  b87c0270b97db085fd82cf114a761fd0f62ae7914fbd407c752a2260646b689c
device XPU
~~~

Consistency gate:

~~~text
archived R2.4-B max vs regenerated FMD max
max_abs_diff = 0.0
tolerance    = 1e-6
PASS
~~~

Exact artifacts were committed under:

~~~text
evidence/r2_4_b_fmd/
  FMD_RESULT.json
  PER_VIEW_SCORES.provenance.json
  PER_VIEW_SCORES.csv
  CASE_SUMMARIES_UNLABELED.csv
  ARTIFACT_HASHES.json
~~~

### H-FM1 — representation / tested-summary insufficiency

Frozen verdict:

~~~text
SUPPORTED
~~~

All preregistered summaries fail to establish both REJECT discrimination and ordinal concordance with lower 95% object-cluster-bootstrap CI > 0.5.

~~~text
summary    reject OB-AUC CI95          ordinal CI95
max        [0.3945, 0.6350]            [0.4040, 0.6241]
mean       [0.3203, 0.5826]            [0.3356, 0.5811]
median     [0.3358, 0.6095]            [0.3428, 0.5932]
q25        [0.2345, 0.4321]            [0.2577, 0.4611]
q10        [0.2624, 0.4519]            [0.2810, 0.4737]
~~~

Claim boundary:

This supports insufficiency of the tested DINO patch-similarity view-score summary family for the reject/ordinal target. It does not claim that all DINO representations are useless.

### H-FM2 — max-view opportunism

Frozen verdict:

~~~text
NOT SUPPORTED
~~~

Paired object-cluster-bootstrap differences versus max:

~~~text
median - max
  reject   -0.0511  CI95 [-0.1202,  0.0197]
  ordinal  -0.0537  CI95 [-0.1207,  0.0115]

q25 - max
  reject   -0.1938  CI95 [-0.3151, -0.0524]
  ordinal  -0.1738  CI95 [-0.2715, -0.0465]
~~~

Median does not reliably improve on max and q25 is significantly worse on both target dimensions.

Therefore replacing max with a lower-tail / robust aggregator is not supported as the explanation or fix.

### H-FM3 — object/morphology confound

Frozen verdict:

~~~text
NOT SUPPORTED under the preregistered conjunction
~~~

Object identity remains a strong descriptive source of variance:

~~~text
summary    eta² object    eta² label
max        0.43355        0.05595
median     0.38001        0.02259
q25        0.51998        0.08712
~~~
However q25 violates the required ordinal condition:

~~~text
q25 ordinal within-object = 0.380314
q25 ordinal cross-object  = 0.355536

required for H-FM3:
within-object < cross-object

observed:
within-object > cross-object
~~~

Therefore the earlier max-only morphology pattern remains a useful descriptive warning but is not promoted into the frozen H-FM3 mechanism claim.

### Scientific interpretation

The FMD result rules out the most immediate rescue path:

~~~text
DO NOT replace max with mean/median/q25/q10
DO NOT reopen PO-DINO-MVC-v1
DO NOT fit a new scalar aggregator on the same 120 labels
~~~

The evidence instead points to a deeper limitation of the tested patch-similarity representation/score family.

The current symmetric patch nearest-neighbor cosine score uses foreground token embeddings as unordered sets during final matching. Permuting already-encoded patch-token order leaves the score unchanged because row/column maxima of the cosine matrix are permutation invariant.

This identifies a specific capability gap worth mechanistic testing:

~~~text
spatial arrangement / correspondence coherence is discarded by the final matching score
~~~

This architectural property is not yet claimed as the cause of the observed utility failure.

Decision:

~~~text
R2.4-B-FMD     COMPLETE
H-FM1          SUPPORTED
H-FM2          NOT SUPPORTED
H-FM3          NOT SUPPORTED
PO-DINO-MVC-v1 CLOSED
holdout100     SEALED
NEXT           diagnostic-only spatial-correspondence mechanism probe
~~~

---

## R2.5-A-SCD — Spatial Correspondence Diagnostic — PREREGISTERED

Date: 2026-09-19.

Trigger:

~~~text
R2.4-B-FMD
H-FM1 representation/tested-summary insufficiency = SUPPORTED
H-FM2 max-view opportunism = NOT SUPPORTED
H-FM3 object/morphology confound = NOT SUPPORTED under frozen rule
~~~

Therefore the next step does not alter the encoder, view selector, or scalar aggregator. It tests one narrower mechanism:

> Does spatial coherence in the existing DINO cosine nearest-neighbor matches carry reject/ordinal utility information that the unordered parent scalar discards?

### Architectural motivation

The parent score computes cosine nearest-neighbor matching over foreground patch token sets and then averages row/column maxima.

Therefore, after encoding:

~~~text
permuting token order does not change the parent cosine score
~~~

because row/column maxima of the similarity matrix are permutation invariant.

This is a capability property of the score, not yet a causal explanation of the R2.4-B failure.

### Frozen changed variable

Only one new diagnostic measurement is introduced:

~~~text
spatial coherence of the frozen parent best-view patch matches
~~~

The parent best view remains the exact max-cosine view frozen in R2.4-B-FMD.

No alternative view selection is allowed.

For each case, source-to-render and render-to-source cosine nearest-neighbor assignments are converted to normalized 2D patch-grid coordinates. A 2D similarity Procrustes transform is fitted independently in each direction, allowing translation, isotropic scale, rotation, and reflection.

Frozen quantities:

~~~text
spatial_distortion = mean(forward normalized RMS, backward normalized RMS)
spatial_coherence  = -spatial_distortion
~~~

### Consistency gates

Before label analysis:

~~~text
PER_VIEW_SCORES.csv SHA256
31a5d72c6cb3022cda279cff1491b9853725e910271703275758a3d9b4852fcf

each case has exactly 26 frozen views

abs(recomputed parent score - frozen parent score) <= 1e-6
for all 120 cases
~~~

Any violation terminates the stage without a mechanism verdict.

### Primary hypothesis

~~~text
H-SCD1 — missing spatial-coherence signal
~~~

After label-free extraction is frozen, spatial_coherence is evaluated with the unchanged QG object-balanced metric definitions.

Support H-SCD1 only if:

~~~text
REJECT object-balanced AUC lower 95% CI > 0.5
AND
ordinal object-balanced concordance lower 95% CI > 0.5
~~~

Bootstrap:

~~~text
2000 object-cluster resamples
seed 20260921
~~~

The ACCEPT metric is reported but is not part of the support rule because ACCEPT-side signal already existed in the parent family.

### Governance

~~~text
diagnostic only                     YES
candidate promotion                 FORBIDDEN
new score selection on current 120  FORBIDDEN
PO-DINO-MVC-v1                      REMAINS CLOSED
fresh identities for new candidate REQUIRED
holdout100                          SEALED
~~~

If H-SCD1 is supported, a spatially-aware production candidate may be designed prospectively but must be confirmed on fresh object identities.

If H-SCD1 is not supported, the spatial-correspondence rescue hypothesis is closed and no additional spatial penalties may be tuned on the current 120 labels.

### QA

A negative-control contract test uses the same token multiset with a non-geometric patch permutation.

Expected and verified:

~~~text
parent unordered cosine score    unchanged
spatial distortion               changes strongly
~~~

This demonstrates that the new diagnostic measures information actually discarded by the parent scalar.

GitHub Actions:

~~~text
commit                  ef90d79cbac75aec7c444a19f64609aa1fc0c2b9
Compile                 PASS
SCD contract tests      14/14 PASS
overall lightweight QA  PASS
~~~

Decision:

~~~text
R2.5-A-SCD    PREREGISTERED / READY FOR WORKSTATION
candidate     NONE NEW
holdout100    SEALED
NEXT          RUN LABEL-FREE SCD EXTRACTION → FROZEN H-SCD1 ADJUDICATION
~~~

---

## R2.5-A-SCD — FINAL DIAGNOSTIC RESULT — H-SCD1 NOT SUPPORTED

Date: 2026-09-19.

The workstation run completed the preregistered label-free spatial-correspondence extraction and the frozen diagnostic adjudicator.

Integrity:

~~~text
120 SCD case rows
120 unique review IDs
20 object identities
missing values = 0
parent cosine max_abs_diff = 0.0
consistency gate = PASS
labels during extraction = false
holdout accessed = false
~~~

Provenance:

~~~text
model                  facebook/dino-vitb16
revision               f010b0593df30cda23c40c5fb62811f21e53f5ec
weights SHA256         a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
config SHA256          b87c0270b97db085fd82cf114a761fd0f62ae7914fbd407c752a2260646b689c
frozen per-view SHA256 31a5d72c6cb3022cda279cff1491b9853725e910271703275758a3d9b4852fcf
device                 XPU
~~~

Canonical diagnostic metrics:

~~~text
ACCEPT OB-AUC
point 0.537561
CI95 [0.407576, 0.659545]

REJECT OB-AUC
point 0.503894
CI95 [0.406548, 0.598615]

ordinal concordance
point 0.512717
CI95 [0.420040, 0.599068]
~~~

Frozen H-SCD1 support rule required:

~~~text
REJECT lower 95% CI > 0.5
AND
ordinal lower 95% CI > 0.5
~~~

Observed:

~~~text
REJECT lower CI = 0.406548
ordinal lower CI = 0.420040
~~~

Therefore:

~~~text
H-SCD1 = NOT SUPPORTED
~~~

This is a scientific negative result, not an engineering failure.

The negative result is particularly informative because the SCD negative-control test had already shown that the new spatial diagnostic measures information mechanically distinct from the parent unordered cosine scalar: parent cosine is invariant to a permutation of already-encoded patch token order, while the spatial distortion changes.

Nevertheless, that newly measured spatial information does not establish reject/ordinal utility discrimination under the frozen object-balanced bootstrap rule.

### Family-level consequence

The immediate DINO patch-correspondence rescue chain is now closed:

~~~text
PO-DINO-MVC-v1 parent max scalar       FAIL_GROUP_DISCRIMINATION_GATE
R2.4-B-FMD robust summaries            H-FM1 SUPPORTED / H-FM2 NOT SUPPORTED
R2.5-A-SCD spatial coherence           H-SCD1 NOT SUPPORTED
~~~

Decision:

~~~text
DO NOT tune another aggregator
DO NOT add another spatial penalty
DO NOT combine cosine + SCD on current labels
DO NOT reopen PO-DINO-MVC-v1
DO NOT open holdout100
~~~

The next scientific action must move to a different representation family.

Before implementing a new candidate, perform a label-independent representation-family selection review based on:

~~~text
architectural fit to structural-quality target
production-observable inputs only
license suitability
inference feasibility on available hardware
reproducibility / pinned checkpoints
ability to separate geometric correspondence from semantic similarity
independence from current 120 labels
~~~

The current 120 labels must not be used to rank or select among the next representation families.

Exact artifacts are archived under:

~~~text
evidence/r2_5_a_scd/
  SCD_RESULT.json
  SCD_CASES.provenance.json
  SCD_CASES.csv
  ARTIFACT_HASHES.json
~~~

PO-DINO-MVC-v1 remains CLOSED.

holdout100 remains SEALED.

---

## R2.6 — Representation-Family Selection / XF0 — OPEN

Date: 2026-09-19.

Trigger:

~~~text
PO-DINO-MVC-v1          CLOSED / FAIL
R2.4-B-FMD H-FM1       SUPPORTED
R2.5-A-SCD H-SCD1      NOT SUPPORTED
~~~

Therefore no further DINO patch-score rescue is permitted on the current 120 labels.

A label-independent representation-family review was performed using:

~~~text
production-observable inputs
structural-correspondence architectural fit
license suitability
checkpoint reproducibility
commodity-hardware feasibility
implementation complexity
independence from current utility labels
~~~

The current 120 utility labels were not used to rank families.

Reviewed:

~~~text
XFeat            selected for label-free feasibility
LightGlue        deferred
Tiny RoMa/RoMa   deferred pending XFeat feasibility
MASt3R           not selected for production path
VGGT             deferred
~~~

XFeat selection is based on its dedicated local-feature representation, sparse/semi-dense matching support, CPU-oriented deployment design, and Apache-2.0 source path.

Pinned implementation:

~~~text
repository
verlab/accelerated_features

source commit
e92685f57f8318b18725c5c8c0bd28c7fe188d9a

official weight
weights/xfeat.pt

Git blob SHA1
9da942e9c7406b8add3746bf98d4b1840233cd92
~~~

### R2.6-XF0 protocol

XF0 is label-free feasibility only, not a production candidate.

Inputs:

~~~text
120 development-visible source images
26 frozen neutral renders per case
3120 source/render pairs
review labels = forbidden
GT metrics    = forbidden
holdout100    = sealed
~~~

Frozen XFeat extraction:

~~~text
top_k               1024
detection_threshold 0.05
mutual NN matching  no cosine cutoff
RGB preprocessing   256 × 256
~~~

Mechanical matchability:

~~~text
a case is mechanically matchable
iff at least one of 26 views has >=8 mutual correspondences
~~~

The count 8 is used only as the minimum correspondence count for the classical eight-point epipolar formulation, not as a reconstruction-quality threshold.

XF0 verdicts:

~~~text
FEASIBLE_FOR_CANDIDATE_DESIGN
REPRESENTATION_FEASIBILITY_FAILURE
~~~

No utility label is consulted.

### QA

Initial CI failed because the static test prohibited the substring review_label and therefore incorrectly rejected the allowed provenance field review_labels_accessed=false.

The test was corrected to forbid actual review-label column access / label attachment instead.

Final QA:

~~~text
commit                 50478a113b0c70cd7b70456ca18de01729830efd
Compile                PASS
XF0 contract tests     18/18 PASS
GitHub Actions         PASS
~~~

Decision:

~~~text
R2.6-XF0               PREREGISTERED / READY
new production candidate  NO
current utility labels    NOT USED
holdout100                SEALED
NEXT                      LABEL-FREE XFEAT FEASIBILITY RUN
~~~

---

## R2.6-XF0 — workstation attempt 1 — PRE-FEASIBILITY DEPENDENCY MISSING / NO XF0 VERDICT

Date: 2026-09-19.

The first XF0 workstation invocation terminated before representation extraction because the pinned XFeat repository directory was not present.

Observed:

~~~text
Required path not found:
D:\I2A\models\xfeat-e92685f
~~~

Classification:

~~~text
PRE_FEASIBILITY_DEPENDENCY_MISSING
NO XF0 VERDICT
~~~

Scientific boundary:

~~~text
XFeat source loaded             NO
XFeat weights loaded            NO
source/render extraction        NOT STARTED
pairs processed                 0 / 3120
review labels accessed          NO
GT mesh metrics accessed        NO
holdout100 accessed             NO
candidate promoted              NO
~~~

This is expected fail-closed behavior of the workstation wrapper.

No protocol, extraction setting, feasibility rule, or family selection decision is changed.

Required recovery:

~~~text
clone verlab/accelerated_features
checkout e92685f57f8318b18725c5c8c0bd28c7fe188d9a
verify weights/xfeat.pt Git blob SHA1
9da942e9c7406b8add3746bf98d4b1840233cd92
rerun the unchanged XF0 workstation command
~~~

Decision:

~~~text
R2.6-XF0        PREREGISTERED / NOT YET RUN
scientific verdict NONE
holdout100      SEALED
NEXT            INSTALL PINNED XFEAT DEPENDENCY → RERUN XF0
~~~


---

## 2026-09-20 — R2.6-XF0 complete / R2.7 direction

- R2.6-XF0: **FEASIBLE_FOR_CANDIDATE_DESIGN** — 120/120 cases mechanically matchable, 3120 pairs; no review labels, GT metrics, or holdout used; no candidate promoted.
- R2.7 principle: **specialist models, evidence composition, conditional compute, no monolithic-model dependency**.
- Sequence: **XFeat-alone candidate → DINO–XFeat complementarity matrix → explainable fusion/gating only if complementarity is supported**.
- Governance from this point: `lineage.md` is **append-only and concise**; record only what was done, the observed result, and the next decision. Historical results are never rewritten.

---

## 2026-09-20 — R2.7-A ready

- Frozen **PO-XFEAT-MVC-v1**; XFeat-only score = `max_26_views(coverage_sym × median_match_cosine)`.
- QA: compile PASS, contract 20/20 PASS, existing evaluator tests PASS; score contract unchanged after one static-test fix.
- DINO fusion not used; holdout100 SEALED.
- Next: workstation adjudication, then DINO–XFeat complementarity study.

---

## 2026-09-20 — R2.7-A PASS

- **PO-XFEAT-MVC-v1 = PASS_GROUP_DISCRIMINATION_GATE**; independent recompute matched exactly.
- Lower CI: ACCEPT 0.5273, REJECT 0.5049, ordinal 0.5079. Risk budget incomplete; no operating point; holdout100 SEALED.
- Next: preregister DINO–XFeat complementarity matrix; fusion remains forbidden.

---

## 2026-09-20 — R2.8-A open

- Preregistered **DINO–XFeat complementarity matrix** on frozen evidence; diagnostic only.
- Target support: lower 95% CI of oracle gain over better single model > 0; bootstrap 2000, seed 20260922.
- No weighted fusion, no candidate promotion, holdout100 SEALED.
- Next: GitHub-hosted diagnostic run.

---

## 2026-09-20 — R2.8-A attempt 1

- Pre-label build stopped: archived DINO per-view CSV was truncated; **NO DIAGNOSTIC VERDICT**.
- Restored full 3120-row workstation artifact; protocol/support rule unchanged.
- Next: rerun R2.8-A.

---

## 2026-09-20 — R2.8-A archive repair

- Found chunk-boundary newline loss in both 3120-row CSV snapshots; **NO DIAGNOSTIC VERDICT**.
- Restored both from original uploads; 3120 rows each; protocol unchanged.
- Next: rerun R2.8-A.

---

## 2026-09-20 — R2.8-A complete

- **MULTI_TARGET_COMPLEMENTARITY**: ACCEPT, REJECT, ordinal all supported; independent recompute matched.
- Oracle-gain lower CI: 0.1159 / 0.0990 / 0.1038. Spearman 0.271; best-view agreement 5%.
- Diagnostic only; no fusion candidate; holdout100 SEALED.
- Next: prospective explainable gating hypothesis / observability qualification.

---

## 2026-09-20 — R2.8-B open

- Frozen one label-free gate: choose specialist with larger standardized pair margin `|Δscore|/IQR`.
- Diagnostic only; bootstrap 2000 seed 20260923; no alternate gate search on current labels.
- No production/fusion candidate; holdout100 SEALED.
- Next: GitHub-hosted gating-observability run.

---

## 2026-09-20 — R2.8-B complete

- **MARGIN_GATE_NOT_QUALIFIED**; 0/3 targets had gated-gain lower CI > 0.
- ACCEPT point gain +0.0194 but CI crosses 0; REJECT/ordinal regressed. No gate shopping on current labels.
- PO-XFEAT-MVC-v1 remains standalone PASS; holdout100 SEALED.
- Next blocker: owner-approved/versioned product risk budget before fresh confirmation.

---

## 2026-09-20 — R2.9-A open

- Owner approved **PRODUCT-RISK-BUDGET-v1.0**: publish ≤5%, reject ≤10%, coverage ≥50%.
- Frozen **QG-TARGET-EVAL-v1.1**; fresh design = 20 identities × 10 views = 200, but cohort not yet authorized.
- Next: qualify one development OOF operating point; holdout100 SEALED.

---

## 2026-09-20 — R2.9-A FAIL

- **OPERATING_POINT_NOT_QUALIFIED** under PRODUCT-RISK-BUDGET-v1.0; discrimination still PASS.
- No selected operating point; fresh-200 blocked; no candidate/budget tuning allowed.
- holdout100 SEALED. Next: diagnostic-only operating-point failure decomposition.

---

## 2026-09-20 — R2.9-B open

- Preregistered diagnostic-only operating-point failure decomposition over all 7140 threshold pairs.
- No threshold selection, budget change, candidate tuning, or fresh confirmation.
- Next: classify blocker; holdout100 SEALED.

---

## 2026-09-20 — R2.9-B complete

- **PUBLISH_SIDE_STRUCTURAL_BLOCKER**: 0/7140 threshold pairs meet publish ≤5%; best publish error = 60%. Reject side can reach 0%.
- PO-XFEAT-MVC-v1 closes for product-risk qualification; fresh confirmation forbidden; current 120 labels exhausted for gate search.
- holdout100 SEALED. Next: prospective new specialist-composition candidate on independent data.

---

## 2026-09-20 — R2.10-A open

- Frozen prospective **PO-DINO-XFEAT-CONJ-v1**: label-free ECDF normalization, joint score = `min(DINO_rank, XFeat_rank)`; no weights.
- Current 120 labels forbidden for this candidate. Frozen 10 fresh-development identities; source views not yet frozen.
- Next: QA + staged500 source-provenance audit; no fresh generation; holdout100 SEALED.

---

## 2026-09-20 — R2.10-A QA PASS

- Compile PASS; contract 10/10 PASS; label-free ECDF reference frozen/archived.
- Fresh generation/review still forbidden; source-view contract unresolved.
- Next: workstation staged500 provenance audit; holdout100 SEALED.

---

## 2026-09-20 — R2.10-A provenance audit

- Inventory PASS: 500 PNG = 25 objects × 20 views `v00..v19`; no labels/holdout/generation.
- Source-view mapping still unresolved; manifest + download provenance identified on workstation.
- Next: R2.10-B reconstruct exact `vNN → raw source/frame`; fresh generation remains forbidden.

---

## 2026-09-20 — R2.10-B QA PASS

- R2.10-B compile PASS, contract 12/12 PASS after two test-only path assertion fixes; protocol unchanged.
- Ready for workstation provenance reconstruction; fresh generation/review still forbidden; holdout100 SEALED.

---

## 2026-09-20 — R2.10-B runtime fix

- Workstation attempt stopped before evidence: missing `Path.GetRelativePath`; **NO VERDICT**.
- Replaced with PowerShell-5.1-compatible URI relative-path helper; QA 15/15 PASS; protocol unchanged.
- Next: rerun R2.10-B; fresh generation still forbidden.

---

## 2026-09-20 — R2.10-B complete

- **SOURCE_VIEW_CONTRACT_RECONSTRUCTED**: 500/500 staged cases/SHAs reconcile; `v00..v19` = 5 cameras × angles 0/90/180/267; explicit `025_mug` N-vs-NP prefix exception.
- Found 5 R2.10-A identities had historical pilot exposure; allocation **invalidated before use**. Fresh cases/labels generated = 0.
- Next: R2.10-C clean reallocation + frozen 10-view rule; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C open

- Frozen clean identities: `022,028,030,031,032,033,038,040,042,043`; historical pilot/dev/holdout identities excluded.
- Frozen views: `v00,v02,v04,v06,v08,v10,v12,v14,v16,v18` = NP1..NP5 × 0°/180°; planned 100 cases.
- Preflight only; no staging/reconstruction/labels. Next: raw RGB/PBM existence + SHA audit; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C QA PASS

- Compile PASS; contract 18/18 PASS. Clean 10-identity / 10-view freeze unchanged.
- Ready for workstation raw-source preflight only; no staging/reconstruction/labels yet.
- Next: verify/hash 100 RGB + 100 PBM exact paths; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C preflight FAIL

- **SOURCE_COHORT_PREFLIGHT_FAIL / NO CANDIDATE VERDICT**: 200/200 required raw paths missing; generation/substitution/labels = 0.
- Frozen 10-view rule unchanged; do not swap identities ad hoc.
- Next: R2.10-C1 eligible raw availability audit; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C1 open

- Frozen eligible universe = 23 singleton YCB identities; frozen 10-view rule unchanged.
- Availability rule: exact 10 RGB + 10 PBM; if ≥10 available choose first 10 canonical IDs, else require data acquisition.
- Audit only: no download/generation/reallocation/labels. holdout100 SEALED.

---

## 2026-09-20 — R2.10-C1 QA PASS

- Compile PASS; contract 13/13 PASS. Eligible universe/view rule/selection rule unchanged.
- Ready for workstation availability audit only; no download/generation/reallocation/labels.
- Next: count fully-available identities; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C1 complete

- **AVAILABILITY_INSUFFICIENT_DATA_ACQUISITION_REQUIRED**: 0/23 eligible identities fully available; local eligible RGB/PBM count = 0.
- No download/generation/substitution/reallocation/labels. Availability cannot bias selection.
- Next: R2.10-C2 probe Berkeley `berkeley_rgbd` archive URLs/sizes for frozen first-10 targets; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C2 QA PASS

- Compile PASS; contract 12/12 PASS. Frozen targets/source family unchanged.
- Ready for remote URL/size probe only; no archive download/extraction/labels.
- Next: verify 10/10 Berkeley RGB-D archives + compressed sizes; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C2 FAIL / C2.1 repair

- C2: **REMOTE_ACQUISITION_PREFLIGHT_FAIL** — 9/10 reachable; only `028_skillet_lid` 404; no archive downloaded.
- Official YCB source marks 028 RGBD = N/A. Frozen repair: source eligibility requires official RGBD; replace 028 with next canonical eligible `044_flat_screwdriver`.
- View/candidate rules unchanged. Next: GitHub-hosted repaired 10/10 remote probe; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C2.1 runner failure

- Two GitHub attempts failed before runner allocation: `runner_id=0`, no steps/logs; **INFRASTRUCTURE_FAILURE / NO C2.1 VERDICT**.
- Repaired targets/source rule unchanged; no archive download occurred.
- Next: run exact repaired 10-URL probe on workstation; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C2.1 PASS / C3 open

- **REPAIRED_REMOTE_PREFLIGHT_PASS**: 10/10 archives reachable; 6,460,481,421 compressed bytes total; no download/extraction/labels. Wrapper rc=2 was obsolete-verdict implementation bug only.
- R2.10-C3 frozen: sequential one-archive acquisition, exact C2.1 byte-size check, archive/extracted SHA256, extract only 100 RGB + 100 PBM frozen members, delete archives.
- Next: C3 QA then selective acquisition; no RGBA/reconstruction/scoring; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C3 QA runner failure

- GitHub C3 QA failed before runner allocation: no steps executed; **INFRASTRUCTURE_FAILURE / NO QA VERDICT**.
- C3 contract/acquisition code unchanged. Added mandatory workstation compile + 11/11 contract-test wrapper.
- Next: local C3 QA; only PASS authorizes selective download; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C3 PASS / C4-A open

- C3 local QA 11/11 PASS; **SELECTIVE_ACQUISITION_PASS**: 10/10 objects, 100 RGB + 100 PBM, zero temporary archives; no RGBA/reconstruction/scoring/labels.
- C4-A frozen: derive historical RGBA pixel rule from 500 staged cases; require 500/500 pixel-exact parity under one global policy.
- Next: workstation C4-A qualification; fresh RGBA remains forbidden; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C4-A PASS / C4-B open

- C4-A: **RGBA_MATERIALIZER_QUALIFIED** — 500/500 historical cases; global policy `preserve_source_rgb`; all SHA/alpha/RGB/fraction/full-RGBA mismatch counts = 0.
- C4-B frozen: verify C3 source hashes, materialize exactly 100 frozen RGBA PNGs; no substitution/post-view filtering/reconstruction/scoring/labels.
- Next: workstation C4-B; only PASS opens reconstruction execution freeze; holdout100 SEALED.

---

## 2026-09-20 — R2.10-C4-B QA runner failure

- GitHub C4-B QA failed before any step: **INFRASTRUCTURE_FAILURE / NO QA VERDICT**.
- Frozen C4-B contract/code unchanged; workstation runner performs mandatory compile + contract tests before materialization.
- Next: local C4-B run; holdout100 SEALED.


---

## 2026-09-20 — R2.10-C4-B workstation result / manifest audit pending

- Workstation result reports **FRESH_RGBA_MATERIALIZATION_PASS**: 100 cases / 100 PNGs; source-hash mismatches = 0; degenerate masks = 0; reopen mismatch pixels = 0; no reconstruction/scoring/labels/GT/holdout access.
- Result SHA-256 = `179b262f3c5abe43a307ed5524d1dc8b3798197fd42719bfc3fa2b5b72e6d0fc`; reported fresh manifest SHA-256 = `706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`.
- Independent manifest-content audit is still pending; C4-B is not formal-closed and reconstruction remains forbidden. Next: audit exact fresh manifest; holdout100 SEALED.


---

## 2026-09-20 — R2.10-C4-B formal close / R2.10-D open

- Independent manifest audit PASS: workstation manifest SHA-256 = `706f2a2e...551d7`; exact 10 repaired identities × 10 frozen views = 100 unique cases; materializer/integrity/governance contract intact.
- 200/200 C4-B RGB/PBM source hashes reconcile with C3; canonical digest on both sides = `5199d908b4f786503d8e4b1d0780487b427420e8702cb2b341ac208f39c0b239`. **R2.10-C4-B = FORMAL CLOSED PASS**.
- R2.10-D opened as execution-freeze only. Git lacks the historical R1/R2 reconstruction source snapshot by design, so exact TripoSR/checkpoint/backend provenance must be recovered from workstation artifacts before any fresh reconstruction. holdout100 SEALED.


---

## 2026-09-20 — R2.10-D0 provenance inventory frozen

- D0 zero-reconstruction collector + local contract tests + PowerShell wrapper frozen; input manifest SHA must equal 706f2a2e...551d7 before inventory.
- Collector only inventories/hashes historical source/config/checkpoint/archive provenance in bounded workstation roots; it does not extract archives, load/run TripoSR, read labels/GT/holdout, or authorize reconstruction.
- Next: workstation D0 inventory → independent adjudication exact-reuse vs incomplete vs changed-pipeline; holdout100 SEALED.


---

## 2026-09-20 — R2.10-D0 adjudication / D0.1 open

- D0 inventory completed at SHA-256 `5dd00bde...b5ff`; fresh manifest integrity PASS and zero-reconstruction governance intact.
- Historical pipeline identity recovered: TripoSR commit `4feebafc...793de`, checkpoint expected SHA `429e2c6b...970ee`, XPU, mc=256, chunk=4096, foreground_ratio=0.85; worker SHA `6f2f6bda...44810` is unchanged across R2.0.0→R2.0.4.
- D0 model-root coverage was incomplete: it scanned `D:\I2A\models`, while historical R1/R2 reused `D:\I2A\r1\models`; therefore actual TripoSR checkpoint bytes were not fingerprinted. Verdict = **HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE (repairable)**, not a reconstruction failure.
- D0.1 exact historical pipeline fingerprint opened; reconstruction remains forbidden and holdout100 SEALED.


---

## 2026-09-20 — R2.10-D0.1 BOM false-positive correction

- Workstation D0.1 initially returned `HISTORICAL_PIPELINE_CHANGED_REQUIRES_QUALIFICATION`, report SHA-256 `bbf88404...5b36e`.
- Independent inspection found exactly one non-PASS check: `runtime_commit_marker`. The stored text was `U+FEFF + 4feebafc0d09fb7006deec09d25a978b03e793de`; after BOM normalization it equals the frozen historical commit exactly.
- Runtime probe PASS: Python 3.12.10, Torch 2.13.0+xpu, one Intel Arc 140V XPU. All other D0.1 checks were PASS.
- Therefore the prior CHANGED verdict is invalidated as a verifier parsing false positive, not pipeline drift. Verifier now strips only leading UTF-8 BOM before comparing the marker; regression test added.
- Reconstruction remains forbidden until a clean canonical D0.1 rerun produces `HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE`. Holdout100 remains SEALED.


---

## 2026-09-20 — R2.10-D0.1 formal close / D1 freeze

- Canonical D0.1 rerun PASS: `HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE`; report SHA-256 `8ca5d0cb9762faccd341d8a1ce3c3f6a8e598b64ec794351d1f047ac0a468fcf`.
- Runtime identity PASS: Python 3.12.10, Torch 2.13.0+xpu, Intel Arc 140V XPU; no model load/reconstruction/scoring/labels/GT/holdout access.
- D0.1 FORMAL CLOSED. R2.10-D1 freeze binds exact 100 case IDs + PNG hashes, fresh manifest `706f2a2e...551d7`, historical R2.0.4 worker/adapter hashes, TripoSR commit `4feebafc...793de`, checkpoint `429e2c6b...970ee`, XPU, mc=256, chunk=4096, foreground ratio=0.85 and 1200 s/case.
- D1 preflight is zero-reconstruction and requires independent review after PASS. `reconstruction_authorized=false`; holdout100 SEALED.


---

## 2026-09-20 — R2.10-D1 preflight PASS / reconstruction authorized

- Workstation D1 zero-reconstruction preflight PASS; report SHA-256 `be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e`; frozen contract SHA-256 `256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d`; free disk 57,278,906,368 bytes.
- Runtime identity PASS: Python 3.12.10, Torch 2.13.0+xpu, Intel Arc 140V 16GB; no model load/reconstruction/Blender/scoring/labels/GT/holdout during preflight.
- Independent review PASS. Immutable preflighted D1 contract is not modified; separate authorization artifact binds exact contract SHA + preflight SHA + 100-case scope.
- Reconstruction is now authorized **only** for exact historical TripoSR execution over frozen fresh100, sequential concurrency=1, fail-fast, resumable, no automatic retry. Blender/DINO/XFeat/labels/GT/thresholds remain forbidden; holdout100 SEALED.


---

## 2026-09-20 — R2.10-D1 first runtime failure / F1 forensics

- Authorized D1 execution contract tests PASS 17/17. Cases `022_windex_bottle__v00/v02/v04/v06` completed successfully with frozen artifact hashes; case `022_windex_bottle__v08` failed on attempt 1 inside TripoSR subprocess with rc `3221227274 = 0xC000070A`.
- Aggregate report is PARTIAL / `D1_RECONSTRUCTION_STOPPED_ON_FIRST_FAILURE`; SHA-256 `54a65c66db5fd9720d8ac20b6946e44838c3537ce430850fed7a54bd7dd97a6b`. Contract/preflight/authorization identities remained intact; no Blender/scoring/labels/GT/holdout access.
- Historical R2 calibration had the same `0xC000070A` process/runtime signature and later replay4 produced 4/4 replay GLBs. This supports a transient-runtime hypothesis but does not adjudicate the present case.
- D1 execution authorization is suspended. Retry is forbidden until zero-reconstruction D1-F1 forensics captures failed logs/request/inventory, preceding-success comparison, post-failure XPU probe and bounded Windows events, followed by independent adjudication.


---

## 2026-09-20 — R2.10-D1-F1 canonical report incomplete / read-only inspection

- D1-F1 collector contract tests PASS 13/13 and executed zero-reconstruction.
- Collector returned `D1_F1_FORENSICS_INCOMPLETE`; canonical report SHA-256 `38b1600bca022d427f5eb3e9ccba06dc09a83bc908c98c746fab887fbce2a7df`; ZIP SHA-256 `7d538ff3afc1ab9b99e5513bd3e4fbaea226bbcf1ca0cb03896c627be53deccb`.
- Post-failure XPU probe remained available. Retry stays forbidden.
- Do not rerun collector yet because runtime/disk/event snapshots would create a different forensic artifact. Added read-only report inspector to identify the exact non-PASS gate while preserving the canonical report bytes.


---

## 2026-09-20 — R2.10-D1-F1 adjudication / one replay

- Read-only inspection proved the F1 `INCOMPLETE` verdict was a collector schema false-negative: `failed_D1_CASE` used duplicate `status` keys, so check-level PASS was overwritten by case-level FAILED. Collector fixed; canonical report `38b160...a7df` preserved rather than regenerated.
- Failure localization: exact frozen input/contract/preflight/model request; prepared input exists; no result.json; empty stdout; stderr stops at TripoSR model initialization; Windows Application Error records python.exe/ntdll.dll exception `0xC000070A`; post-failure Torch 2.13.0+xpu / Arc 140V probe PASS.
- Independent classification: `PROCESS_RUNTIME_CRASH_BEFORE_INFERENCE / TRANSIENT-HYPOTHESIS`. This does not prove Intel driver root cause and does not establish transience until replay.
- Exactly one discriminating replay is authorized for `022_windex_bottle__v08`, attempt 2, exact frozen pipeline, separate output root, no automatic retry and no other case. Full D1 resume remains suspended; Blender/scoring/labels/GT/threshold/holdout remain forbidden.


---

## 2026-09-20 — R2.10-D1-F1 replay PASS / resume95

- Single replay `022_windex_bottle__v08` attempt 2 SUCCESS under exact frozen identity; report SHA-256 `fe2a56a3c387432f156fd5192576dbde0e664f3137c6f875830e7388953ce07d`; raw GLB SHA-256 `7358fd634a1840145fb2e3bbeac7bd2fe039b07840576530b294b0fcfb919e87`.
- Pre-replay/runtime worker identity matched Python 3.12.10, Torch 2.13.0+xpu, Arc 140V, TripoSR commit `4feebafc...793de`, mc=256, chunk=4096. No downstream/holdout access.
- F1 adjudication advanced to `REPLAY_RESOLVED_TRANSIENT_RUNTIME_EVENT`; bounded to this event, not a population XPU reliability estimate or driver-root-cause claim.
- One-replay authorization consumed and disabled. New resume95 authorization permits only the 95 never-executed cases. Original four successes + replay success are immutable and cannot execute again. Any newly failed resume case stops the run and cannot be retried under the same authorization.


---

## 2026-09-20 — R2.10-D1 reconstruction 100/100 / independent audit required

- D1 resume95 aggregate reports `COMPLETE` / `D1_RECONSTRUCTION_COMPLETE_100_OF_100`: 100 expected, 100 success, 0 failed; composition 4 original + 1 replay-resolved + 95 resumed. Aggregate SHA-256 `613e24f284fa24a2a327674bfdb005088c5849f6d33d98fe297ee74867b31178`.
- Local aggregate inspection found 100 unique case IDs and 100 recorded artifact SHA-256 values. The aggregate run itself completed in ~5 s because the 95 resume artifacts were already represented by valid existing resume evidence; therefore aggregate completion alone is not used to formal-close D1.
- Resume95 authorization is consumed and disabled. No further reconstruction is authorized.
- Independent zero-inference audit is now required to re-hash 100 inputs, 100 GLBs and per-case evidence; validate GLB structure/runtime provenance; and emit a canonical ordered `artifact_set_sha256`. Downstream scoring/labels/GT/threshold/holdout remain forbidden.


---

## 2026-09-20 — R2.10-D1 formal close / D2 preflight opened

- Independent D1 evidence audit PASS: report SHA-256 `a1b987027ee7a0911d95237a1afff36834bee242c5ccdf3ca4dc4c3aadd6ff8b`; 209/209 checks PASS; 100/100 GLBs verified; 100 unique artifact hashes; 59,567,720 bytes total.
- Canonical reconstruction corpus locked as `artifact_set_sha256=3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0`. D1 is formally closed; all reconstruction authorizations remain consumed.
- Opened R2.10-D2 only as `PREFLIGHT_REQUIRED`. D2 exact-reuses the historical neutral renderer, pinned DINO ViT-B/16 and pinned XFeat implementation. No Blender render or specialist scoring is yet authorized.
- D2 scope is raw label-free specialist score generation only. ECDF application, conjunctive joint score, labels, GT utility, threshold selection and holdout100 remain forbidden/SEALED.


---

## 2026-09-21 — R2.10-D2 preflight wrapper path-resolution repair

- First D2 workstation invocation stopped before Python preflight because the wrapper could not resolve the local XFeat checkout; no D2 preflight report, render, model load, scoring, labels, GT or holdout access occurred.
- Repository lineage already records the historical pinned XFeat dependency path `D:\\I2A\\models\\xfeat-e92685f`; the D2 wrapper candidate list had omitted that canonical path.
- Repaired wrapper discovery only by adding the historical path first. Scientific contract, XFeat commit `e92685f57f8318b18725c5c8c0bd28c7fe188d9a`, weight blob `9da942e9c7406b8add3746bf98d4b1840233cd92`, DINO/renderer identities and all downstream gates are unchanged.


---

## 2026-09-21 — R2.10-D2 preflight PASS / D2-A authorized

- Workstation D2 zero-execution preflight PASS: report SHA-256 `ff8609c04d3775d4b1f6f42f8625cf064e6fd528dd653e48b7e75e9aa805e0f4`; 8/8 checks PASS; exact D1 corpus, D2 contract, source blobs, Blender 5.2.1, DINO snapshot, XFeat commit/weights and Python/Torch/XPU runtime identities all verified.
- Independent adjudication PASS. Preflight performed no model load/render/scoring/labels/GT/threshold/ECDF/joint-score/holdout access.
- Authorized exactly one D2-A materialization attempt: 100 verified GLBs × 26 frozen neutral views = 2,600 PNGs, using the exact historical renderer. Fresh `case_id` is used only as the renderer's technical `review_id` directory key.
- D2-A is one-shot and writes a run-start marker before Blender; failure cannot be rerun under the same authorization. DINO/XFeat scoring, ECDF/joint score, labels, GT, thresholds and holdout100 remain locked.


---

## 2026-09-21 — R2.10-D2-A pre-execution test-fixture repair

- First D2-A workstation invocation stopped in the contract-test phase before the D2-A runner was invoked. Therefore no D2-A run-start marker, Blender render, model load, scoring, labels, GT, threshold, ECDF/joint score or holdout access occurred; the one-shot scientific authorization was not consumed.
- Root cause was a test-only digest fixture: expected bytes encoded literal `\\x00` / `\\n` text while production `artifact_set_digest()` correctly uses a NUL separator and real newline, matching the canonical D1 artifact-set definition.
- Repaired only `test_d2_a_neutral_render.py` to construct the expected digest from explicit bytes. D2-A runner, authorization, D2 frozen contract, preflight evidence, renderer identity and scientific scope are unchanged.


---

## 2026-09-21 — R2.10-D2-A materialization PASS / integrity audit required

- D2-A result artifact reports `COMPLETE / D2_A_NEUTRAL_RENDER_MATERIALIZATION_PASS`: 100 cases × 26 views = 2,600 RGBA PNGs, total 48,600,390 bytes. Result report SHA-256 `02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62`; reported render-set SHA-256 `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`.
- PowerShell subsequently observed a non-zero native exit code even though the frozen Python PASS branch returns 0. Root cause is unresolved and recorded only as `POST_RESULT_RETURN_CODE_ANOMALY`; D2-A is not rerun to resolve harness behavior.
- Formal materialization adjudication: `D2_A_NEUTRAL_RENDER_MATERIALIZATION_PASS_PENDING_INDEPENDENT_INTEGRITY_AUDIT`. One-shot authorization consumed; further rendering disabled.
- Opened zero-render integrity audit bound to the exact report/render-set hashes. DINO/XFeat, ECDF/joint score, labels, GT, thresholds and holdout remain locked.


---

## 2026-09-21 — R2.10-D2-A formal close / D2-B raw DINO authorized

- Independent D2-A integrity audit PASS: report SHA-256 `60bb4ce6694ec8ac82eff03c62f404ca11a53ee1131df18d836411e4483c907d`; 2,604/2,604 checks PASS; 100 directories; 26 views/case; 2,600 RGBA 224×224 PNGs; 48,600,390 bytes; exact render-set SHA-256 `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`.
- D2-A formally closed. Rendering authorization remains consumed; no more D2-A rendering is permitted.
- Opened one-shot D2-B raw DINO scoring only. Exact historical DINO scorer/model/preprocessing are reused. A byte-identical compatibility staging adapter maps fresh100 sources to the scorer's historical path/schema without changing pixels or score semantics.
- D2-B may emit only 100 raw DINO case scores + provenance/hashes. XFeat, ECDF/rank, joint score, labels, GT, thresholds and holdout100 remain locked.


---

## 2026-09-21 — R2.10-D2-B raw DINO PASS / score-plane audit required

- D2-B raw DINO result PASS: report SHA-256 `a21540780faf898862cfb41d6cdc41b09baf14beb8bd722833b2ee52a4920cd3`; 100 cases × 26 views; raw CSV SHA-256 `9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93`; provenance SHA-256 `04c17e39579f3bff12dd295b4cce4ddaabfe1a682af1ba374cb216418745f8e9`; raw score-set SHA-256 `e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88`.
- Observed raw-score range `[0.3259230852127075, 0.5631062388420105]`; runtime Python 3.12.10 / Torch 2.13.0+xpu / Intel Arc 140V 16GB.
- One-shot D2-B authorization consumed and DINO rerun disabled. No XFeat, ECDF/rank, joint score, labels, GT, threshold or holdout access occurred.
- Opened zero-model independent score-plane audit. D2-C remains unauthorized until D2-B is formally closed after audit PASS.


---

## 2026-09-21 — R2.10-D2-B formal close / D2-C0 compatibility qualification

- Independent D2-B score-plane audit PASS: report SHA-256 `491e893e9d9ec4e07d4d15e1cc38b7976c30c2b53b46bde281db28c524285660`; 100/100 cases; 7/7 checks PASS; raw-DINO score-set SHA-256 `e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88`. D2-B formally closed; DINO rerun remains disabled.
- Direct execution of historical XFeat scripts is not scientifically valid for fresh100 because those scripts hard-code historical 120/3,120 cardinality and an >=8-match feasibility adjudication. Using that adjudication on fresh candidate data could censor low-structural-signal cases.
- Opened D2-C0 zero-fresh/zero-model compatibility qualification. Adapter reuses historical XFeat primitives and frozen score functions, parameterizes cardinality only, and treats the historical >=8 rule as diagnostic rather than a fresh-case exclusion/failure gate.
- C0 must reproduce archived historical 3,120 pair-derived coverage/view scores and all 120 case scores/best views before fresh XFeat can be authorized. XFeat fresh execution, ECDF/rank, joint score, labels, GT, thresholds and holdout100 remain locked.


---

## 2026-09-21 — R2.10-D2-C0 PASS / D2-C fresh XFeat authorized

- D2-C0 zero-fresh/zero-model compatibility qualification PASS: report SHA-256 `8ef6dbbc70aa5ffaff322bf2e2d795407cbc39536cd621af5930361cc571f8e1`; archived 3,120 pair rows / 120 cases / 26 views; coverage parity 0.0; view-score parity 0.0; case-score, best-view and metadata mismatches all 0.
- Qualified adapter frozen at Git blob `7b7468f2ca03aa1cd333907d73887c76533cfc5e`. C0 accessed no fresh100 data and loaded no model.
- Independent adjudication authorizes exactly one D2-C fresh100 XFeat extraction/scoring attempt: exact 100 source cases × exact audited 26 renders = 2,600 pair rows. Low/zero-match cases remain in cohort; historical >=8 feasibility rule is diagnostic only and cannot censor/fail a case.
- D2-C re-hashes fresh source bytes and the audited 2,600-render corpus before model load, then writes one raw XFeat score per case plus pair/provenance evidence. DINO rerun, ECDF/rank, joint score, labels, GT, thresholds and holdout100 remain locked.


---

## 2026-09-21 — R2.10-D2-C raw XFeat PASS / independent pair-score audit required

- D2-C fresh100 raw XFeat result PASS: report SHA-256 `9334aedf51548c979c8f79240723af8a45aac0cc88978478ca8b78d77235c7be`; 100 cases × 26 views = 2,600 pair rows; 12 low-match cases retained; raw pair-set SHA-256 `29027c8699a757b5f396a60413d143f62b5a63bdbe82cd76cbb322a6f4e80dbe`; raw XFeat score-set SHA-256 `6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82`.
- One-shot D2-C authorization consumed and fresh XFeat rerun disabled. Result governance records no censoring/selective retry and no ECDF/rank/joint score/labels/GT/threshold/holdout access.
- Opened zero-model independent pair/score-plane audit. It must recompute coverage, view score, case max/tie-break, low-match count and both canonical set digests directly from raw pair evidence without importing the qualified adapter or XFeat/Torch.
- ECDF/rank transform, conjunctive composition and evaluation remain unauthorized until D2-C is formally closed after independent audit PASS.


---

## 2026-09-21 — R2.10-D2-C formal close / D2-D frozen ECDF authorized

- Independent D2-C pair/score audit PASS: report SHA-256 `d97a7c93cf60b6b3f9c2ace9b6f1785bcfbc24efa5a4718f7742033094d3da6d`; 100/100 cases; 2,600/2,600 pair rows; 12 low-match cases retained; formula/case-score diffs 0.0; best-view and metadata mismatches 0; 8/8 checks PASS.
- D2-C formally closed. Fresh XFeat rerun remains disabled. Canonical raw-XFeat score-set SHA-256 remains `6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82`.
- Opened one-shot D2-D frozen ECDF normalization only. ECDF reference is exact Git blob `3459bf51b8c0656e831902909ea5e7d86f9647e2`; formula remains `(count(ref < s)+0.5*count(ref == s))/120` with no refit/interpolation/smoothing.
- D2-D writes DINO and XFeat rank planes as separate artifacts. It is forbidden to materialize a combined rank table or `min(dino_rank,xfeat_rank)`. Labels, GT, thresholds and holdout100 remain locked.


---

## 2026-09-21 — R2.10-D2-D ECDF PASS / independent normalization audit required

- D2-D frozen ECDF normalization PASS: result SHA-256 `3a014da7344231a01959df4fbd4cf7bc579f3c969ef8bb545b7bd80d08fab9f5`; DINO rank-set SHA-256 `2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212`; XFeat rank-set SHA-256 `a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3`.
- D2-D result used exact ECDF reference Git blob `3459bf51b8c0656e831902909ea5e7d86f9647e2`, wrote two separate 100-row rank planes, and recorded no refit/joint/combined-rank-table/labels/GT/threshold/holdout access.
- One-shot D2-D authorization consumed; normalization rerun disabled. Opened independent zero-model audit to recompute all 200 ranks directly from the two closed raw planes and frozen reference, without importing the D2-D runner.
- Joint score remains unauthorized until D2-D formal-close after independent audit PASS.


---

## 2026-09-21 — R2.10-D2-D formal close / D2-E conjunctive composition authorized

- Independent D2-D normalization audit PASS: report SHA-256 `5b3068b6cab1c8c870ea02d63a6b3ba4877496019daa2bc9881a4657e96bfbed`; 100 DINO + 100 XFeat ranks independently recomputed; max rank abs diff 0.0 for both; 8/8 checks PASS.
- D2-D formally closed. Canonical rank-set SHA-256 values remain DINO `2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212` and XFeat `a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3`.
- Opened one-shot D2-E deterministic composition only under preregistered candidate `PO-DINO-XFEAT-CONJ-v1`: `joint_score=min(dino_rank,xfeat_rank)`. Exact frozen rank strings are preserved; bottleneck specialist is recorded only as provenance/diagnostic metadata.
- D2-E remains label-free. Model/scoring, ECDF refit, alternate fusion, threshold selection, publish/reject decision, product-risk evaluation, GT and holdout100 remain forbidden. Joint plane requires independent audit before any evaluation gate can open.


---

## 2026-09-21 — R2.10-D2-E composition PASS / independent joint-plane audit required

- D2-E deterministic conjunctive composition PASS: report SHA-256 `781f64cd8e98f5e0de2eec64adab42b62dce9414d3b07730d6fa8ddd1cab9cde`; 100 cases; joint score-set SHA-256 `1eecdb59755745cda65bc015028367828b03a97538e769c4dcb67b0c2cef3831`; full joint-plane SHA-256 `cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520`.
- Bottleneck counts: DINO=92, XFeat=7, BOTH=1. Joint score range `[0.0, 0.9333333333333333]`. Result governance records no model/scoring, ECDF recomputation, alternate fusion, labels, GT, threshold, risk-budget or holdout access.
- One-shot D2-E authorization consumed; further joint composition disabled. Opened zero-model independent joint-plane audit to recompute exact min rule, frozen rank strings, bottleneck attribution and both canonical joint digests from the two closed rank planes.
- Label evaluation, threshold selection, product-risk adjudication and holdout100 remain unauthorized until D2-E formal-close after audit PASS.


---

## 2026-09-21 — R2.10-D2-E formal close / D3-A label protocol recovery gate

- Independent D2-E joint-plane audit PASS: report SHA-256 `4394b18671356d2c4b77b48a777ade0d563d11dfffd350c2588edbe24c5db396`; 100/100 cases; max joint-score abs diff 0.0; bottleneck counts DINO=92 / XFeat=7 / BOTH=1; 7/7 checks PASS.
- D2-E formally closed. Canonical joint score-set SHA-256 remains `1eecdb59755745cda65bc015028367828b03a97538e769c4dcb67b0c2cef3831`; full joint-plane SHA-256 remains `cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520`.
- Repository/history review recovered the historical three-label schema `accept / borderline / reject` and evaluator semantics, but no operational review rubric explaining how a reviewer assigns those classes. The original label-freeze commit `f747041856141ab476cedb214dc8fd33e4bf8a33` added the 120-row table only.
- Opened R2.10-D3-A as specification-only `D3_A_LABEL_PROTOCOL_RECOVERY_REQUIRED`. Fresh100 human review, label materialization/attachment, discrimination evaluation, threshold search, risk-budget evaluation and holdout access all remain unauthorized.
- Next valid path is either recover a rubric demonstrably predating R2.10 candidate evaluation or freeze a new prospective rubric before inspecting any fresh100 case or candidate score. Historical 120 label values remain spent and forbidden for this candidate.


---

## 2026-09-21 — Git-history objective / convergence audit

- Audited the complete GitHub history scope: 439 commits from root `d2f7f8b5716c83fc64053e4634571af9205f175c` through pre-audit head `0775af38d4a75b5413130c3763bafb7ef14f62d9`, with semantic diff review of objective/target/risk/architecture/candidate pivots.
- Corrected a prior interpretation: Git commit history starts at R2.1-B, but the first lineage commit `0db83ce4433495296e9ccb1560a96393c542b90b` already imported the North Star plus R1, R2 and R2.1-A chronology. Therefore Git bootstrap boundary != research-history boundary.
- The first lineage already states the North Star: 2D image → verifiable/reproducible 3D asset toward production on commodity hardware. Commit `41bf684d2173b5bc71b0926e8610734d03f9a0c2` later expands this into stable generation + publish/reject/retry decision; audit classifies this as clarification, not replacement.
- R2.2 target contract commit `e481f678d2304a3be75ef7f7d472893e62a74b8f` already freezes utility semantics: `accept` = safe auto-publish preview/generative asset without major geometry repair; `borderline` = abstain/manual review/retry/fallback; `reject` = must not auto-publish. Current D3 gap is therefore an **operational reviewer-rubric specification gap**, not absence of a utility target.
- R2.3 risk-budget, R2.6/R2.7 specialist architecture, R2.8 complementarity, R2.9 publish-side blocker and R2.10 conjunctive fresh-development program are recorded as measurement/architecture/candidate refinements under the same product objective; no stage/status/holdout authorization changed by this audit.
- Full audit: `docs/IMAGE2ASSET_GIT_HISTORY_OBJECTIVE_AUDIT_2026_09_21.md`.


---

## 2026-09-21 — North-Star return plan / master checklist established

- Added `docs/IMAGE2ASSET_NORTH_STAR_RETURN_PLAN.md` as the active control document from D3 onward. It binds the project back to the original North Star: 2D image → reproducible/usable 3D asset → trustworthy publish/abstain/reject decision on commodity hardware.
- The checklist records D3-A1 rubric lock, blinded fresh100 labels, discrimination-only evaluation, product-risk qualification, one-shot holdout and return to the full end-to-end system. Every completed step must update this checklist and append `lineage.md` before the next gate opens.
- D3-A1 is explicitly limited to operationalizing the already-frozen R2.2 utility target. Fresh100 review/labels, thresholds, risk evaluation and holdout remain unauthorized.
- Governance note: aggregate D2-E outputs are already known to orchestration, so D3-A1 must derive review rules only from R2.2/historical product semantics and pass independent zero-fresh anti-drift QA.


---

## 2026-09-21 — D3-A1.1 exact R2.2 semantic binding PASS

- Bound D3-A1 to exact frozen `QG-TARGET-EVAL-v1.0` Git blob `effe59ec3caba763b826503d70b4a38d20607ccd`.
- Utility semantics remain unchanged: `accept` = safe auto-publish preview/generative 3D without major geometry repair; `borderline` = abstain/manual review/retry/fallback; `reject` = must not auto-publish.
- D3-A1 is allowed only to operationalize reviewer evidence/decision procedure under the existing production-observable boundary; semantic redefinition is forbidden.
- Fresh100 review/labels and holdout remain unauthorized/sealed. Master checklist A1.1 marked complete.


---

## 2026-09-21 — D3-A1.2 bounded historical rubric recovery complete

- Bounded current-tree + Git-history recovery closed as `RECOVERY_PARTIAL_SCHEMA_ONLY`.
- Recovered and bound: R2.2 target blob `effe59ec3caba763b826503d70b4a38d20607ccd`, historical 120-label table blob `d3d8ef96fdf1e71b954f241062f17d4c436c582e`, label-attachment blob `70ad67f41e603dc71285dd7c91e63c840d778eb2`, evaluator blob `9226dc3f6a5291a02f262d6e87bc77147c662831`, and original label-freeze commit `f747041856141ab476cedb214dc8fd33e4bf8a33`.
- No pre-R2.10 artifact was found that specifies reviewer evidence, “major geometry repair”, defect taxonomy, hidden-surface/appearance handling, uncertainty or disagreement procedure.
- Consequence: preserve R2.2 semantics and prospectively fill only the missing operational definitions; fresh100 review/labels remain forbidden. Master checklist A1.2 marked complete.


---

## 2026-09-21 — D3-A1.3 operational definitions frozen

- Frozen missing operational vocabulary under the unchanged R2.2 target: major geometry repair, minor local cleanup, major semantic component, global form, local geometry collapse, structural unusability, source ambiguity, hidden-surface uncertainty, appearance/material difference, clean-segmentation conditioning and repair burden.
- Definitions contain no DINO/XFeat/joint-score, threshold, risk-budget, GT-metric or fresh100 case-specific criteria.
- Hidden-surface uncertainty alone is not a reject condition; appearance-only differences are not sufficient for reject under the reconstruction-quality target; segmentation errors remain outside the conditioned scope.
- Fresh100 review/labels remain unauthorized. Master checklist A1.3 marked complete.


---

## 2026-09-21 — D3-A1.4 reviewer evidence bundle frozen

- Frozen reviewer evidence to exact source RGBA plus the canonical neutral 26-view render family generated by renderer blob `0fb056cd1982769720e7a8f085e19f424858d2f5` (Blender 5.2 Eevee, orthographic, 224×224, neutral material, fixed 26 directions/order).
- Primary review is standardized and non-interactive: source reference + deterministic 26-view presentation, opaque review ID only. Object/case identity, scores/ranks, bottleneck, thresholds, risk results, historical labels and GT/oracle evidence are forbidden.
- Appearance/material fidelity is not the primary target; review is anchored to geometry repair burden under the R2.2 reconstruction-quality scope.
- Bundle materialization and fresh100 inspection remain unauthorized. Master checklist A1.4 marked complete.


---

## 2026-09-21 — D3-A1.5 three-state reviewer decision rules frozen

- Frozen reviewer precedence under unchanged R2.2 semantics: affirmative major geometry-repair evidence → `reject`; otherwise, all publish-safe requirements affirmatively satisfied → `accept`; all unresolved intermediate/uncertain cases → `borderline` abstention.
- Major-repair triggers cover global-form failure, missing/grossly malformed major components, material local collapse/disconnection and internally incoherent geometry requiring substantial mesh rebuilding.
- Source ambiguity or hidden-surface uncertainty alone cannot cause reject; appearance/material mismatch alone cannot cause reject. Accept is affirmative rather than the default absence of reject.
- Candidate scores/ranks, bottleneck, thresholds/risk, GT metrics, historical-label analogy and object-specific exceptions are forbidden. Fresh100 remains unopened. Master checklist A1.5 marked complete.


---

## 2026-09-21 — D3-A1.6 blindness / uncertainty rules frozen

- Frozen one blinded primary human review pass. Reviewer sees only opaque review ID, exact source RGBA and canonical neutral 26-view evidence; case/object/dataset identity, all specialist/joint scores, bottleneck, thresholds/risk, historical labels and GT/oracle evidence are hidden.
- Presentation order is score-independent: ascending SHA-256 of fixed salt `R2.10-D3-A2-BLIND-ORDER-v1` + NUL + case_id, then reviewer-facing IDs H001..H100.
- Uncertainty policy: incomplete evidence is not labelable; unresolved source/hidden-surface/moderate repair uncertainty maps to `borderline`; numeric reviewer confidence is forbidden. No post-result relabeling.
- Any pre-label score/GT/historical-label exposure contaminates that case; exact100 label PASS then cannot be silently repaired by substitution. Fresh100 remains unopened. Master checklist A1.6 marked complete.


---

## 2026-09-21 — D3-A1.7 immutable operational reviewer rubric assembled

- Assembled reviewer-facing rubric `docs/R2_10_D3_A1_OPERATIONAL_REVIEWER_RUBRIC.md` at Git blob `7fcf162f106542777aeb7b6f89411223c26e1f13` and bound all A1.1–A1.6 component blobs in `contracts/r2_10_d3_a1_operational_reviewer_rubric_lock.json`.
- Lock explicitly preserves R2.2 utility semantics and records the orchestration-layer aggregate D2-E exposure limitation; mitigation is structural: no rubric decision/presentation rule may depend on candidate scores, distribution, bottleneck counts, thresholds or fresh labels.
- All downstream authorizations remain false. D3-A1 is not closed until independent zero-fresh QA passes. Master checklist A1.7 marked complete.


---

## 2026-09-21 — D3-A1 operational reviewer rubric lock PASS / formal close

- Independent zero-fresh connector audit PASS: `D3_A1_OPERATIONAL_REVIEWER_RUBRIC_LOCK_PASS`, 10/10 checks, evidence Git blob `b5f511bd5e8cfceeecdbd2ae3b291a0eddcd979f`. Exact reviewer rubric remains blob `7fcf162f106542777aeb7b6f89411223c26e1f13`; R2.2 governing target remains blob `effe59ec3caba763b826503d70b4a38d20607ccd`.
- QA verified exact component blobs, unchanged R2.2 semantics, bounded recovery boundary, anti-drift operational definitions, fixed 26-view evidence, conservative three-state precedence, blindness/uncertainty/contamination rules, no known D2-E aggregate-value leakage, and all downstream authorizations false.
- Dedicated GitHub Actions run `35584405923` had two infrastructure-only attempts with `runner_id=0` and `steps=[]`; classification `INFRASTRUCTURE_FAILURE_NO_QA_VERDICT`, no rubric/scientific contract change.
- D3-A1 formally closed. Master checklist A1.8 and NS-0.3 marked complete. D3-A2 is specification-eligible only; fresh100 reviewer materialization/review, labels, evaluation, thresholds/risk and holdout remain unauthorized.


---

## 2026-09-21 — D3-A2.1 exact audited-input binding PASS

- Bound D3-A2 prospectively to D3-A1 reviewer rubric blob `7fcf162f106542777aeb7b6f89411223c26e1f13` and zero-fresh QA blob `b5f511bd5e8cfceeecdbd2ae3b291a0eddcd979f`.
- Bound reviewer source evidence to formal-closed fresh RGBA manifest SHA-256 `706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7` and neutral render set SHA-256 `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e` (100 cases × 26 views = 2,600 PNGs).
- Scores/ranks/bottleneck/threshold/risk/historical labels/GT/holdout remain forbidden inputs. No source case opened and no reviewer bundle materialized. Master checklist A2.1 marked complete.


---

## 2026-09-21 — D3-A2.2 blinded reviewer-bundle materialization spec frozen

- Frozen copy-only reviewer bundle spec and fail-closed implementation: exact fresh manifest SHA, exact D2-A result SHA, exact 100 cases, exact 26 frozen render views and canonical render-set digest must verify before output.
- Reviewer root contains only opaque Hxxx directories, source.png, view_01..view_26 and static local HTML; private case mapping/provenance is written to a separate disjoint root and must not be exposed to the reviewer.
- No rerendering, scoring, ECDF/joint access, labels, GT, thresholds/risk or holdout are permitted. Implementation requires a future separate D3-A2 authorization token and is not executable under current governance. Master checklist A2.2 marked complete.


---

## 2026-09-21 — D3-A2.3 opaque label-collection protocol frozen

- Frozen primary review artifact to exactly 100 rows `H001..H100` with only `review_id,review_label`; valid labels are exactly `accept / borderline / reject`. Numeric confidence and case/object/score fields are forbidden.
- Canonical label-set identity is SHA-256 over ordered `review_id + NUL + review_label + LF`; optional free-text notes, if used, must be separate and are excluded from the primary digest and downstream tuning.
- Primary labels remain opaque after collection: no private mapping join, score attachment, discrimination, threshold or risk evaluation is permitted until independent label-integrity audit. Master checklist A2.3 marked complete.


---

## 2026-09-21 — D3-A2.2 pre-lock blindness amendment

- During A2.4 design, static review found that the draft reviewer-side manifest exposed canonical source/render SHA hashes. Although not labels or scores, a reviewer with repository access could cross-reference those hashes back to case identity.
- Because D3-A2 execution had not started and the specification was not yet immutable-locked, A2.2 was repaired prospectively: reviewer manifest now contains only opaque Hxxx IDs and opaque filenames/order; all source/render hashes remain private-only outside reviewer root.
- No fresh case was opened, no reviewer bundle was materialized, and no label was created. Scientific target/rubric unchanged; checklist records the pre-lock amendment.


---

## 2026-09-21 — D3-A2.4 integrity / contamination gates frozen

- Frozen an independent pre-review bundle audit that rebinds private mapping to the exact fresh manifest SHA, exact D2-A result SHA, canonical render-set digest, deterministic blind order and exact reviewer filesystem contents before any human review can open.
- Frozen post-review opaque-label integrity audit: exact100 H001..H100 labels, canonical CSV SHA + label-set digest, unchanged private mapping/bundle audit identity and reviewer attestation are required before any Hxxx→case_id mapping or candidate-score attachment.
- Case-specific score/rank/mapping/GT/historical-label exposure before primary label is disqualifying; no silent substitution/relabeling. Previously known aggregate D2-E outputs are documented background exposure only and are not case-specific evidence.
- No fresh reviewer execution has occurred. Master checklist A2.4 marked complete.


---

## 2026-09-21 — D3-A2.5 immutable specification lock frozen

- Frozen `docs/R2_10_D3_A2_BLINDED_REVIEW_PROTOCOL.md` at Git blob `9d4dbe57973cb1e3761b3c1f70c677024173d312` and bound exact blobs for A2 input binding, materializer, label template/validator, integrity auditors, attestation and contract tests in `contracts/r2_10_d3_a2_spec_lock.json`.
- Lock preserves exact100/exact26, copy-only bundle construction, opaque reviewer filesystem, three-state labels, no numeric confidence, fatal case-specific contamination, no silent substitution and no mapping/evaluation before post-review integrity PASS.
- All bundle/review/label/mapping/evaluation authorization fields remain false. Master checklist A2.5 marked complete; independent zero-review QA is next.


---

## 2026-09-21 — D3-A2 specification formal-close / zero-review QA PASS

- Independent zero-review QA PASS: `D3_A2_SPEC_ZERO_REVIEW_QA_PASS`, 15/15 checks, QA evidence Git blob `51bb46dd15a42029134ba2f7b6557497479a0e31`. Exact protocol blob `9d4dbe57973cb1e3761b3c1f70c677024173d312`; spec-lock blob `a4fab259fd9a0a626ed8e66f5a2760994dbdc928`; 13/13 component blobs exact.
- QA confirms exact audited source/render identities, copy-only bundle materialization, opaque reviewer filesystem, canonical exact100 label schema, independent pre/post review integrity gates, fatal case-specific contamination rule, no mapping/evaluation before label-integrity PASS, and all execution authorization fields false.
- GitHub Actions run `35587642383` had no runner (`runner_id=0`, `steps=[]`) and is recorded as `INFRASTRUCTURE_FAILURE_NO_QA_VERDICT`; scientific spec unchanged.
- Created separate phased authorization gate `contracts/r2_10_d3_a2_review_authorization.json` at blob `df2d5d7964002d4dd00600bf5a872178d7341ca3`, status `READY_NOT_AUTHORIZED`. Materialization, human review and label validation are all false.
- D3-A2 specification formally closed. Master checklist A2.6/A2.7 marked complete. Only explicit Phase-M authorization may come next; fresh100 remains unseen by reviewer and holdout remains sealed.


---

## 2026-09-21 — D3-A2 Phase M one-shot authorization opened

- Opened only Phase M bundle materialization with token `R2.10-D3-A2-M-51bb46dd`; authorization gate blob `60133d71f97d187b6e2cd07ffad298073102a56a`.
- Bound launcher blob `104115764de9dcb538d5a5f67499df9de365fa1b` and frozen materializer blob `9095e9fe36afb4816832854e2a4c9c0e3a5f5d7e`.
- One-shot attempt marker is written before materializer fresh-data access; authorization is consumed by attempt, automatic retry false. If execution stops after marker, do not rerun before adjudication.
- Static authorization QA PASS 13/13; evidence blob `238c1d5b005e31dd4bf1793b15e37664e51eca92`.
- Human review=false, label validation=false, mapping/score/evaluation/threshold/risk false, holdout SEALED. Successful materialization still requires independent blinded-bundle integrity audit before any reviewer access.


---

## 2026-09-21 — D3-A2 Phase M pre-attempt Windows PowerShell compatibility repair

- First Phase-M invocation stopped at PowerShell parameter binding: `Set-Content -Encoding utf8NoBOM` is unsupported by Windows PowerShell 5.1. The launcher did not reach the post-marker message or materializer invocation; classification `PRE_ATTEMPT_WINDOWS_POWERSHELL_5_1_COMPATIBILITY_REPAIR`.
- Repaired only marker serialization using `.NET System.IO.File.WriteAllText(..., UTF8Encoding(false))`; scientific spec, materializer blob `9095e9fe36afb4816832854e2a4c9c0e3a5f5d7e`, token and Phase-M semantics unchanged.
- Repaired launcher blob `0257ef76e2a6fa0b298fcfc2c098611033d73130`; authorization gate rebound to it. Existing-marker check remains fail-closed and marker write remains before materializer fresh-data access.
- Compatibility-repair QA PASS 14/14; evidence blob `4bfa436fa12522d56d23afdfba270b6e9792b7ef`. Phase M remains authorized one-shot; human review=false, labels=false, downstream locked, holdout SEALED.


---

## R2.10-D3-A2 — Phase M completion, Phase B audit PASS, Phase R authorization

Date: 2026-09-21.

The repaired Phase-M one-shot launcher executed at repo HEAD:

```text
42f1b62ad1175c535648bce86df002ce8434a7d0
```

The attempt marker was written before fresh-data access, consuming the one-shot Phase-M authorization. Materialization completed:

```text
D3_A2_BLINDED_BUNDLE_MATERIALIZATION_PASS
100 cases × 26 neutral views
human_review_authorized = false
label_validation_authorized = false
```

Frozen Phase-M output hashes:

```text
marker SHA-256                 2ff3b3905e653b65bb39838197916bde5c5ef2b12d1d2b1e0f15db7c78d87134
private mapping SHA-256        ea85b0c00fc5741bb4d964d48e8f747c9100b5df65141dc214386d65ac49a320
materialization result SHA-256 cf8505f34209f2bd9ffbedd24da00527d5d76ed72cae563bd86b2d147475cbe0
reviewer manifest SHA-256      bf2c1f33bb91e1df97953ceb4eba16739966fda50864d8cab74187014e0b39e0
```

The frozen independent auditor blob `38f1d469acbdc9654c1ba1dbdbc865c1763ebd4a` then completed with:

```text
D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS
```

Authoritative workstation audit report SHA-256:

```text
f73838e2989db0e0484b9b397e621ee1e832b534194451c50e403903b43f6ce8
```

Reviewer bundle-set SHA-256:

```text
068aebadd2e9a52445e6ff5cf11fdf395ff4438192eaf6d568d6270d9574dee0
```

Audit findings:

- case-specific identifier leak: false;
- canonical-hash leak: false;
- network/script content: false.

Phase B is formally closed PASS. The authorization gate was transitioned to Phase R with token `R2.10-D3-A2-R-f73838e2`.

Authorized now: exactly one blinded human pass over H001..H100 using only the frozen reviewer bundle and D3-A1 rubric.

Still forbidden: private mapping lookup, candidate-score attachment, label validation before review completion, discrimination, threshold selection, product-risk evaluation, and holdout access.

`holdout100` remains **SEALED**.

---

## R2.10-D3-A2 — primary-review contamination formal stop / D3-A3 opened specification-only

Date: 2026-09-21.

The D3-A2 bundle itself remained integrity-clean, but the primary-review stream became case-specifically contaminated before canonical labels were frozen.

Observed sequence:

```text
project owner reviewed H001..H020
        ↓
owner disclosed all 20 as reject
        ↓
assistant reviewed overlapping H001..H020 and then H001..H100
        ↓
assistant judgments were disclosed back to owner
```

The frozen contamination contract classifies a historical review label linked to a review case before primary-label freeze as fatal case-specific exposure. It also requires exact100: any contaminated case prevents label-integrity PASS.

Formal adjudication:

```text
D3_A2_EXACT100_PRIMARY_REVIEW_INVALIDATED_BY_CASE_SPECIFIC_CROSS_REVIEW_EXPOSURE
```

This is a review-integrity failure, not a reconstruction-quality verdict.

The assistant's 100-case review is preserved only as diagnostic evidence:

```text
accept       7
borderline  17
reject      76
total      100

raw CSV SHA-256:
27d8f7146d8b99548c786b4cc8b62d01e453d6bfbc6b8f7c54f2ad09dab20e38

label-set SHA-256:
6f1faed4f9381b05b6a320d5b07622f5e779f8d70c4fbfdf9572e806aafdf72d
```

No private mapping, candidate score, GT metric, threshold result or holdout data was used for that diagnostic review.

D3-A2 Phase L is not eligible; D3-B remains closed.

A new D3-A3 reviewer-modality reset program is opened **specification-only**. It must freeze a single reviewer modality and bind a genuinely fresh non-holdout cohort before any new case exposure. The contaminated D3-A2 exact100 may not be reused for confirmatory rescue.

`holdout100` remains **SEALED**.

---

## R2.10-D3-A3 — reviewer modality/presentation frozen; fresh-cohort availability audit authorized

Date: 2026-09-21.

Following the D3-A2 review-integrity formal stop, D3-A3 remains a clean **new-cohort** program.

A3.1 froze the project-owner-selected primary reviewer modality before any D3-A3 fresh-case exposure:

```text
primary reviewer = ChatGPT assistant visual reviewer
model identity   = GPT-5.6 Sol
passes           = 1
reviewer replace = forbidden after outcomes
label class      = assistant-rubric utility labels
human-utility claim = NOT AUTHORIZED
```

The governing D3-A1 rubric remains unchanged.

A3.3 froze a presentation-only repair for the usability defect observed in D3-A2. It keeps the original frame visible and permits deterministic magnification of already-existing pixels on a neutral display background. It does not authorize rerendering, new cameras, GLB rotation, lighting/material changes or case-specific enhancement.

Fresh-cohort availability is derived from the original R2.10-C1 eligible singleton universe. The 10 identities used by D3-A2 are spent. Thirteen eligible non-holdout identities remain:

```text
028_skillet_lid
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
071_nine_hole_peg_test
077_rubiks_cube
```

A3.2 is authorized as **network probe only**. PASS requires at least 10 canonical Berkeley RGB-D archives reachable with positive size; deterministic allocation is the first 10 reachable identities in canonical numeric order.

No image download/inspection, reconstruction, scoring, label access, private mapping or holdout access is authorized by A3.2.

A3.4 contamination rules are frozen, but exact cohort hashes remain pending A3.2 PASS.

`holdout100` remains **SEALED**.

---

## R2.10-D3-A3.2 — pre-probe Windows PowerShell 5.1 launcher compatibility repair

Date: 2026-09-21.

The first workstation invocation of `RUN_R2_10_D3_A3_AVAILABILITY_AUDIT_WINDOWS.ps1` failed at PowerShell parse time:

```text
The string is missing the terminator: ".
```

Root cause: the UTF-8 em dash in a `Write-Host` string was not safe under the workstation's Windows PowerShell 5.1 decoding path.

Because parsing failed before script execution, no pytest command, Python audit process, HTTP request, archive download, image access, reconstruction, scoring, label access, private mapping access or holdout access began.

This is classified as a **pre-probe compatibility repair**, not a scientific retry.

Repair:

- replaced non-ASCII punctuation with ASCII;
- normalized launcher paths;
- removed the multiline Python invocation;
- added a regression test requiring every launcher byte to be ASCII;
- retained exactly the same 13 identities, deterministic selection rule, HTTP probe semantics and authorization scope.

Frozen repaired launcher blob:

```text
2783b2e202e62b73121ffd00e292ab48afec7b9e
```

Compatibility QA verdict:

```text
D3_A3_AVAILABILITY_LAUNCHER_COMPATIBILITY_REPAIR_PASS
```

A3.2 network-probe-only authorization remains valid and is rebound to the repaired launcher. `holdout100` remains **SEALED**.

---

## R2.10-D3-A3.2/A3.4 — fresh availability PASS and exact case-set lock

Date: 2026-09-21.

The repaired A3.2 network-probe-only launcher executed at repo HEAD:

```text
6accc03d503bd1222f4d6aa44f5a70b3db7380ea
```

Contract tests: `4 passed`.

Availability result:

```text
D3_A3_FRESH_COHORT_AVAILABILITY_PASS
reachable_with_positive_size = 12 / 13
```

`028_skillet_lid` was not reachable in that invocation. The preregistered deterministic first-10 rule selected:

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

No archive body download, extraction, image inspection, reconstruction, scoring, review-label access, private mapping or holdout access occurred.

A3.4 then froze the exact 10-identity × 10-view = 100-case order. Ordered case-ID SHA-256:

```text
03cb37fd9319aa68a7406a6ce592d164d5d79d6c3b932481fe8b04eee991f5ac
```

Raw RGB/PBM byte hashes remain pending by design because source acquisition has not yet been authorized. They are mandatory before any primary review.

A source-only selective-acquisition specification and implementation were frozen. They permit exact-archive download and extraction of only the 100 RGB + 100 PBM frozen members; they explicitly forbid RGBA generation, reconstruction, rendering, scoring, review and holdout access.

---

## R2.10-D3-A3.5 — zero-review QA CI infrastructure failure, no scientific verdict

The D3-A3 spec lock was frozen pending independent zero-review QA.

GitHub Actions run:

```text
35617119456
```

Attempt 1:

```text
job_id = 106390556089
runner_id = 0
steps = []
conclusion = failure
```

Attempt 2:

```text
job_id = 106390774575
runner_id = 0
steps = []
conclusion = failure
```

Both attempts are classified:

```text
INFRASTRUCTURE_FAILURE_NO_QA_VERDICT
```

No QA test or QA script started, and no scientific/data access occurred. The spec was not changed to chase a PASS.

Next valid action is the same frozen static QA on the workstation using `RUN_R2_10_D3_A3_ZERO_REVIEW_QA_WINDOWS.ps1`. A3.6 remains closed until `D3_A3_ZERO_REVIEW_QA_PASS`.

`holdout100` remains **SEALED**.
