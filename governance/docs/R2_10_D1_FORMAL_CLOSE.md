# R2.10-D1 — Formal Close

Status: **FORMALLY CLOSED / RECONSTRUCTION EVIDENCE PASS**

Date: 2026-09-20

## Bound evidence

- completion aggregate SHA-256: `613e24f284fa24a2a327674bfdb005088c5849f6d33d98fe297ee74867b31178`
- independent evidence-audit report SHA-256: `a1b987027ee7a0911d95237a1afff36834bee242c5ccdf3ca4dc4c3aadd6ff8b`
- evidence-audit verdict: `D1_RECONSTRUCTION_EVIDENCE_AUDIT_PASS`
- verified artifacts: 100 / 100
- unique artifact hashes: 100
- total artifact bytes: 59,567,720
- checks: 209 PASS / 0 FAIL
- canonical ordered artifact-set SHA-256:
  `3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0`

The artifact-set digest is the canonical reconstruction-corpus identity for downstream R2.10 stages.

## Failure/replay lineage

The first execution stopped at `022_windex_bottle__v08` with process/runtime exception `0xC000070A`. Exact replay attempt 2 succeeded under the unchanged frozen input/model/runtime identity. The event was adjudicated `REPLAY_RESOLVED_TRANSIENT_RUNTIME_EVENT`. No repeated retry policy was introduced.

## Governance close

D1 closes reconstruction evidence only. It does **not** claim asset quality and does not itself authorize:

- DINO/XFeat scoring;
- review-label access;
- GT utility access;
- threshold selection;
- holdout100 access.

All reconstruction authorizations are consumed. Further reconstruction is forbidden unless a new explicit protocol is opened.

## Next gate

Open R2.10-D2 as a new label-free stage. D2 must pass an exact-reuse preflight before any Blender render or specialist scoring is executed.
