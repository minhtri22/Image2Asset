# R2.10-D3-N1 — Development Implementation Pre-Execution QA

Date: 2026-09-22

Verdict: **D3_N1_DEVELOPMENT_IMPLEMENTATION_QA_PASS**

Open HIGH findings: **0**  
Open MEDIUM findings: **0**  
Open LOW findings: **0**

Scope: static / zero-science QA of the implementation and launcher. No DINO/XFeat control inference, no SCPC development materialization, no spent-label evaluation, no candidate freeze, no fresh validation and no holdout access occurred in this QA.

## Bound implementation

- design document Git blob: `7bac67a960fb9f1f090c3bae5f7dd61903f81510`
- machine design lock Git blob: `229f414f4719532a777eda28f2c1732560072e7f`
- design QA Git blob: `d7573d93c3864a0dcb5589397d8a7ea6110e8553`
- development runner Git blob: `3fc1659d7966552b77a8a7318d7c9f35cf492016`
- implementation tests Git blob: `48d54e452499e353a757c3244aee7fc3cc188697`
- Windows launcher Git blob: `4644c25d2bb77c4ada7d68f8d717078f489abbfa`

## QA checklist

| # | Check | Result |
|---|---|---|
| 1 | Runner constants bind exact QA-passed design/lock | PASS |
| 2 | Launcher verifies exact authorized repository blobs | PASS |
| 3 | Static tests execute before scientific runtime | PASS |
| 4 | Scientific runner uses pinned XPU Python; pytest remains ambient-only | PASS |
| 5 | D3-A2 exact manifest/raw DINO/raw XFeat/joint artifacts are SHA-bound | PASS |
| 6 | D3-A3 exact M1 manifest/joint plane are SHA-bound | PASS |
| 7 | Both frozen render reports/inventories are SHA-bound | PASS |
| 8 | All 5,200 spent render PNGs are independently rehashed before model load/checkpoint reuse | PASS |
| 9 | Source PNGs are SHA-reverified per case before control scoring | PASS |
| 10 | DINO local snapshot and exact weight SHA are validated before use | PASS |
| 11 | Frozen DINO primitive/source-validator Git blobs are enforced | PASS |
| 12 | XFeat commit/weight identity and frozen adapter blob are enforced | PASS |
| 13 | Exact six positive IRCA controls are implemented | PASS |
| 14 | Exact six deterministic histogram-preserving negative controls are implemented | PASS |
| 15 | Negative-control foreground definition is mask >= 0.5 | PASS |
| 16 | H/L anchors, invalid-span rule and clipping match the design lock | PASS |
| 17 | IRCA uses no label/object-class/cohort calibration statistic | PASS |
| 18 | SCPC uses alpha masks only; no learned geometry model or GT | PASS |
| 19 | SCPC canonicalization, IoU, tolerant boundary F1 and max-26 aggregation are implemented | PASS |
| 20 | Per-view SCPC evidence is checkpointed, not only the winning scalar | PASS |
| 21 | Pilot is exactly 20 cases from 022 + 030 and reads no labels | PASS |
| 22 | Pilot repeatability/runtime/RSS/XPU limits match design | PASS |
| 23 | Development checkpoint identity includes design lock + source SHA + raw-score identities | PASS |
| 24 | Development score plane is frozen before any label/private-mapping read | PASS |
| 25 | D3-A2 diagnostic labels are explicitly development-only | PASS |
| 26 | D3-A3 labels are used only after D3-A3 is already spent | PASS |
| 27 | CAL/GEO/ARCH gates match the machine-readable design | PASS |
| 28 | Pooled and per-cohort metrics are emitted | PASS |
| 29 | Per-object summaries and leave-one-object-out diagnostics are emitted | PASS |
| 30 | Candidate freeze is never performed by this macro | PASS |
| 31 | No alternate control/geometry/fusion search path exists in the macro | PASS |
| 32 | Fresh acquisition/validation path does not exist in the macro | PASS |
| 33 | Threshold/product-risk path does not exist in the macro | PASS |
| 34 | Holdout access is false and `holdout100` remains SEALED | PASS |
| 35 | Plumbing interruption can resume only from case checkpoints matching the same design/input identities | PASS |

## Static-test coverage

The repository tests cover:

- design-constant identity;
- deterministic histogram-preserving negative permutation;
- exact calibration arithmetic;
- SCPC identity-mask sanity;
- ordinal concordance sanity;
- source-code ordering: score freeze precedes label/mapping reads;
- absence of fresh-validation/holdout/candidate-freeze execution.

Runtime-specific properties — XPU availability, exact local model files, local D3-A2 historical artifacts, complete render corpora, memory use and elapsed time — remain workstation checks and are intentionally evaluated by the macro itself.

## QA decision

The implementation is eligible for **development-only execution** under Lean Research Governance.

Authorized execution order remains:

```text
static tests
    ↓
unlabeled 20-case feasibility pilot
    ↓ if PASS
200 spent cases: IRCA + SCPC
    ↓
freeze development score plane
    ↓
ONLY THEN read spent labels/mappings
    ↓
CAL-SURVIVE → GEO-SURVIVE → ARCH-SURVIVE
```

A PASS of this implementation QA is not a scientific mechanism PASS.

If any survival gate fails, the current D3-N1 mechanism is falsified and the macro must not search alternate controls, alternate geometry metrics, fusion weights or score orientation on the same spent development plane.

If all survival gates pass, the macro may report `candidate_freeze_eligible=true` but still does **not** freeze the candidate. Candidate freeze remains the next separate scientific boundary.

`holdout100 = SEALED`.
