# R2.10-D3-A3-M5 — Primary Review Formal Close

Date: 2026-09-22

Status: **FORMALLY CLOSED / PRIMARY BLINDED ASSISTANT REVIEW COMPLETE**

Primary-review verdict:

`D3_A3_PRIMARY_REVIEW_COMPLETE`

Frozen opaque-label CSV SHA-256:

`9e8e65271ae3b4e142ad2d1ced4eab5d25ff3b8b03998350fc27b18e2b97bb6d`

Canonical opaque label-set digest:

`0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e`

Primary-review result SHA-256:

`b7f297a7db617910b24b50d64532bbb95985258caebef0b5521cf350f935699c`

## Frozen result

- reviewer modality: assistant visual reviewer
- product/model: ChatGPT / GPT-5.6 Sol
- reviewers: 1
- passes: 1
- numeric confidence: none
- label class: assistant-rubric utility labels
- exact opaque IDs: R001..R100
- accept: 5
- borderline: 9
- reject: 86
- total: 100

The review used only the already blinded M4 reviewer package and its opaque case-sheet evidence. The optional lossless PDF reviewbook is only a presentation wrapper around those exact `case_sheet.png` files; direct review of the same frozen case sheets does not add or remove scientific evidence.

Before label freeze the reviewer did **not** access:

- private review-ID to case-ID mapping;
- candidate DINO/XFeat/joint scores or score ordering;
- GT metrics/mesh;
- historical case labels;
- threshold/risk outputs;
- holdout information.

## Label-integrity checks

The frozen CSV contains exactly 100 unique rows in R001..R100 order, exactly one allowed label per row, and the observed counts sum to 100.

Canonical label-set digest rule:

`SHA256(review_id + NUL + review_label + LF)` in exact R001..R100 order.

No mapping join occurred during label creation or freeze.

## Scientific consequence

M5 is formally closed. The fresh D3-A3 cohort is now eligible for **candidate discrimination evaluation**, but not threshold selection, risk-budget evaluation or holdout access.

Important cohort distinction: the formerly closed D2-E joint-score plane belongs to the spent D3-A2 cohort (022/030/031/032/033/038/040/042/043/044) and must **not** be joined to these D3-A3 labels. Candidate scores for the new D3-A3 cohort (051/052/054/055/056/057/058/059/061/062) must be freshly materialized using the already frozen model/checkpoint/ECDF/composition semantics before discrimination is computed.

`holdout100 = SEALED`.
