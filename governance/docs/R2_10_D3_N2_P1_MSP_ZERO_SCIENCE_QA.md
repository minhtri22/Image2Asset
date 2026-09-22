# R2.10-D3-N2-P1 — Mesh Structural Pathology Zero-Science QA

Date: 2026-09-22

Verdict: **D3_N2_P1_SPECIFICATION_QA_PASS**

Open HIGH findings: **0**  
Open MEDIUM findings: **0**  
Open LOW findings: **0**

Scope: specification-only QA. No D3-A2/D3-A3 GLB was opened, no mesh measurement was executed, no spent label/private mapping was read, and no candidate was frozen.

## Bound artifacts

- theory review Git blob: `0da688221ef201678c56467a8c8cf4a19fb8f873`
- theory contract Git blob: `ffb05a96e6cddc14ea3807149a43dc9d75e79a2c`
- P1 specification Git blob: `da4f1131df91d99195390ae71a69a6f72bee0182`
- P1 machine lock Git blob: `d9141be23d850a705b1fdfbbbcbd3987ec85aa37`

## QA checklist

| # | Check | Result |
|---|---|---|
| 1 | Exactly one D3-N2 family is carried forward | PASS |
| 2 | Family role is limited to hard structural-risk / abstention evidence | PASS |
| 3 | Semantic correctness / hidden-side correctness are explicitly out of scope | PASS |
| 4 | D3-A2 exact reconstruction audit SHA is frozen | PASS |
| 5 | D3-A2 ordered artifact-set SHA is frozen | PASS |
| 6 | REPO-GOV-V2 preserved audit path and migration-inventory blob are frozen | PASS |
| 7 | Historical D3-A2 GLB path-resolution rule is frozen | PASS |
| 8 | D3-A3 aggregate reconstruction SHA is frozen | PASS |
| 9 | D3-A3 independent reconstruction-audit SHA is frozen | PASS |
| 10 | D3-A3 artifact-inventory SHA and path are frozen | PASS |
| 11 | Runtime is pinned to preserved Python + trimesh 4.0.5 | PASS |
| 12 | CPU-only constraint is explicit; XPU/GPU initialization is forbidden | PASS |
| 13 | GLB load is process=False and does not silently repair geometry | PASS |
| 14 | Scene-node ordering and graph-transform application are deterministic | PASS |
| 15 | No merge/remesh/hole-fill/normal-fix precedes measurement | PASS |
| 16 | Scale and geometric-degeneracy tolerances are exact | PASS |
| 17 | Repeated-index face definition is exact | PASS |
| 18 | Duplicate-face definition is orientation-insensitive and exact | PASS |
| 19 | Edge-incidence definitions for boundary/manifold/non-manifold are exact | PASS |
| 20 | Winding-conflict definition is exact and independent of repaired normals | PASS |
| 21 | Face-connected-component construction is exact | PASS |
| 22 | Tiny-component thresholds are numeric and frozen before labels | PASS |
| 23 | Multiple similarly sized components are not automatically classified as orphan pathology | PASS |
| 24 | Self-intersection is explicitly NOT_MEASURED_V0 rather than silently approximated | PASS |
| 25 | Generic spike/protrusion threshold search is excluded | PASS |
| 26 | Exactly ten binary reason categories are frozen | PASS |
| 27 | Primary signal is one binary OR aggregation with no weights | PASS |
| 28 | reason_count is diagnostic only and cannot become a post-hoc substitute | PASS |
| 29 | Synthetic baseline is pinned and label-free | PASS |
| 30 | I1 isolated-vertex injection has an exact expected response | PASS |
| 31 | I2 degenerate-face injection has an exact expected response | PASS |
| 32 | I3 duplicate-face injection has an exact expected response | PASS |
| 33 | I4 boundary-hole injection has an exact expected response | PASS |
| 34 | I5 non-manifold-edge injection has an exact construction and expected response | PASS |
| 35 | I6 winding-conflict injection has an exact expected response | PASS |
| 36 | I7 orphan-fragment injection has exact scale and expected response | PASS |
| 37 | Synthetic suite must repeat deterministically before any pilot | PASS |
| 38 | Pilot identities are exact and selected independently of MSP outcomes | PASS |
| 39 | Pilot runtime/RSS/no-GPU gates are numeric and frozen | PASS |
| 40 | Full structural plane is frozen before labels/private mappings are read | PASS |
| 41 | D3-A2 contaminated labels are explicitly development-only | PASS |
| 42 | D3-A3 is explicitly spent and cannot confirm MSP | PASS |
| 43 | Binary reject-vs-nonreject target matches the narrow hard-risk role | PASS |
| 44 | Development metrics are defined without threshold fitting | PASS |
| 45 | Fisher p-value is descriptive and cannot rescue the gate | PASS |
| 46 | Leave-one-object-out robustness is exact and cannot alter the signal | PASS |
| 47 | M1 mechanism-integrity gate is exact | PASS |
| 48 | M2 runtime gate is exact | PASS |
| 49 | M3 non-degeneracy gate is exact | PASS |
| 50 | M4 reject-enrichment gate is exact | PASS |
| 51 | M5 risk-rate-separation gate is exact | PASS |
| 52 | M6 accept-safety gate is exact | PASS |
| 53 | M7 per-cohort direction gate is exact | PASS |
| 54 | M8 object-robustness gate is exact | PASS |
| 55 | Failure of any M1..M8 forbids same-plane metric relaxation/search | PASS |
| 56 | Successful development does not itself freeze the candidate | PASS |
| 57 | Fresh non-holdout confirmation remains mandatory after any future freeze | PASS |
| 58 | D3-C threshold/product-risk remains closed | PASS |
| 59 | Holdout remains SEALED | PASS |
| 60 | No implementation or scientific execution is authorized by this QA | PASS |

## Ambiguity review

No unresolved execution-changing ambiguity remains in the specification.

The following choices are deliberately strict and are **not** QA findings:

- `BOUNDARY_EDGE` is part of the fixed hard-risk OR. If this makes the signal too broad on spent meshes, the mechanism must fail rather than having the category removed post-hoc.
- general self-intersection is excluded from v0;
- semantic correctness is excluded;
- the tiny-fragment thresholds are fixed before any MSP outcome exists;
- the binary hard-risk signal is intentionally not a complete accept/borderline/reject classifier.

## Internal consistency review

The prose specification and machine-readable lock agree on:

- exact input identities;
- runtime and loader semantics;
- numerical tolerances;
- measurement definitions;
- excluded measurements;
- risk categories;
- synthetic injections;
- pilot limits;
- score-freeze ordering;
- spent-label identities;
- development metrics;
- M1..M8 gates;
- stop/promotion rules;
- downstream closures.

If implementation later discovers a contradiction between the two artifacts, execution must stop; neither artifact silently overrides the other.

## QA decision

The exact P1 specification is scientifically and operationally sufficient for a later **bounded implementation**.

This QA does **not** authorize implementation itself.

Next valid transition:

`D3-N2-P1 bounded implementation + static tests only`

followed by a separate execution authorization only if implementation QA passes.

`holdout100 = SEALED`.
