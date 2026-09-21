# R2.10-D0.1 — Formal Close

Status: **FORMAL CLOSED / HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE**

Canonical workstation rerun:

- verdict: `HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE`
- report SHA-256: `8ca5d0cb9762faccd341d8a1ce3c3f6a8e598b64ec794351d1f047ac0a468fcf`
- Python: `3.12.10`
- Torch: `2.13.0+xpu`
- XPU available: true
- XPU device: `Intel(R) Arc(TM) 140V GPU (16GB)`

The earlier report SHA `bbf884041611ba3be248809f9649773fedd159c8de9fcd4bd90ad47b8205b36e` is not a scientific pipeline-change result. It was invalidated because the verifier compared a Windows UTF-8 BOM in `TRIPOSR_COMMIT.txt` as content. After the verifier was corrected and regression-tested, the canonical rerun passed exact reuse.

No reconstruction, model load, scoring, review-label, GT-utility or holdout access occurred during D0.1.

Decision: D0.1 is formally closed and R2.10-D1 execution freeze may open. D1 preflight does **not** itself authorize reconstruction.
