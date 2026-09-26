# Product North Star v1 — QH1 Stable Fast 3D Formal Close

## Question

Does the locked Stable Fast 3D CPU endpoint visibly improve the four exact failing-core cases versus reuse-only TripoSR while preserving the two controls?

## Execution

Exact-six execution completed successfully:

- generation: 6/6
- GLB reload: 6/6
- neutral matched-view renders: complete
- review package: complete
- review ZIP SHA256: `d95cea9fd877e530df9958910266b97f61f9ef967530f13c04589d1b51800b15`
- Holdout100: SEALED

Execution verdict: **PASS**.

## Manual matched-view quality review

| Case | Role | Incumbent | SF3D | Relative observation |
|---|---|---|---|---|
| E01 Windex Bottle | failing core | NOT_USABLE | NOT_USABLE | no clear uplift; severe global/depth collapse remains |
| E03 Fork | failing core | NOT_USABLE | NOT_USABLE | no clear uplift; thin structure/tines collapse |
| E04 Padlock | failing core | NOT_USABLE | NOT_USABLE | regressed; cavity/shackle/body structure is lost |
| E07 Chain | failing core | NOT_USABLE | NOT_USABLE | regressed; linked structure collapses |
| E05 Adjustable Wrench | control | USABLE_WITH_MINOR_DEFECTS | NOT_USABLE | unacceptable control regression |
| E02 Foam Brick | control | USABLE | USABLE_WITH_MINOR_DEFECTS | preserved sufficiently, but no clear uplift |

Observed:

- failing-core clear improvements: **0/4**
- controls preserved without unacceptable regression: **1/2**

## Adjudication

- execution: `QH1_SF3D_CPU_SMOKE_EXECUTION_PASS`
- product quality: `QH1_SF3D_CPU_SMOKE_QUALITY_FAIL`
- promotion: **NO**
- SF3D candidate: **FORMALLY CLOSED**
- QH1 program: **REMAINS OPEN**

The negative result is specific to the locked SF3D endpoint/configuration tested here. It is not a universal claim about all possible SF3D modifications. No same-candidate tuning/rescue is authorized without a new mechanism-level reason.

QH2/QH3/QH4 remain closed. Holdout100 remains SEALED.
