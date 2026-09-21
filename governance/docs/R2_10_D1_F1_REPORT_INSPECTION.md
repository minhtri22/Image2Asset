# R2.10-D1-F1 — Existing Report Inspection

This helper is intentionally read-only. It does not rerun the F1 collector, does not touch TripoSR, does not load the model, and does not rewrite the canonical forensic report or ZIP.

Use it after an F1 collector returned `D1_F1_FORENSICS_INCOMPLETE` to print the exact non-PASS gating checks and the already-collected failed-case/log/runtime/event evidence while preserving the original report SHA.

Canonical F1 report currently under inspection:

`38b1600bca022d427f5eb3e9ccba06dc09a83bc908c98c746fab887fbce2a7df`

Retry remains forbidden.
