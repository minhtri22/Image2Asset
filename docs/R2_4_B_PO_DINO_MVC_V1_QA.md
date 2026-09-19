# R2.4-B — PO-DINO-MVC-v1 QA

## Status

**PASS — READY FOR WORKSTATION RUN; candidate not yet evaluated.**

Executed before Git delivery:

```text
feature-library self-tests    6/6 PASS
governance tests              4/4 PASS
Python compile                    PASS
holdout access                    NO
GT metric input                   NO
label access during scoring       NO
candidate label fitting           NO
```

## QA coverage

- frozen 26-view contract;
- RGBA-alpha object crop;
- foreground patch selection;
- identity patch correspondence gives near-1 score;
- missing token support reduces symmetric correspondence;
- deterministic best-view selection;
- score generation source file does not reference review labels;
- score generation source file does not reference Chamfer/p95/F-score;
- case manifest passed to scoring is label-free;
- artifact resolver supports an extracted artifact root or existing evidence ZIP(s);
- labels are attached only after scores are frozen;
- R2.2 evaluator is reused unchanged.

## Runtime boundary not verified here

The container used for pre-run QA does not include Blender's `bpy` runtime or the pinned DINO weights, so this QA does not claim a real Blender/DINO inference PASS.

The workstation run must establish:

1. Blender 5.2 neutral render execution;
2. pinned `facebook/dino-vitb16` revision load;
3. 120/120 source/render score generation;
4. R2.2 evaluator result.

This is intentionally fail-closed.

`holdout100` remains sealed.
