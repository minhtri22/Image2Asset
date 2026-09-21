# R2.10-D2-A — Formal Close

Status: **FORMALLY CLOSED / NEUTRAL RENDER MATERIALIZATION EVIDENCE PASS**

## Bound evidence

- D2-A materialization result SHA-256:
  `02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62`
- independent D2-A integrity-audit report SHA-256:
  `60bb4ce6694ec8ac82eff03c62f404ca11a53ee1131df18d836411e4483c907d`
- integrity verdict:
  `D2_A_INDEPENDENT_RENDER_INTEGRITY_AUDIT_PASS`
- case directories verified: 100
- views per case: 26
- PNGs verified: 2,600
- total render bytes: 48,600,390
- checks: 2,604 PASS / 0 FAIL
- canonical render-set SHA-256:
  `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`

This render-set digest is the canonical neutral-render identity for downstream R2.10 specialist scoring.

## Governance close

The audit was zero-render and zero-model. It recorded no Blender invocation, rendering, DINO/XFeat model load or scoring, ECDF application, joint-score computation, review labels, GT utility, threshold selection or holdout access.

The historical PowerShell/native-exit discrepancy remains recorded as `POST_RESULT_RETURN_CODE_ANOMALY`; it does not change the independently verified render evidence and is not grounds to rerun D2-A.

D2-A rendering authorization remains consumed. Further rendering is forbidden absent a new protocol.

## Next gate

Open D2-B as **raw DINO scoring only**, using the exact frozen source corpus, exact audited render set, exact historical DINO implementation/model and no labels/GT/ECDF/joint score.
