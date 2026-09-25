# PRODUCT_USABILITY_ENVELOPE_V0_1 — UAT Advisory Policy

Date: 2026-09-25

Decision: visual UAT is advisory and non-blocking for continued MVP productization.

## Current execution evidence

The 10-case usability envelope completed all 10 pipeline cases successfully:

- 7 core-envelope cases;
- 3 non-blocking character challenges;
- 7 KEEP_REPAIRED;
- 3 KEEP_RAW_NOOP;
- 0 REVERT_RAW;
- holdout100 remains SEALED.

Manual visual UAT is still useful because execution success is not the same as visual usability. However, completing all 10 visual verdicts is not a prerequisite for moving the MVP forward.

## Governance rule

UAT answers: "where is the product currently weak?"

It does **not** answer: "may the MVP continue?"

Therefore:

- UAT can be completed incrementally;
- missing UAT verdicts produce PARTIAL_ADVISORY, not failure;
- NOT_USABLE records a product boundary/priority;
- character challenge failures never block the object MVP;
- core failures guide prioritization but do not automatically revoke the end-to-end MVP feasibility result;
- only a systemic integrity failure that makes the path unsafe or nonfunctional is a true blocking condition.

## Parallel path

The program may now proceed with MVP product hardening while UAT continues in parallel.

Examples of allowed next work:

- stable single-image entrypoint;
- transparent/opaque input preparation UX;
- 3D viewer / turntable UX;
- export packaging;
- runtime/latency reduction;
- defect telemetry and routing hooks;
- targeted generator comparison only when observed defects justify it.

No new scientific claim is implied.
