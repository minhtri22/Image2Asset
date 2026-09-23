# Image2Asset Product North Star v1 — Inheritance Registry

This registry is append-only for inherited closed findings. A later program may challenge a finding only through an explicit premise-difference record.

| Inherited item | Status | What is inherited | What is NOT inherited |
|---|---|---|---|
| R2.1 quality-gate strategy review | PASS finding | GT-dependent M0 is not deployable; object/morphology conditioning and generalization are first-class risks; abstention is required | M0 as product gate |
| D3-A2 exact100 review | FORMAL STOP | Review-independence contamination is real; 100 assistant labels are diagnostic-only | Canonical/confirmatory primary labels; claim that label values are proven wrong |
| D3-A3 M0 source acquisition | PASS | exact100 source bytes/hashes | freshness for this new branch |
| D3-A3 M1 RGBA | PASS | exact100 deterministic materialization | product-quality evidence |
| D3-A3 M2 historical TripoSR reconstruction | PASS execution/integrity | 100/100 reconstruction under exact historical TripoSR substrate | generator quality PASS |
| D3-A3 M3 neutral render | PASS | 2600/2600 canonical render evidence | product quality PASS |
| D3-A3 M4 blinded package | PASS | review packaging / identity blindness | human-utility validation |
| D3-A3 M5 review | PASS integrity | clean assistant-rubric labels, 5 ACCEPT / 9 BORDERLINE / 86 REJECT | human-utility truth; freshness for T5 |
| D3-B PO-DINO-XFEAT-CONJ-v1 | FAIL / NOT SUPPORTED | scalar conjunction fails D3-A3 discrimination | impossibility of all quality gates |
| D3-B failure decomposition | PASS diagnostic | same-object signal persists; cross-object calibration dominates eligible pairs | product-ready same-object gate |
| D3-N1 IRCA/SCPC | MECHANISM FALSIFIED | exact prototype failed its frozen development gates | impossibility of all calibration/geometry mechanisms |
| D3-N2 theory gate | PASS theory review | mesh structural pathology is observable/independent enough for specification; reconstruction-stability route too costly under then-current plan | MSP product utility |
| D3-N2-P1 MSP spec QA | PASS 60/60 | exact MSP-HARD-RISK-v0 specification is available as a design asset | candidate freeze; measured utility; product priority |
| D3-B2 CSP-14 A/B/C | ZERO SURVIVOR | exact frozen G1..G6 development result remains immutable | confirmatory rejection of representation complementarity |
| D3-B2 post-closure audit | PASS audit | current CSP-14 family STOP/DEPRIORITIZE; attribution AMBIGUOUS; no HARD CLOSE | permission for same-plane rescue |
| historical TripoSR pipeline identity | PASS provenance | same frozen commit/checkpoint/runtime can be reproduced | claim that historical TripoSR remains competitive with current generators |

## Cross-cutting inherited invariants

- D3-A2 and D3-A3 are **spent development evidence**.
- D3-A3 is no longer fresh for a future confirmatory claim.
- `holdout100` remains **SEALED**.
- No D3-B/D3-B2 orientation flip, alternate arm search, gate rewrite, or same-plane rescue.
- Existing neutral-render and reviewer-rubric machinery may be reused for product benchmarking if its evidence semantics are unchanged.
- Existing MSP specification may be reused later if the product-baseline program identifies a structural-abstention need.

## What the new branch intentionally resets

Only the **product decision question** resets:

```text
old default:
  "how do we make the quality gate work?"

new default:
  "what subsystem actually blocks a usable Image2Asset product?"
```

Scientific evidence does not reset.

## Reuse registry for Product North Star v1

| Artifact class | Reuse policy in Product-NS-v1 |
|---|---|
| D3-A2 / D3-A3 exact source PNGs | REUSE REQUIRED; T2 exact20 already binds their SHA-256 values |
| D3-A2 historical TripoSR reconstruction outputs | REUSE REQUIRED for HISTORICAL_TRIPOSR baseline if exact case artifact hashes/provenance verify |
| D3-A3 M2 TripoSR reconstruction outputs | REUSE REQUIRED; M2 closed 100/100 and artifact hashes are bound by the closed result/audit |
| D3-A2 / D3-A3 historical neutral renders | REUSE REQUIRED if exact selected GLB + renderer/view semantics match T2 review evidence; do not rerender merely for symmetry |
| Frozen DINO/XFeat raw/features/scores | REUSE WHEN THE SAME DIAGNOSTIC IS NEEDED; they are not primary T2 product-quality evidence |
| D3-B2 Phase-S feature cache / A/B/C/CONTROL score planes | REUSE ONLY AS READ-ONLY DIAGNOSTIC EVIDENCE; no recomputation and no same-plane rescue |
| D3-B2 fold PCA/ridge trained artifacts/digests | NO RETRAIN if the exact same model artifact is needed for audit/reproduction; otherwise out of T2 scope |
| Existing review-package builders / neutral-render machinery | REUSE IMPLEMENTATION after exact semantics/static QA; do not redesign presentation unnecessarily |
| D3-A2 diagnostic labels | DO NOT reuse as primary product benchmark labels; review independence was contaminated |
| D3-A3 assistant-rubric labels | READ-ONLY inherited evidence; not reused as the new cross-generator blinded benchmark outcome because generator-comparison evidence/question changes |
| MSP exact specification + QA | REUSE DESIGN ASSET if structural-abstention becomes the selected product bottleneck; do not rewrite from scratch |

### Historical TripoSR T2 shortcut

For the exact20 incumbent arm: exact20 source hash -> locate inherited reconstruction artifact -> verify closed provenance + artifact hash -> locate inherited neutral 26-view render set -> verify renderer/view/input identity -> REUSE.

Only a missing/unverifiable artifact may be regenerated, and such regeneration must be explicitly classified as evidence recovery rather than a new model attempt.
