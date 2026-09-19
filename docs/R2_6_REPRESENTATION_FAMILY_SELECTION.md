# R2.6 — Representation-Family Selection Review

Date: 2026-09-19

Status: **COMPLETE — XFeat selected for label-free feasibility probe only**

## Trigger

The previous production-observable DINO patch-correspondence chain is closed:

PO-DINO-MVC-v1: FAIL_GROUP_DISCRIMINATION_GATE
R2.4-B-FMD H-FM1: SUPPORTED
R2.4-B-FMD H-FM2: NOT SUPPORTED
R2.4-B-FMD H-FM3: NOT SUPPORTED
R2.5-A-SCD H-SCD1: NOT SUPPORTED

The next family must therefore be selected without using the current 120 utility labels.

## Selection criteria

Candidate families are reviewed only on:
1. production-observable inputs;
2. architectural fit to structural correspondence rather than semantic similarity;
3. source/render pair applicability;
4. license suitability for a potential production path;
5. reproducibility and checkpoint pinning;
6. inference feasibility on commodity workstation hardware;
7. implementation complexity;
8. independence from the current 120 labels.

Current 120 utility labels are not used to rank families.

## XFeat — selected for XF0

Official repository: verlab/accelerated_features

Pinned source commit:
e92685f57f8318b18725c5c8c0bd28c7fe188d9a

Pinned official weight Git blob:
weights/xfeat.pt
git blob SHA1 9da942e9c7406b8add3746bf98d4b1840233cd92

Relevant properties:
- dedicated local-feature extraction and image matching;
- sparse and semi-dense matching;
- compact 64-D local descriptors;
- official CPU inference path and hardware-constrained design;
- minimal core dependency on PyTorch;
- Apache-2.0 repository license;
- local-correspondence representation, distinct from the unordered DINO semantic patch set used in R2.4-B.

Decision: SELECT FOR LABEL-FREE FEASIBILITY PROBE. DO NOT YET CREATE A PRODUCTION CANDIDATE.

## LightGlue

Dedicated sparse local-feature matcher with Apache-2.0 code and weights, but requires a frontend feature extractor. Some common frontends have different licensing constraints.

Decision: DEFER.

Reason: introducing both a new frontend and a learned matcher simultaneously would change two representation components at once. XFeat alone is the cleaner first probe.

## Tiny RoMa / RoMa

RoMa is a dense feature-matching family and Tiny RoMa is built on XFeat.

Decision: DEFER UNTIL XFEAT FEASIBILITY IS KNOWN.

Reason: RoMa adds matcher machinery and therefore is a larger intervention than testing the XFeat local representation first.

## MASt3R

Architecturally strong fit for 3D-grounded image matching.

Decision: NOT SELECTED FOR PRODUCTION PATH.

Reason: official repository/checkpoint path is CC BY-NC-SA 4.0 / non-commercial and installation guidance is CUDA-oriented.

## VGGT

Strong geometry-grounded family producing camera parameters, depth, point maps, and point tracks.

Decision: DEFER.

Reason: current commercial checkpoint path is substantially heavier than required for the first representation-family probe and official quick-start is GPU/CUDA-oriented.

## Decision

The next stage is R2.6-XF0 — XFeat label-free feasibility.

This is an engineering/scientific feasibility characterization only.

It must not:
- access utility labels;
- access holdout100;
- fit a score;
- define a publish/reject threshold;
- promote a candidate.

Only after XF0 demonstrates that the representation produces usable source/render correspondence across the frozen development-visible cases may a new candidate contract be designed prospectively.

## Governance

current 120 labels used for family selection = NO
new production candidate = NO
PO-DINO-MVC-v1 = CLOSED
holdout100 = SEALED
