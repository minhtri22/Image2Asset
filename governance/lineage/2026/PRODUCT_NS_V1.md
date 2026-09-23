# PRODUCT-NS-V1 Lineage

## 2026-09-23 — Program origin

Parent commit:

`209be9b9a0854424a0ca7786e651b180073d6d56`

Reason for new program:

D3-B2 correctly produced zero survivors under its frozen spent-development gates, but post-closure audit found failure attribution ambiguous and no HARD CLOSE. More importantly, quality-gate research had become the default path despite the product North Star being end-to-end 2D→3D utility.

Program change:

```text
quality-gate-first
      ↓
product-baseline-first
      ↓
identify actual dominant blocker
      ↓
research only that subsystem
```

All closed historical evidence is inherited through `INHERITANCE_REGISTRY.md`.

No historical verdict is rewritten.

No benchmark measurement occurred during program creation.

`holdout100 = SEALED`.
