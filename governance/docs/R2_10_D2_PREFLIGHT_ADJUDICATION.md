# R2.10-D2 Preflight — Independent Adjudication

Status: **PASS / D2-A ELIGIBLE / D2-B/C STILL LOCKED**

## Bound workstation evidence

- preflight report SHA-256: `ff8609c04d3775d4b1f6f42f8625cf064e6fd528dd653e48b7e75e9aa805e0f4`
- verdict: `D2_PREFLIGHT_PASS`
- checks: 8 PASS / 0 FAIL
- D2 contract SHA-256: `e6e4bd1baf4c6a72007bbaaed989a284699e78b0893e4a697009e6e9de5e5bc4`
- D1 audit SHA-256: `a1b987027ee7a0911d95237a1afff36834bee242c5ccdf3ca4dc4c3aadd6ff8b`
- reconstruction corpus identity: `3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0`

The preflight independently verified exact source blobs for the renderer, DINO and XFeat implementations; Blender 5.2.1 LTS; the local DINO snapshot; XFeat commit/weight identity; and the pinned Python/Torch/XPU specialist runtime.

The preflight performed no model load, rendering, DINO/XFeat scoring, label access, GT access, threshold selection, ECDF refit, joint-score computation or holdout access.

## Decision

Authorize **D2-A only**:

`100 frozen reconstruction GLBs × 26 frozen neutral directions = 2,600 PNG renders`.

D2-A is materialization evidence, not candidate evidence.

The historical renderer is reused exactly. For compatibility with its manifest schema, fresh `case_id` is copied into the renderer field `review_id` solely as a technical output-directory key. This does not attach or access any historical review label.

D2-B raw DINO scoring and D2-C raw XFeat extraction/scoring remain unauthorized until D2-A materialization passes an integrity audit.

## Failure rule

D2-A is one-shot. A run-start marker is written before Blender invocation. If execution terminates or produces invalid/partial evidence, the same authorization may not be rerun. The partial render state must be adjudicated before any new materialization authorization.
