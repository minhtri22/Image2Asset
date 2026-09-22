# R2.10-D3-A3 — Primary-label repository artifact repair

Date: 2026-09-22

Classification: **REPO_LABEL_ARTIFACT_TRANSCRIPTION_OMISSION_PRE_SCORING**

The first D3-B runner invocation passed contract tests and then stopped at the frozen-label boundary before any scoring or private mapping access.

The repository CSV `evidence/r2_10/d3/a3/d3_a3_primary_review_labels.csv` had accidentally omitted exactly one frozen row:

```text
R066,reject
```

The already-frozen primary-review result, label-integrity record and D3-B contract all specify exact opaque IDs `R001..R100`, total = 100, counts `accept=5, borderline=9, reject=86`, canonical CSV SHA-256
`9e8e65271ae3b4e142ad2d1ced4eab5d25ff3b8b03998350fc27b18e2b97bb6d`,
and canonical label-set digest
`0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e`.

This was therefore a repository serialization/transcription defect, not a new review outcome and not a reason to relabel.

Repair:

- restore the missing frozen row `R066,reject`;
- keep all other 99 opaque labels unchanged;
- keep the frozen review result and canonical digests unchanged;
- keep D3-B candidate/models/ECDF/composition/seeds unchanged;
- make the runner validate scientific label semantics (exact IDs/order, allowed labels, canonical label-set digest, counts and review-result fields) while the launcher continues to enforce exact Git blob bindings for repository text artifacts.

No DINO/XFeat scoring block had started, the private mapping had not been read, discrimination had not been evaluated, and holdout had not been accessed.

`holdout100 = SEALED`.
