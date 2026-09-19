# R2.4-B workstation attempt 2 — pre-score download environment evidence

Date: 2026-09-19

Classification:

```text
PRE_SCORE_DOWNLOAD_ENV_FAILURE
NO_SCIENTIFIC_VERDICT
```

Observed:

```text
ASSET PREP PASS 120/120
-AllowDownload supplied
preflight child argv encoded allow-download = 1
facebook/dino-vitb16 cache still missing
LocalEntryNotFoundError: outgoing traffic disabled or unavailable
Blender stage not started
R2.4-B failed rc=1
```

External verification confirmed that the exact frozen revision
`f010b0593df30cda23c40c5fb62811f21e53f5ec`
exists on the Hugging Face repository and includes the expected model files.

Audit:

- no PO-DINO score file was generated;
- no R2.2 evaluation result exists from this attempt;
- holdout100 was not opened;
- no scientific candidate variable changed;
- candidate remains `PO-DINO-MVC-v1`.

Runtime fix:

`-AllowDownload` now clears inherited `HF_HUB_OFFLINE` and
`TRANSFORMERS_OFFLINE` only for the DINO preflight/scoring subprocesses.
The normal offline path preserves those variables.

GitHub Actions for the hardened runtime completed successfully with
runtime-integrity tests 8/8 PASS.
