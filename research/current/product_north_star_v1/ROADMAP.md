# Image2Asset Product North Star v1 — Product Roadmap

## Operating mode

**PRODUCT FIRST. RESEARCH ON DEMAND.**

The branch no longer treats T0→T5 as the default workflow for every change.

```text
REAL USER INPUT
      ↓
GENERATE 3D
      ↓
CAN WE OPEN / VIEW / EXPORT IT?
      ↓
IS IT VISIBLY USEFUL?
      ↓
WHAT IS THE BIGGEST DEFECT?
      ↓
FIX THAT DEFECT
      ↓
REPEAT
```

## P0 — Working end-to-end baseline

Goal: one command/API path that takes one image and returns one reviewable/exportable 3D asset.

Use reuse-first:

- reuse historical TripoSR outputs for incumbent comparison;
- integrate at least one modern **local-first** generator path before any paid cloud path;
- standardize output into the same product-facing asset format;
- expose full paths, timings and failures.

Preferred P0 order:

1. reuse historical TripoSR as incumbent;
2. run Stable Fast 3D locally on CPU as the first modern quality smoke;
3. if SF3D quality is materially better, optimize/port that path to Intel Arc XPU;
4. only then use paid cloud APIs as optional external references.

Cloud APIs must not block P0 when a local executable candidate exists.

Exit when a real user can run the flow end-to-end.

## P1 — Side-by-side product benchmark

Run the frozen exact20 only as a **product selection benchmark**, not as a publication-style confirmatory study.

Compare:

- output success;
- visual usefulness;
- major-form failures;
- latency;
- variable cost;
- export/load behavior.

Use simple descriptive counts/rates first. Do not invent statistical machinery unless the decision genuinely needs it.

Exit when the team can identify the practical best baseline(s) and the dominant product blocker.

## P2 — Build around the best baseline

If generator quality is the blocker:
- replace/augment the generator.

If quality gate is the blocker:
- integrate the cheapest useful gate or abstention rule.

If runtime/cost is the blocker:
- optimize/runtime-route only the generator that already meets the quality bar.

If mixed:
- choose the smallest integrated architecture that moves the user-visible result.

## P3 — Product hardening

- stable API;
- retries/timeouts;
- caching;
- output normalization;
- file/export validation;
- preview;
- observability;
- failure messages;
- local/cloud execution policy;
- cost guardrails.

## P4 — User UAT

Give the product to a user/operator.

Primary evidence:

- did it generate something usable?
- how often?
- how long?
- what failed?
- would the user keep/use/export it?

## P5 — Research escalation only where needed

Open a strict scientific sub-program only for unresolved blockers that cannot be settled by direct product tests.

Examples:

- learned quality gate;
- unseen-object generalization;
- calibration;
- causal mechanism;
- fresh confirmatory benchmark.

## Non-negotiable boundaries

- reuse existing verified artifacts;
- no same-plane rescue of closed D3-B2;
- no silent claim inflation;
- holdout100 remains SEALED until explicitly needed for a high-value final validation.

## Local-first generator policy

The name "Tripo" is overloaded and must not be conflated:

- **TripoSR**: open/local model already used by this repository;
- **Tripo H3.1 / Tripo API / Tripo Studio**: cloud product/service; not a locally downloadable replacement for TripoSR.

Product-NS-v1 therefore defaults to local execution.

Current local candidate priority:

1. **Stable Fast 3D (SF3D)** — first smoke target because it is architecturally close to TripoSR and supports CPU fallback. Initial goal is quality/functional validation, not performance.
2. **Intel Arc XPU adaptation of SF3D** — only if CPU smoke demonstrates enough product-value uplift.
3. **Hunyuan3D-2 / 2mini** — secondary candidate; local API exists but official path is CUDA-oriented.
4. **Paid Tripo API** — optional external quality reference, never a blocking dependency for P0.

No paid API top-up is required to continue P0 local product development.

## Product v0 baseline selection

**Decision:** historical local **TripoSR** is the Product v0 generator baseline.

Reason:

- it is the only generator in the inherited lineage already executed locally end-to-end on the target workstation;
- exact code/checkpoint/runtime identity is known and reproducible;
- 100/100 reconstruction execution and artifact integrity have already PASSed on D3-A3;
- historical output artifacts can be reused for regression/comparison;
- it has no cloud/API paywall dependency;
- choosing it unblocks product integration immediately.

This is a **product baseline decision**, not a claim that TripoSR is the best available generator.

### Important role separation

DINO, XFeat, M0/M1b/M2b and D3-B2 A/B/C are **quality/scoring mechanisms**, not 3D generators.

Their historical comparisons can guide future quality-gate selection, but they cannot replace the generator.

For Product v0:

```text
INPUT IMAGE
    ↓
TRIPOSR LOCAL GENERATOR
    ↓
GLB
    ↓
VALIDATE / PREVIEW / EXPORT
    ↓
OPTIONAL QUALITY CHECK
    ↓
USER UAT
```

Modern generator work is moved after the v0 path is operational:

```text
TripoSR v0 product works
        ↓
measure actual product defects
        ↓
only if generator quality is dominant blocker
        ↓
evaluate SF3D / Hunyuan / cloud alternatives
```

Do not block v0 delivery on SF3D, Hunyuan, Tripo API credits, or any new generator benchmark.
