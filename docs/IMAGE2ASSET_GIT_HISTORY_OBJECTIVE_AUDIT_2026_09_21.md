# Image2Asset — Git-History Objective / Convergence Audit

Date: 2026-09-21

Status: **HISTORICAL AUDIT / NO SCIENTIFIC GATE CHANGE**

## Purpose

Reconstruct the evolution of Image2Asset's project objective and research scope from GitHub history before drawing conclusions about convergence or goal drift.

This audit was opened because the statement "the repository does not contain the day-one idea" was too strong. The repository commit history begins at an R2.1-B bootstrap, but the bootstrap itself imported a pre-existing research chronology into `lineage.md`.

## Method

1. Enumerate the complete GitHub commit history from the first repository commit to current `main`.
2. Inspect the bootstrap boundary and the first `lineage.md` creation diff.
3. Inspect semantic diffs that changed or clarified:
   - project objective;
   - quality target;
   - product-risk policy;
   - representation architecture;
   - candidate-composition strategy;
   - fresh-development / confirmation governance.
4. Compare those diffs against current `lineage.md`.
5. Append missing historical interpretation without rewriting old entries.

## Commit census

GitHub REST history enumeration returned:

- page 1: 100 commits
- page 2: 100 commits
- page 3: 100 commits
- page 4: 100 commits
- page 5: 39 commits
- page 6+: 0 commits

Total reviewed history scope: **439 commits**.

Current history root:

`d2f7f8b5716c83fc64053e4634571af9205f175c — chore: initialize Image2Asset at R2.1-B baseline`

Current audit baseline head before this audit:

`0775af38d4a75b5413130c3763bafb7ef14f62d9`

## Finding 1 — Git history boundary is not the same as research-history boundary

The first repository commit is indeed an R2.1-B bootstrap. Its README already refers to:

- the closed R2.1-A result;
- the same 120 reviewed cases;
- the same four global 3D metrics;
- existing `final.glb` artifacts;
- frozen R2.1-A.d best-view directions;
- a sealed `holdout100`.

Therefore R2.1-B was not the first research idea; it was the first synchronized Git baseline.

Commit:

`d2f7f8b5716c83fc64053e4634571af9205f175c`

## Finding 2 — The first lineage commit explicitly imported earlier chronology

The first `lineage.md` commit:

`0db83ce4433495296e9ccb1560a96393c542b90b — docs: establish append-only research lineage at R2.1-B bootstrap`

already contains:

- the North Star;
- R1 real-model integration;
- R1 CPU smoke;
- R1 controlled24;
- preprocessing A/B;
- Intel Arc XPU evidence;
- R2 real staging;
- calibration400;
- replay4;
- 120 reviewed utility labels;
- R2.1-A.c;
- R2.1-A.d;
- R2.1-B.

It also explicitly states that earlier complete source snapshots were not reconstructed as historical Git commits, while historical run artifacts remained on the workstation.

Therefore:

> Git commit history starts at R2.1-B, but the canonical lineage intentionally preserves a research chronology that predates Git bootstrap.

The previous stronger statement that Git "does not contain the day-one idea" is not supported by the available evidence and should not be used as a premise.

## Finding 3 — The general product North Star was already present at lineage bootstrap

The first lineage diff freezes this North Star:

> Biến một ảnh 2D thành tài sản 3D có thể kiểm chứng, tái lập và hướng tới triển khai production trên phần cứng phổ thông — không đánh đổi độ tin cậy lấy một demo “trông có vẻ chạy”.

The later README rewrite at:

`41bf684d2173b5bc71b0926e8610734d03f9a0c2 — docs: rewrite README as factual project overview`

does not introduce a conflicting goal. It expands the same objective into two product questions:

1. can the system stably generate a 3D asset on commodity hardware?
2. which generated results are good enough to deliver, versus reject/retry?

It also makes the pipeline explicit:

`2D image → reconstruction → Blender/post-processing → structural validation → quality evaluation → publish/reject/retry`.

Interpretation: this is documentation generalization/clarification of the existing North Star, not evidence of a goal replacement.

## Finding 4 — Quality gating is an original project subproblem, not a late drift

The first R2.1-B plan already states:

> Image2Asset needs a production quality gate that rejects 3D assets which are structurally unusable even when global surface metrics look acceptable.

Thus the quality-gate research chain is not a late-added unrelated objective. It is a product requirement embedded in the early canonical research state.

## Finding 5 — R2.1 strategy review changed the measurement strategy, not the product goal

The R2.1 quality-gate strategy review established that GT-mesh metrics can be useful offline but are not deployable because a production user provides an image, not a GT mesh.

Key decision:

- keep GT-mesh metrics as offline oracle/diagnostic;
- require production candidates to use inference-time observable signals;
- make object-group generalization first-class;
- preserve abstain/borderline;
- keep holdout sealed.

This is a correction of measurement validity, not a change of North Star.

## Finding 6 — R2.2 already froze the product-utility target semantics

Commit:

`e481f678d2304a3be75ef7f7d472893e62a74b8f — research: freeze quality-gate target evaluation contract v1`

defines a three-state selective utility target:

- `accept`: safe for automatic publish as preview/generative 3D without major geometry repair;
- `borderline`: abstain; manual review, retry, or fallback required;
- `reject`: must not publish automatically.

It also defines:

- higher candidate score = more publishable;
- publish / abstain / reject threshold structure;
- inference-time observable signal governance;
- fresh blind three-state human review;
- no use of GT mesh, human label, object identity, or holdout as candidate inputs.

This means the current D3-A gap must be described precisely:

> The project does **not** lack a utility target definition. It lacks a sufficiently explicit operational reviewer rubric describing what visible/functional evidence causes a reviewer to assign accept / borderline / reject consistently on fresh cases.

This distinction is important and should constrain future D3 design.

## Finding 7 — R2.3 risk-budget work operationalized product cost

Commit:

`c61307ef4baf9950b0af76caf1f0cd6330293a9a — research: qualify risk budget against confirmation sample size`

separates product-risk policy from empirical label fitting and derives the power implications of:

- max publish error = 5%;
- max reject error = 10%;
- min coverage = 50%.

This translates user/product cost into a measurable qualification contract. It does not replace the project goal.

## Finding 8 — R2.6/R2.7 is an architecture pivot under the same goal

R2.6 representation-family selection:

`0221d410e3981a4ddef9acf2853d6d27471ea17f`

selects XFeat for label-free structural-correspondence feasibility based on production observability, licensing, reproducibility, hardware feasibility and independence from the current labels.

R2.7 architecture documentation:

`023c46fc519df96b7cbca68f7412f2022d20073f`

adopts:

- specialist models;
- evidence composition;
- conditional compute;
- no monolithic-model dependency.

This is an implementation/architecture strategy pivot for the quality gate, not a new product objective.

## Finding 9 — R2.8/R2.9 narrowed the unresolved problem

R2.8-A:

`7bde98baedd8ce0ed1bd920164e1041a1f1299e1`

found multi-target DINO/XFeat complementarity but explicitly did not authorize a fusion candidate.

R2.9 operating-point / product-risk work then showed that XFeat-alone discrimination did not imply a safe production operating point; R2.9-B closed with a publish-side structural blocker.

This is convergence: it separates "can rank useful structure" from "safe to auto-publish".

## Finding 10 — R2.10 is a prospective candidate-validation program, not post-hoc rescue

R2.10-A:

`4f4113f7d0d2a46653ea8a6338ed6c0a3233df6b — research: preregister R2.10-A conjunctive specialist candidate`

freezes:

- DINO and XFeat as distinct specialist evidence;
- empirical midrank-CDF normalization;
- `joint_score = min(dino_rank, xfeat_rank)`;
- no learned weights;
- no current-label fitting;
- first labeled evidence must come from an independent fresh-development cohort.

The later D2 scoring contract:

`673d64310f1e63594e104decece5e5d92d840aea`

materializes only the frozen label-free specialist score planes before normalization/composition.

The subsequent D2-A → D2-E chain independently audited each evidence plane and composition step before labels.

Interpretation: this is a prospective validation chain aligned to R2.2/R2.3 governance.

## Historical-lineage coverage assessment

Current `lineage.md` already records the main empirical chronology from R1 through current R2.10 work.

The material gap found by this audit is not a missing experiment result. It is a missing **meta-level interpretation of objective continuity**:

- Git commit history starts at R2.1-B;
- research chronology in lineage predates that bootstrap;
- the product North Star was already present in the first lineage commit;
- R2.2 froze utility target semantics;
- later R2.x work changes measurement/architecture/candidate design under that target.

This audit therefore appends that interpretation rather than rewriting old history.

## Governance consequence

No scientific stage, candidate, score, threshold, label authorization or holdout status is changed by this audit.

Current D3-A remains specification-only.

However, future D3 work must preserve the distinction:

`utility target already frozen`

versus

`operational human-review rubric still insufficiently specified`.

Any future claim about goal drift should be grounded against the commit anchors in this audit rather than inferred from the current README alone.
