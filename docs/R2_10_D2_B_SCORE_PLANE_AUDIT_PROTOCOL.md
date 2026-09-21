# R2.10-D2-B — Independent Raw-DINO Score-Plane Audit

Status: **FROZEN / ZERO-MODEL / ZERO-SCORING**

## Frozen evidence

Result SHA-256:

`a21540780faf898862cfb41d6cdc41b09baf14beb8bd722833b2ee52a4920cd3`

Raw CSV SHA-256:

`9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93`

Provenance SHA-256:

`04c17e39579f3bff12dd295b4cce4ddaabfe1a682af1ba374cb216418745f8e9`

Frozen raw-DINO score-set SHA-256:

`e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88`

## Required checks

1. exact result report identity and PASS verdict;
2. exact raw CSV/provenance hashes;
3. exact fresh100 manifest identity;
4. exactly 100 unique score rows in exact fresh-manifest order;
5. `review_id == case_id`, exact object metadata and `outer_fold == object_id`;
6. each score parses to a finite float;
7. each `best_view` belongs to the frozen 26-view set;
8. observed min/max exactly reproduce result min/max;
9. provenance exactly reproduces the pinned DINO model/revision/weights/device and records no label/holdout access;
10. recompute the ordered raw-score digest:
    `SHA256(case_id NUL exact_score_string newline)`
    and require the frozen score-set SHA;
11. result governance must show no XFeat/ECDF/rank/joint/labels/GT/threshold/holdout access.

## Forbidden

- importing/loading DINO/Torch for scoring;
- any model inference;
- XFeat;
- ECDF/rank transform;
- joint score;
- labels;
- GT utility;
- threshold selection;
- holdout100.

PASS makes D2-B close-eligible only.
