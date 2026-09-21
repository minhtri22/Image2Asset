# R2.10-D2-B — Formal Execution Adjudication

Status: **RAW DINO SCORING PASS / INDEPENDENT SCORE-PLANE AUDIT REQUIRED**

## Bound workstation evidence

- result report SHA-256:
  `a21540780faf898862cfb41d6cdc41b09baf14beb8bd722833b2ee52a4920cd3`
- status: `COMPLETE`
- verdict: `D2_B_RAW_DINO_SCORING_PASS`
- cases: 100
- views per case: 26
- raw score CSV SHA-256:
  `9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93`
- provenance JSON SHA-256:
  `04c17e39579f3bff12dd295b4cce4ddaabfe1a682af1ba374cb216418745f8e9`
- raw DINO score-set SHA-256:
  `e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88`
- observed raw-score range:
  `[0.3259230852127075, 0.5631062388420105]`

Runtime evidence records Python 3.12.10, Torch 2.13.0+xpu and Intel Arc 140V 16GB.

## Governance

The result artifact records:

- no XFeat model/scoring;
- no ECDF application;
- no DINO rank;
- no joint score;
- no review labels;
- no GT utility;
- no threshold selection;
- no holdout access.

D2-C and all composition/evaluation gates remain false.

## Adjudication

`D2_B_RAW_DINO_SCORING_PASS_PENDING_INDEPENDENT_SCORE_PLANE_AUDIT`

The one-shot D2-B authorization is consumed and disabled. No DINO rerun is authorized.

## Next gate

Run a zero-model independent score-plane audit over the already-written raw CSV + provenance + result. The audit must not load DINO or recompute embeddings.

PASS closes only D2-B raw DINO evidence. It does not self-authorize D2-C.
