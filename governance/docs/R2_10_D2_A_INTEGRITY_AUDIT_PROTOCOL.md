# R2.10-D2-A — Independent Neutral-Render Integrity Audit

Status: **FROZEN / ZERO-RENDER / ZERO-MODEL**

## Frozen inputs

D2-A result report SHA-256:

`02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62`

Frozen reported render-set SHA-256:

`07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`

Expected materialization:

`100 cases × 26 directions = 2,600 RGBA PNG files`.

## Audit definition

For each exact report row, reopen the corresponding PNG from the frozen render root and verify:

- exact case ID and frozen direction;
- file exists;
- SHA-256 equals the report;
- byte count equals the report;
- PNG decodes successfully;
- mode is `RGBA`;
- dimensions are `224×224`.

The directory tree must contain exactly 100 case directories and exactly 2,600 files, all PNGs, with no extra case/view/file.

Recompute:

`SHA256(case_id NUL view_id NUL png_sha256 newline)`

over the exact report order and require equality to:

`07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`.

## Governance

The auditor may read files and hash/decode PNGs only.

Forbidden:

- Blender invocation or rendering;
- DINO model load or scoring;
- XFeat model load/extraction/scoring;
- ECDF application/refit;
- joint-score computation;
- review-label access;
- GT utility access;
- threshold selection;
- holdout100 access.

PASS closes only D2-A materialization evidence. D2-B remains a separate authorization gate.
