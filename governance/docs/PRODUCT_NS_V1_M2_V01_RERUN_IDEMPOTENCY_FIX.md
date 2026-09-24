# Product NS v1 — M2 v0.1 Rerun Idempotency Fix

Date: 2026-09-24

The workstation rerun exposed a stale-output problem after the transactional repair changed the selected candidate.

Audit found three rerun hazards:

1. final/asset.glb was immutable-by-hash even though it is a derived selection output;
2. final/previews/*.png had the same problem;
3. render_standard reused a complete render directory solely because the expected PNG files existed, without binding that cache to the repaired asset SHA.

Fix:

- historical RAW artifacts remain strict/reuse-only;
- derived final GLB and final previews use replace-on-different-hash materialization;
- whenever a changed repaired candidate needs rendering, its per-case repaired render directory and render manifest are removed first, forcing renders from the current repaired GLB;
- summary/case_result continue to be atomically overwritten.

Regression tests cover stale final-output replacement and stale render-cache invalidation.

This is an engineering rerun-safety fix only. No new dataset, generation, or scientific gate is introduced.
