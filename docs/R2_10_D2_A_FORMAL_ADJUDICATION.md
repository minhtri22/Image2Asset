# R2.10-D2-A — Formal Adjudication

Status: **MATERIALIZATION PASS / RETURN-CODE ANOMALY / INDEPENDENT AUDIT REQUIRED**

## Bound workstation evidence

- D2-A result report SHA-256:
  `02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62`
- report status: `COMPLETE`
- report verdict: `D2_A_NEUTRAL_RENDER_MATERIALIZATION_PASS`
- cases: 100
- views per case: 26
- PNGs: 2,600
- render bytes: 48,600,390
- canonical reported render-set SHA-256:
  `07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`
- D2-B authorized: false
- D2-C authorized: false

## Harness anomaly

After the PASS report was written, the PowerShell wrapper observed a non-zero native exit code and emitted the generic one-shot stop message.

Inspection of the frozen Python runner shows that its PASS branch writes the completed report, prints the PASS summary and executes `return 0`; the wrapper captures `$LASTEXITCODE` immediately after invoking the runner.

The available evidence therefore does not identify the cause of the observed exit-code discrepancy. It is recorded as:

`POST_RESULT_RETURN_CODE_ANOMALY`

It is not treated as a scientific or materialization failure because the completed result artifact itself records a fully validated 100 × 26 render set. D2-A will not be rerun to resolve the harness anomaly.

## Adjudication

Formal D2-A materialization adjudication:

`D2_A_NEUTRAL_RENDER_MATERIALIZATION_PASS_PENDING_INDEPENDENT_INTEGRITY_AUDIT`

The reported render-set identity is frozen prospectively for the audit:

`render_set_sha256 = 07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e`

The one-shot D2-A authorization is consumed and disabled.

## Next gate

Run a zero-render, zero-model independent integrity audit. It must verify:

1. exact D2-A report SHA;
2. exact 100 case directories;
3. exact 26 frozen view PNGs per case;
4. exactly 2,600 PNG files and no extra files under the render root;
5. every PNG SHA and byte count against the D2-A report;
6. every PNG is structurally readable, RGBA and exactly 224×224;
7. independently recomputed ordered render-set SHA equals the frozen value;
8. D2-A report governance shows no DINO/XFeat scoring, ECDF/joint score, labels, GT, threshold or holdout access.

PASS may close D2-A only. It does not authorize D2-B/D2-C by itself.
