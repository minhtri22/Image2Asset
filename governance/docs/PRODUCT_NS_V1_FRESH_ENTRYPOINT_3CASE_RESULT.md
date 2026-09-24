# Product NS v1 — Fresh Entrypoint 3-Case Result

Date: 2026-09-25

Status: PASS FOR END-TO-END PRODUCT ENTRYPOINT FEASIBILITY

This is an MVP product result, not a scientific generalization claim.

## Aggregate

- architecture: LOCAL_TRIPOSR -> TRANSACTIONAL_SMART_MESH -> E-LITE
- fresh inputs: 3
- success: 3/3
- fresh TripoSR generations: 3
- resumed generations: 0
- keep repaired: 2
- raw no-op: 1
- revert raw: 0
- total elapsed: 552.959 s
- holdout100: SEALED

Runtime qualification:
- Python 3.12.10
- torch 2.13.0+xpu
- Intel Arc 140V GPU (16GB)
- TripoSR commit 4feebafc0d09fb7006deec09d25a978b03e793de
- checkpoint SHA-256 429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee

## Spray bottle

Decision: KEEP_RAW_NOOP.

Fresh TripoSR generation succeeded in 43.699 s.
Raw mesh had two zero-area faces. Removing them would create six boundary edges, so the transactional topology guard rejected that operation and retained RAW.

## Cup

Decision: KEEP_REPAIRED.

Fresh TripoSR generation succeeded in 44.210 s.

Transactional repair:
- tiny components: 8 -> 0
- removed 188 tiny-component faces
- removed 110 now-unreferenced vertices
- no new active MSP reason
- SCPC G unchanged at 0.4455951563

Degenerate-face removal was separately rejected because it would create 19 boundary edges.

## Clamp/tool

Decision: KEEP_REPAIRED.

Fresh TripoSR generation succeeded in 44.828 s.

Transactional repair:
- tiny components: 1 -> 0
- removed 16 tiny-component faces
- removed 10 now-unreferenced vertices
- no new active MSP reason
- SCPC G unchanged at 0.2961836353

Degenerate-face removal was separately rejected because it would create six boundary edges.

## Runtime observation

The three TripoSR generations consumed about 132.7 seconds in total, while the full entrypoint took about 553.0 seconds. Most wall-clock time is therefore outside raw generation, primarily the product evaluation/render path.

Do not optimize this yet unless visual UAT confirms the current product loop is worth keeping.

## Product conclusion

The selected MVP architecture now has a working fresh end-to-end path:

```text
new transparent PNG
  -> local TripoSR / Intel Arc XPU
  -> RAW GLB
  -> transactional Smart Mesh
  -> relative keep/no-op/revert controller
  -> final GLB + previews + manifest
```

The remaining unanswered product question is not whether the pipeline runs. It is whether the final GLBs are visually usable enough for the intended MVP.

## Next step

Perform lightweight visual UAT on the three final assets:

1. compare source image against the final GLB;
2. inspect front / side / oblique preview;
3. note major-shape distortion, missing parts, melted thin structures, wrong cavities/handles and obvious backside failures;
4. classify each as USABLE / USABLE_WITH_MINOR_DEFECTS / NOT_USABLE;
5. record only the observed defect and whether it comes from generator quality or post-repair.

Do not open new model search, deeper Smart Mesh work, exact20, or holdout before this UAT.
