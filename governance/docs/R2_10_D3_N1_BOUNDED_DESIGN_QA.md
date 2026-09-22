# R2.10-D3-N1 — Bounded Design Zero-Science QA

Date: 2026-09-22

Verdict: **D3_N1_BOUNDED_DESIGN_QA_PASS**

Open HIGH findings: **0**  
Open MEDIUM findings: **0**  
Open LOW findings: **0**

Scope: specification/design QA only. No DINO/XFeat inference, no SCPC materialization, no development-label evaluation, no candidate freeze and no holdout access were performed.

## QA checklist

| # | Check | Result |
|---|---|---|
| 1 | Scientific question is bounded to calibration + geometry evidence | PASS |
| 2 | D3-A3 failure mechanism is stated as a working hypothesis, not causal proof | PASS |
| 3 | Same-cohort rescue is explicitly forbidden | PASS |
| 4 | Development evidence is restricted to spent D3-A2/D3-A3 | PASS |
| 5 | Holdout is explicitly excluded | PASS |
| 6 | IRCA uses source-derived controls only | PASS |
| 7 | IRCA candidate input does not use object/class identity | PASS |
| 8 | Six positive controls are finite and numerically specified | PASS |
| 9 | Six negative controls are deterministic and RNG-independent | PASS |
| 10 | Negative-control seed uses source PNG SHA available in both spent cohorts | PASS |
| 11 | Canonical foreground rule is explicit: mask >= 0.5 | PASS |
| 12 | H/L anchors and invalid-span rule are explicit | PASS |
| 13 | Calibration formula is exact and bounded | PASS |
| 14 | Historical 26-view raw score can be reused without render rescoring | PASS |
| 15 | Missing raw artifacts cannot silently trigger fresh 26-view inference | PASS |
| 16 | SCPC inputs are source/render alpha only; no labels/GT/learned model | PASS |
| 17 | SCPC canonicalization, IoU, boundary rule, tolerance and aggregation are exact | PASS |
| 18 | MEt3R/MVGBench-style view self-consistency is not misapplied to deterministic renders from one mesh | PASS |
| 19 | Development prototype is exactly one formula: Q=min(F,G) | PASS |
| 20 | No fusion-weight/orientation/metric family search is allowed after outcomes | PASS |
| 21 | CAL/GEO/ARCH survival gates are numeric and falsifiable | PASS |
| 22 | Cost model enumerates inference/mask work and storage behavior | PASS |
| 23 | Unlabeled 20-case feasibility pilot is separated from scientific label evaluation | PASS |
| 24 | Runtime/RAM/XPU feasibility limits are explicit | PASS |
| 25 | Exactly one candidate name can be frozen only after all survival gates PASS | PASS |
| 26 | Fresh confirmation is required after candidate freeze | PASS |
| 27 | D3-A3 cannot confirm the new candidate | PASS |
| 28 | Fresh cohort scarcity cannot be solved by opening holdout | PASS |
| 29 | D3-C threshold/product-risk remains blocked | PASS |
| 30 | Current authorization stops at development implementation after this QA | PASS |

## Ambiguity review

No unresolved term remains that changes execution semantics.

Normative implementation details are split as follows:

- prose rationale and equations: `R2_10_D3_N1_BOUNDED_DESIGN.md`;
- machine-readable constants/gates: `r2_10_d3_n1_design_lock.json`.

If prose and machine-readable fields ever disagree, implementation must stop; neither document silently overrides the other.

## QA decision

The design is sufficiently specified to permit a **development-only implementation**.

This QA does not authorize:

- fresh validation;
- candidate promotion/freeze before survival result;
- threshold selection;
- product-risk evaluation;
- holdout access.

`holdout100 = SEALED`.
