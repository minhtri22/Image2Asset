# R2.4-B workstation attempt 1 — pre-score evidence

Date: 2026-09-19

Classification:

```text
PRE_SCORE_INFRASTRUCTURE_FAILURE
NO_SCIENTIFIC_VERDICT
```

Observed from workstation log:

```text
ASSET PREP PASS 120/120
Blender 5.2.1 LTS
TypeError: enum "BLENDER_EEVEE_NEXT" not found in ('BLENDER_EEVEE', 'BLENDER_WORKBENCH', 'CYCLES')
facebook/dino-vitb16 not found in local cache while outgoing traffic was disabled
R2.4-B failed rc=1
```

Audit:

- no PO-DINO score file was successfully generated;
- no R2.2 evaluation result exists from this attempt;
- holdout100 was not opened;
- candidate scientific contract remains unchanged;
- rerun requires runtime-integrity patch plus `-AllowDownload`.

This file records the failed execution boundary. It must not be cited as a FAIL of the scientific candidate.
