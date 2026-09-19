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

Features:

- hole-count delta;
- hole-area delta;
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
