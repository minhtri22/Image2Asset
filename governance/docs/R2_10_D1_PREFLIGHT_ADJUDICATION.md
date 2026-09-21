# R2.10-D1 — Independent Preflight Adjudication

Status: **PASS / EXECUTION AUTHORIZATION ELIGIBLE**

Canonical workstation preflight reported:

- verdict: `D1_PREFLIGHT_PASS`
- report SHA-256: `be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e`
- frozen contract SHA-256: `256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d`
- free disk: `57278906368` bytes
- Python: `3.12.10`
- Torch: `2.13.0+xpu`
- XPU: `Intel(R) Arc(TM) 140V GPU (16GB)`
- contract tests: `14/14 PASS`

The preflight implementation returns PASS only if every identity check is PASS: canonical D0.1 report/verdict/governance, fresh manifest and exact 100 input PNG hashes, historical package hashes, TripoSR Git head/marker/runtime hashes, checkpoint hash, runtime identity and disk floor.

The workstation wrapper also prints every non-PASS check before exit. No non-PASS checks were reported.

No model load, reconstruction, Blender processing, scoring, labels, GT utility, threshold selection or holdout access occurred.

Decision: **D1 preflight PASS**. The immutable preflighted contract remains unchanged. Reconstruction authorization is issued as a separate artifact bound to the exact contract SHA and preflight report SHA.
