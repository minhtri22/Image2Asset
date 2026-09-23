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
