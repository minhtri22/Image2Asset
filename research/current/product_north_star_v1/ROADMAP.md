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
- integrate at least one modern generator path;
- standardize output into the same product-facing asset format;
- expose full paths, timings and failures.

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
