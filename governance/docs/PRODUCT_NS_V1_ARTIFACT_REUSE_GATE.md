# Product North Star v1 — Artifact Reuse Gate

Status: FROZEN BEFORE T2 EXECUTION
Policy: REUSE-FIRST / NO-REDUNDANT-COMPUTE

## Goal

Do not pay again for a computation whose scientific output is already available and verifiable.

This applies to source acquisition/materialization, reconstruction/generation, rendering, feature extraction, training/fitting, scoring, deterministic normalization, review-package construction, and static/QA artifacts.

## Reuse decision

Does an inherited artifact already exist? If NO, compute. If YES, verify scientific identity. If identity verifies, REUSE and do not rerun. If it does not verify, bounded recovery/recompute is allowed.

Scientific identity is claim-specific. At minimum verify all relevant input bytes, model/checkpoint or exact trained artifact, algorithm/configuration/seed, preprocessing/postprocessing, output semantics, and artifact hash/provenance.

## T2 incumbent arm

The historical TripoSR arm should require almost no expensive compute. D3-A2 and D3-A3 already contain exact source artifacts, historical TripoSR outputs, exact neutral-render evidence, and closed provenance/integrity records.

T2 must first construct a reuse inventory for the 20 selected v00 cases. Expected result: 20 source images reused, 20 historical GLBs reused if verified, and 20 x 26 neutral views reused if verified. If all verify, historical TripoSR incurs zero reconstruction and zero rendering in T2.

## Training / fitted models

If a prior branch already trained/fitted an artifact and the new operation requires exactly that artifact under identical scientific identity, bind the checkpoint/model digest and reuse it. Do not retrain. D3-B2 fold PCA/ridge artifacts are currently not required by the T2 generator benchmark, so T2 must not retrain them.

## What is intentionally NOT reused as a primary outcome

Existing review labels are not automatically portable. The new T2 question compares multiple generator outputs under one blinded product-review plane. Historical D3-A2/A3 labels were created under different evidence sets and, for D3-A2, a contaminated review process.

Therefore T2 reuses the product rubric, blinding machinery, and presentation machinery, but creates new T2 review outcomes only after all generator evidence is frozen. This is not redundant compute because the scientific question/evidence bundle has changed.

## New generators

Tripo, Meshy, Hunyuan3D, or TRELLIS outputs cannot be inherited from TripoSR artifacts. Each distinct provider/model/version is a distinct scientific condition. No-cherry-pick and one-canonical-output rules still apply.

## Performance optimization

If a faster implementation is proven equivalent, it may be used for future computations. It does not force recomputation of already closed artifacts.

## Governance

A T2 launcher must emit a reuse inventory before any expensive execution with one of REUSED, MISSING, UNVERIFIABLE, or NEW_CONDITION. Only NEW_CONDITION and justified MISSING/UNVERIFIABLE entries may consume generation/render/training compute.

holdout100 = SEALED.
