# R2.10-D3-A2 — Blinded Reviewer Bundle & Label Collection Protocol

Status: **SPECIFICATION FROZEN / EXECUTION UNAUTHORIZED / QA PENDING**

Date: 2026-09-21

## Objective

Create an exactly reproducible, case-level blinded human review of the 100 fresh-development reconstructions under the formally closed D3-A1 rubric, without exposing candidate scores, case mappings, GT evidence, historical labels or threshold/risk outcomes.

This stage does **not** evaluate the candidate. It only materializes and freezes independent human utility labels.

## Frozen upstream anchors

- D3-A1 reviewer rubric blob: `7fcf162f106542777aeb7b6f89411223c26e1f13`
- D3-A1 zero-fresh QA blob: `b5f511bd5e8cfceeecdbd2ae3b291a0eddcd979f`
- fresh source manifest SHA-256: `706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`
- D2-A result SHA-256: `02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62`
- neutral render-set SHA-256: `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`

## Authorization state machine

A separate contract `contracts/r2_10_d3_a2_review_authorization.json` is required.

Before that gate is explicitly opened, all execution fields remain false.

### Phase M — bundle materialization

May later set only:

- `bundle_materialization_authorized=true`

while:

- `human_review_authorized=false`
- `label_validation_authorized=false`

Materialization uses the exact locked implementation and may only create the blinded reviewer root + private provenance root.

### Phase B — independent bundle audit

The bundle auditor independently rebinds:

- exact fresh manifest;
- exact D2-A result/render set;
- exact blind-order salt;
- exact H001..H100 mapping;
- exact copied source/render bytes;
- absence of case IDs, canonical hashes and network content from reviewer-visible files.

Required verdict:

`D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS`

This audit itself does not authorize human review.

### Phase R — human review

Only after Phase B PASS may the separate authorization gate be updated to:

- `human_review_authorized=true`

The reviewer sees only H001..H100 reviewer bundles and uses the frozen D3-A1 rubric.

Primary review:

- one human reviewer;
- one pass;
- exactly one of accept/borderline/reject per Hxxx;
- no numeric confidence;
- no case mapping or candidate score lookup;
- no post-result relabeling.

### Phase L — opaque label freeze

After H001..H100 are complete:

1. validate exact primary CSV schema `review_id,review_label`;
2. emit canonical LF CSV;
3. compute canonical label-set SHA-256;
4. complete reviewer attestation;
5. run independent opaque-label integrity audit.

Required verdict:

`D3_A2_OPAQUE_LABEL_INTEGRITY_AUDIT_PASS`

Until that verdict:

- no Hxxx→case_id join;
- no candidate-score attachment;
- no discrimination evaluation.

## Blindness

Reviewer root contains:

- `REVIEWER_MANIFEST.json` with opaque IDs/filenames only;
- H001..H100 directories;
- each directory: `source.png`, `view_01.png..view_26.png`, `index.html`.

Canonical hashes, case IDs and source/render provenance exist only in a separate private root.

The pre-lock finding that reviewer-manifest hashes could enable cross-reference was repaired before this specification lock.

## Contamination

Case-specific exposure before primary labeling is disqualifying, including:

- DINO/XFeat/joint score or rank linked to review case;
- Hxxx↔case_id mapping;
- GT mesh/metric;
- historical review label;
- case-specific threshold/risk result.

Any contaminated case prevents exact100 PASS. No silent replacement or relabeling.

Previously known aggregate D2-E outputs are explicitly documented background exposure and are not case-specific evidence.

## Boundary

D3-A2 produces human utility labels only.

It does not:

- alter the D3-A1 rubric;
- alter the candidate;
- attach candidate scores;
- select thresholds;
- evaluate product risk;
- open holdout100.

Only formal D3-A2 label-integrity closure may make D3-B discrimination-only specification eligible.
