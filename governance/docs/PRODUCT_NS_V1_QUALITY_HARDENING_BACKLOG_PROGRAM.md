# Product NS v1 — Quality Hardening Backlog Program

Date: 2026-09-25

Status: OPEN / PRODUCT-FIRST

The MVP UI/UX baseline is accepted. Further interface work is deferred unless a real usability defect appears.

## QH1 — Core reconstruction uplift

Backlog covered: B2 thin/linked structures, B3 hole/cavity preservation, B4 compound/global shape robustness, B5 open-tool refinement.

Exact product cohort:
- E01 Windex bottle — NOT_USABLE / global shape
- E03 Fork — NOT_USABLE / thin structure
- E04 Padlock — NOT_USABLE / hole/cavity
- E07 Chain — NOT_USABLE / linked thin structure
- E05 Adjustable Wrench — usable with minor defects / control
- E02 Foam Brick — usable / control

Incumbent TripoSR artifacts are reuse-only. Do not regenerate them.

First alternate endpoint: Stable Fast 3D (SF3D), local CPU quality smoke first. Do not invest in XPU adaptation unless a visible product-quality uplift appears.

Decision evidence is intentionally simple:
- generation success;
- GLB load/export success;
- USABLE / USABLE_WITH_MINOR_DEFECTS / NOT_USABLE;
- dominant defect;
- generation time;
- per-case visual improvement versus incumbent.

No statistical gate is required.

If SF3D materially improves the failing core cases, integrate it as an alternate generator endpoint. If not, keep TripoSR and test the next justified free/local candidate.

## QH2 — Character capability

Backlog: B1/B6.
Cases: Boxer, Cat Lady, Lady.
Non-blocking for the object MVP.
Open only after QH1 establishes a reusable alternate-generator path or rules out the first alternate endpoint.

## QH3 — Routing / verification

Backlog: B7.
Open only after at least two viable endpoints show distinct practical strengths.
Start with explicit routing before any learned router.

## QH4 — Runtime / latency

Backlog: B8.
Optimize only endpoints that survive quality selection.

## Boundaries

- holdout100 remains SEALED;
- no retraining;
- no same-plane rescue of closed D3-B2;
- no paid-cloud dependency;
- UI work is deferred unless a real defect appears;
- backlog findings remain advisory and do not block MVP continuation.

## Current QH1 transition

The zero-generation SF3D feasibility/preflight formally passed on 2026-09-25 with 24/24 blocking checks passed and zero generation attempted.

The exact-six SF3D CPU smoke package has passed static package review and is execution-authorized.

## Next single step

Run the isolated SF3D CPU setup, then execute exactly E01/E03/E04/E07/E05/E02. Materialize matched neutral review views and adjudicate per-case visible improvement versus the reuse-only TripoSR incumbent. Do not open QH2/QH3/QH4 before this QH1 result is reviewed.
