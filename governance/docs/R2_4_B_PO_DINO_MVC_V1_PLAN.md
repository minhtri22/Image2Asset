# R2.4-B — PO-DINO-MVC-v1

## Scientific question

Can a frozen DINO patch-representation correspondence score between the source object and neutral multi-view renders of the generated asset provide object-generalizable utility signal using production-observable inputs only?

## Why this is a new signal

PO-META-v0 failed. This candidate does not tune PO-META. It introduces one new information source: a pretrained visual representation comparing source-image structure with the generated 3D asset rendered from frozen views.

## Frozen before run

- DINO model: `facebook/dino-vitb16` at frozen revision `f010b0593df30cda23c40c5fb62811f21e53f5ec` (same pinned image-encoder lineage already used by TripoSR)
- no fine-tuning
- source crop from staged RGBA alpha
- grayscale RGB input
- 224×224
- 26 non-zero directions in `{-1,0,+1}^3`
- neutral white geometry-only render
- foreground patch occupancy threshold = 0.25
- view score = symmetric nearest-neighbor cosine over foreground DINO patches
- case score = max of the 26 frozen view scores
- no label fitting
- evaluation = QG-TARGET-EVAL-v1.0

## Pass gate

All three object-cluster-bootstrap 95% lower bounds must exceed 0.5:

- ACCEPT vs non-ACCEPT object-balanced AUC
- REJECT vs non-REJECT object-balanced AUC
- ordinal concordance

Risk budget is not required to test this threshold-free discrimination hypothesis.

## Governance

- GT mesh and GT metrics are forbidden inputs.
- Object identity is not an input to the score.
- Human labels are attached only after score generation for evaluation.
- `holdout100` remains sealed.
- If this candidate fails, changing DINO model, view set, score definition, patch threshold, or preprocessing constitutes a new candidate and requires a new preregistration.
