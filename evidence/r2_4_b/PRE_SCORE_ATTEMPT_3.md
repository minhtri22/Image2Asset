# R2.4-B workstation attempt 3 — external TLS reset before scoring

Date: 2026-09-19

Classification:

```text
PRE_SCORE_EXTERNAL_TLS_RESET
NO_SCIENTIFIC_VERDICT
```

Observed from workstation log:

```text
ASSET PREP PASS 120/120
DINO DOWNLOAD POLICY remote enabled
cleared inherited offline flags: HF_HUB_OFFLINE,TRANSFORMERS_OFFLINE
ConnectionResetError [WinError 10054]
requests / urllib3 could not complete Hugging Face metadata request
Blender stage not started
PO-DINO scoring not started
```

Audit:

- `-AllowDownload` reached the child process;
- inherited HF/Transformers offline flags were removed;
- the request reached the TLS/network path and was forcibly reset;
- no model bytes were loaded from an unverified source;
- no score or R2.2 evaluation was produced;
- holdout100 remained sealed;
- candidate `PO-DINO-MVC-v1` remains unchanged.

Response:

A verified-local-snapshot transport path was added. It accepts the frozen
`facebook/dino-vitb16` weights only when
`pytorch_model.bin` SHA256 equals:

```text
a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
```

The scorer re-verifies the hash before loading the model.

Final lightweight QA commit:

```text
ddfe0cad7a4a952ee9bc84d897603357778446d0
13/13 runtime-integrity tests PASS
```
