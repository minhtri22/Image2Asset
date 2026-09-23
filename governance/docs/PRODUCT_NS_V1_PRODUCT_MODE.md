# Product Mode Governance

**Mode:** PRODUCT-FIRST / LIGHTWEIGHT GOVERNANCE

## Default

Engineering and product iteration are the default.

A task should not be forced through a scientific protocol merely because the repository originated as research.

Use the smallest evidence burden that protects the actual decision.

## Three levels

### L0 — Engineering

Use for normal product work.

Required:
- acceptance criteria;
- implementation;
- test/UAT;
- regression check.

Examples: adapters, APIs, UI, exporters, caching, retries, performance, file handling.

### L1 — Product experiment

Use when comparing practical alternatives.

Required:
- fixed inputs;
- fair comparison;
- simple outcome table;
- no cherry-picking;
- cost/latency/failure logging;
- decision recorded.

Examples: TripoSR vs Tripo vs Meshy on exact20.

No bootstrap, preregistration ceremony, or formal hypothesis testing unless it changes the decision quality materially.

### L2 — Scientific / high-stakes

Use the full research framework only when:
- making a mechanism/generalization claim;
- training/tuning against outcome labels;
- opening fresh/holdout;
- making an irreversible architecture kill based on uncertain evidence;
- preparing public research claims.

## Efficiency rule

If an answer can be obtained reliably by opening the generated GLB and looking at it, do that before designing a statistical experiment.

If an existing artifact answers the question, reuse it before computing anything.

If a direct user UAT settles the product question, prefer UAT over proxy metrics.

## Product truth hierarchy

For this branch:

1. usable end-to-end asset;
2. user/UAT outcome;
3. direct visual/product defect evidence;
4. operational latency/cost/reliability;
5. automated proxy metric;
6. mechanism explanation.

Lower layers may help improve higher layers, but they do not override them.
