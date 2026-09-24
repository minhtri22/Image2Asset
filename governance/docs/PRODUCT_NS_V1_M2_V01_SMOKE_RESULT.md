# Product NS v1 — M2 v0.1 Small-Sample Smoke Result

Date: 2026-09-24

Status: PASS FOR MVP ENGINEERING FEASIBILITY

This is a product-smoke result, not a scientific superiority claim.

## Aggregate

- architecture: C + D + E-lite
- mode: SMALL_SAMPLE_PRODUCT_SMOKE
- cases: 3
- success: 3/3
- keep repaired: 1
- raw no-op: 2
- revert raw: 0
- elapsed: 79.264 s
- holdout100: SEALED

## 022_windex_bottle__v00

Decision: KEEP_REPAIRED.

Transactional D behavior:

- REMOVE_TINY_COMPONENTS: accepted
  - tiny components: 17 -> 0
  - 492 faces removed
  - 280 now-unreferenced vertices removed
  - no new active MSP reason
  - no protected topology count worsened
- REMOVE_DUPLICATE_FACES: no target
- REMOVE_DEGENERATE_FACES: rejected by topology guard
  - zero-area faces would improve 5 -> 0
  - but boundary edges would worsen 0 -> 13
  - operation rolled back

Final repaired mesh therefore keeps the safe orphan cleanup while preserving the original degenerate faces rather than puncturing the surface.

SCPC:
- RAW G = 0.2601315362
- REPAIRED G = 0.2673391969
- source-visible check remained acceptable.

## 051_large_clamp__v00

Decision: KEEP_RAW_NOOP.

- no tiny components;
- no duplicate faces;
- degenerate-face removal would improve repeated-index 4 -> 0 and zero-area 6 -> 0;
- however it would create 6 boundary edges;
- transaction was rejected;
- final asset remains RAW.

This is expected transactional behavior.

## 062_dice__v00

Decision: KEEP_RAW_NOOP.

No targeted MSP repair was present, so the mesh was left unchanged.

## MVP conclusion

M2 v0.1 demonstrates the intended product safety behavior on the bounded smoke:

```text
repair is useful and safe -> keep it
repair improves one metric but damages topology -> roll back that operation
nothing needs repair -> keep raw
```

This is enough to move forward with product integration. It is not enough to claim general quality improvement across arbitrary objects.

## Next product step

Do not deepen Smart Mesh yet.

Build a thin local product entrypoint that exercises the complete path on one or two fresh images:

```text
input PNG/RGBA
  -> preserved local TripoSR on Intel Arc XPU
  -> M2 transactional Smart Mesh
  -> E-lite relative selection
  -> final GLB + previews + manifest
```

Use only 1–2 fresh product-style images. Engineering reruns are allowed. No exact20, holdout, new model search, or formal scientific gate is required.
