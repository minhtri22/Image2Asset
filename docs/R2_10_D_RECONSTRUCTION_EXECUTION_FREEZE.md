# R2.10-D — Fresh-Development Reconstruction Execution Freeze

Status: **OPEN / HISTORICAL_PIPELINE_PROVENANCE_REQUIRED / NO RECONSTRUCTION**

Date opened: 2026-09-20

## Trigger

R2.10-C4-B is formal-closed PASS after independent audit of the exact fresh manifest and reconciliation of all 200 source hashes against canonical C3 evidence.

This stage freezes reconstruction execution before any fresh-development reconstruction is allowed.

## Frozen input cohort

Candidate:

`PO-DINO-XFEAT-CONJ-v1`

Dataset:

`YCB-fresh-dev100-r2.10`

Workstation input manifest SHA-256:

`706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`

Cases:

- exactly 100 case IDs;
- exactly 10 repaired identities × 10 frozen views;
- each input PNG is identified by the per-case PNG SHA-256 frozen in the C4-B manifest;
- no substitution and no post-view filtering.

## Historical-pipeline reuse requirement

The repository lineage states that Git was bootstrapped at R2.1-B and that the original workstation retains historical run ZIPs, large artifacts, model caches and earlier source packages. Git therefore does **not** contain enough historical R1/R2 reconstruction source provenance to safely invent a new TripoSR invocation.

Before reconstruction, D0 must recover and fingerprint the exact qualified historical reconstruction path used by R1/R2.

D0 must freeze or recover at least:

1. exact TripoSR implementation/source revision or source-tree identity;
2. exact checkpoint/model identity and cryptographic hash;
3. Python/runtime and dependency versions materially affecting inference;
4. device/backend used for the qualified R2 reconstruction path;
5. exact model-load path;
6. image preprocessing and alpha/background handling;
7. all inference parameters;
8. deterministic/stochastic state and seed behavior;
9. output format/name/layout;
10. failure, retry and resume semantics;
11. per-case output hashing;
12. resource bounds;
13. evidence manifest schema.

## D0 adjudication

Allowed verdicts:

- `HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE`
- `HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE`
- `HISTORICAL_PIPELINE_CHANGED_REQUIRES_QUALIFICATION`

Only `PASS_EXACT_REUSE` permits freezing the 100-case D1 execution package directly.

If the recovered implementation differs materially from the qualified historical path, the difference is an explicit changed variable and requires a separate qualification before the 100-case run.

Missing historical provenance is an evidence/provenance blocker, **not** a scientific reconstruction failure.

## D0 boundary

D0 is zero-reconstruction provenance work only.

Forbidden until D1 is fully frozen and QA PASS:

- running TripoSR on any of the 100 fresh cases;
- changing a frozen input PNG;
- identity substitution;
- post-view filtering;
- Blender quality renders;
- DINO scoring;
- XFeat scoring;
- review labels;
- GT utility metrics;
- threshold selection;
- opening holdout100.

## D1 execution freeze requirements

After D0 PASS, D1 must bind in one immutable execution contract:

- exact 100 case IDs;
- workstation C4-B manifest SHA-256;
- all 100 input PNG SHA-256 values;
- recovered TripoSR source identity;
- checkpoint SHA-256;
- backend/device;
- exact inference command/API;
- exact preprocessing;
- inference parameters;
- seed/determinism policy;
- output root/layout;
- failure/resume policy;
- resource ceilings;
- per-case result schema and hashes;
- aggregate evidence manifest;
- no labels/scoring/GT/holdout access.

Only then may a 100-case reconstruction run begin.

## Current decision

`reconstruction_authorized = false`

Next scientifically valid action: recover/fingerprint the historical R1/R2 reconstruction implementation from workstation artifacts and adjudicate D0.
