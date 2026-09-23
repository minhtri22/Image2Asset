# Image2Asset Product North Star v1 — Charter

**Branch:** `research/product-north-star-v1`  
**Origin:** `209be9b9a0854424a0ca7786e651b180073d6d56`  
**Date:** 2026-09-23

## Mission

Build a practical Image2Asset product, not a sequence of isolated research gates.

North Star:

```text
2D image
   ↓
usable 3D asset
   ↓
trustworthy publish / abstain / reject
   ↓
commodity-hardware-capable product path
```

A quality gate is a subsystem. It is not the product.

## Governance

This branch adopts the user-supplied Research Governance Framework as the governing research method.

Core rules:

1. **Cheap first, expensive later.** Choose the next action by information-gain / cost.
2. **HARD CLOSE != STOP / DEPRIORITIZE.** HARD CLOSE needs scope-bound proof. A negative development gate is normally a resource-allocation STOP.
3. **Freeze before measurement.** T0/T1/T2 contracts exist before new benchmark outcomes are observed.
4. **Evidence freshness is claim-scoped.** Development-spent evidence may select architecture; it may not become T5 confirmation.
5. **Verdict != attribution.** A frozen gate result remains immutable even when its causal attribution is ambiguous.
6. **Governance gates are falsifiable.** False-stop / gate-calibration and evidence-pipeline failures are legitimate audit outcomes.
7. **No model both proposes and confirms its own claim without independent evidence.**
8. **Product carry-through is mandatory.** Component improvements count only if they move the end-to-end North Star.
9. **No branch for ordinary audit.** Read-only audit stays in lineage; a new branch is opened only for a genuinely new research/product program.
10. **Every major result answers two questions:** what was learned scientifically, and what product capability moved closer?

Framework source SHA-256:
`7728904007c519f92b2c6a9e9afdf93c5128901bc4449afb7b630d0729c878b5`.

## T0 → T5 program shape

```text
T0  Product outcome contract
      ↓
T1  Feasibility + prior art + bounds
      ↓
T2  Cheap representative calibration / model-adequacy probe
      ↓
     identify dominant product blocker
      ↓
T3  Bounded architecture spike on ONE chosen direction
      ↓
T4  Real implementation + end-to-end carry-through
      ↓
T5  Fresh confirmatory evidence
      ↓
Product integration / release decision
```

This is not a mandatory waterfall. A proven cheap bound may stop a direction before T2/T3.

## Inheritance rule

All closed PASS/FAIL findings from the parent program are inherited as immutable lineage facts within their original scope.

Inheritance does **not** mean:

- a development result becomes confirmatory;
- an old benchmark becomes representative of a new substrate;
- a failed mechanism proves an entire mechanism family impossible;
- a PASS engineering gate proves product utility.

Premise-different research is allowed, but must state the premise difference explicitly.

## Immediate program question

Before inventing another quality-score family:

> Is the dominant blocker of the current Image2Asset product the generator substrate, quality-gate reliability, runtime/cost, or their interaction?

The first empirical program therefore benchmarks the existing historical TripoSR product substrate against contemporary image-to-3D baselines on the same small, spent, representative calibration set.

`holdout100 = SEALED`.

## Reuse-first / no-redundant-compute rule

A completed artifact from an inherited program MUST be reused when the new task can prove scientific identity.

Scientific identity requires all fields relevant to the claim to match:

1. exact input identity / bytes or an explicitly frozen equivalence relation;
2. exact model/checkpoint/training artifact identity where applicable;
3. exact code/algorithm/configuration/seed semantics where applicable;
4. exact preprocessing/postprocessing semantics;
5. exact output role and interpretation;
6. provenance strong enough to verify the artifact has not drifted.

If those conditions hold: existing verified artifact -> bind/rehash/reuse -> NO regeneration, NO retraining, NO rescoring, NO rerendering.

A rerun is allowed only when at least one scientifically relevant premise changes or the existing artifact cannot be verified. Performance-only implementation changes do not by themselves justify recomputing a scientifically identical artifact.

For stochastic generators, a previous output is reusable only if it is already the frozen canonical output for that exact scientific attempt. A new provider/model/version is a new scientific condition and must generate its own output.

Review labels are reusable only when the evidence bundle, reviewer contract, blindness state, and target question are the same. Existing D3-A2/D3-A3 labels therefore are not silently promoted into the new cross-generator product benchmark.

The purpose is both efficiency and scientific stability: recomputing identical work can waste time and can introduce accidental environment drift.

## Product-delivery mode (supersedes research-heavy default)

This branch is now operated as a **product branch with lightweight evidence discipline**, not as a research program that requires a full scientific gate for every step.

Default loop:

```text
pick the highest-impact product gap
        ↓
reuse what already exists
        ↓
build the smallest real implementation
        ↓
run it on representative inputs
        ↓
inspect real 3D output / UAT
        ↓
fix concrete defects
        ↓
regression check
        ↓
ship the next usable slice
```

### What does NOT require a full research gate

Routine product work may proceed directly when it does not change a major scientific claim:

- integrating an existing generator/API;
- UI/UX;
- file conversion/export;
- caching;
- retries/error handling;
- adapters;
- storage;
- queueing;
- performance engineering;
- deterministic rendering;
- packaging;
- observability;
- API endpoints;
- local/cloud routing;
- bug fixes;
- product UAT;
- regression tests.

These require normal engineering evidence, not T0→T5.

### Lightweight product checks

For ordinary product changes, require only:

1. acceptance criteria stated before implementation;
2. reuse-first check;
3. working end-to-end output;
4. no regression of already-working product paths;
5. provenance/logging sufficient to reproduce failures;
6. user-visible artifact/path when a manual UAT is required.

### When full scientific governance is still mandatory

Escalate back to the full governance framework only when at least one applies:

- a new scientific/mechanistic claim is being made;
- a benchmark outcome will permanently choose or kill an architecture;
- fresh/holdout evidence is opened;
- a statistical threshold or model is trained/tuned from outcome data;
- the experiment is expensive enough that a false decision would materially waste the project;
- public/research claims will be made from the result.

Otherwise, **build the product**.

### Product priority rule

When scientific purity and product learning compete, prefer the action that produces the most direct evidence about:

> Can a user give us a 2D image and receive a usable 3D asset with acceptable latency/cost?

Research exists to unblock this question, not to become the product.
