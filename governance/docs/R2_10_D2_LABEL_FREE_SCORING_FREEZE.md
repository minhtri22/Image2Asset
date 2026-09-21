# R2.10-D2 — Label-Free Raw Specialist Scoring Freeze

Status: **FROZEN / PREFLIGHT REQUIRED / EXECUTION NOT YET AUTHORIZED**

## Input boundary

D2 consumes exactly the D1 reconstruction corpus identified by:

`artifact_set_sha256 = 3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0`

and the frozen fresh source manifest:

`706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`.

No case substitution is permitted.

## One scientific purpose

Generate the two already-preregistered production-observable specialist signals on fresh-development100 without labels:

1. raw DINO semantic/appearance score;
2. raw XFeat local-correspondence structural score.

D2 does not evaluate the candidate and does not compute the final conjunctive score yet.

## Exact reuse

### Neutral rendering

Reuse `r2_4_b/blender/render_neutral_multiview.py` exactly:

- Blender 5.2 family;
- explicit `BLENDER_EEVEE`;
- 26 non-zero directions in `{-1,0,+1}^3`;
- orthographic camera;
- neutral white material;
- transparent 224×224 PNG;
- 100 cases × 26 = 2,600 renders.

### DINO

Reuse `facebook/dino-vitb16` revision
`f010b0593df30cda23c40c5fb62811f21e53f5ec`,
weights SHA-256
`a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e`.

Frozen score:

`case_score = max_26_views(symmetric foreground-patch NN cosine)`.

No fine-tuning and no score modification.

### XFeat

Reuse official XFeat commit
`e92685f57f8318b18725c5c8c0bd28c7fe188d9a`
and weight blob
`9da942e9c7406b8add3746bf98d4b1840233cd92`.

Frozen extraction:

- top_k = 1024;
- detection_threshold = 0.05;
- mutual NN descriptor cosine, no cosine cutoff;
- RGB 256 preprocessing.

Frozen case score:

`max_26_views((mutual_matches/sqrt(source_keypoints*render_keypoints))*median_match_cosine)`.

## Deliberate separation

D2 writes raw DINO and raw XFeat planes only.

The following remain forbidden during D2:

- applying the frozen ECDF ranks;
- computing `min(dino_rank,xfeat_rank)`;
- label attachment;
- threshold search/selection;
- risk-budget adjudication;
- GT mesh/utility access;
- holdout100.

This keeps raw feature generation independent from candidate adjudication.

## Gate

Before rendering or scoring, D2 preflight must independently verify D1 corpus identity, source image identity, repository script blobs, Blender identity, DINO local snapshot, XFeat commit/weights and runtime dependencies.

Only `D2_PREFLIGHT_PASS` may authorize D2-A.
