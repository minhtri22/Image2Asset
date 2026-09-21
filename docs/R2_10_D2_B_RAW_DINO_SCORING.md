# R2.10-D2-B — Raw DINO Specialist Scoring

Status: **FROZEN / ONE-SHOT AUTHORIZED**

## Scientific purpose

Generate exactly one raw DINO semantic/appearance score per fresh-development case, without labels or any candidate composition.

D2-B is feature generation only. It does not evaluate `PO-DINO-XFEAT-CONJ-v1`.

## Frozen inputs

- fresh source manifest SHA-256:
  `706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7`
- D1 reconstruction corpus:
  `3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0`
- D2-A integrity audit SHA-256:
  `60bb4ce6694ec8ac82eff03c62f404ca11a53ee1131df18d836411e4483c907d`
- D2-A render-set SHA-256:
  `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`

## Exact DINO reuse

- model: `facebook/dino-vitb16`
- revision: `f010b0593df30cda23c40c5fb62811f21e53f5ec`
- local weights SHA-256:
  `a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e`
- scorer blob:
  `r2_4_b/scripts/score_po_dino.py = dbb7a656a114b9a168320a1d2f8ef23dbbfb6c9f`
- scoring library blob:
  `r2_4_b/scripts/po_dino_lib.py = f33e781faae20c51a1735ae1d7a116caac626b5c`
- DINO source validator blob:
  `r2_4_b/scripts/dino_source.py = 81dcaeb26e00168ee4b8eb483672b81b221fdb95`

Frozen score remains:

`max_26_views(symmetric source/render foreground-patch nearest-neighbor cosine)`.

Preprocessing remains grayscale RGB, 224×224, alpha-derived foreground, RGB128 composite and foreground patch threshold 0.25.

## Technical staging adapter

The historical scorer expects:

`<dataset-root>/staged500/images/<case_id>.png`

and a CSV containing `review_id,case_id,object_id`.

D2-B may create a dedicated temporary compatibility staging tree by byte-copying the exact fresh100 PNGs and re-verifying their SHA-256. It sets:

`review_id := case_id`

only as the technical render-directory key already used by D2-A.

This adapter changes no pixels, model, score, view set, preprocessing or scientific variable.

## Output

Exactly 100 raw score rows:

- review_id
- case_id
- object_id
- score
- outer_fold
- best_view

The runner additionally computes:

- exact output CSV SHA-256;
- provenance JSON SHA-256;
- canonical ordered raw-score digest over `case_id NUL exact_score_string newline`.

## Forbidden

- XFeat model load/extraction/scoring;
- ECDF application or refit;
- DINO rank;
- joint score;
- labels;
- GT utility;
- threshold selection;
- holdout100.

The run is one-shot. A marker is written before the historical scorer is invoked. Failure after that marker cannot be rerun under the same authorization.

A D2-B PASS does not self-authorize D2-C.
