# R2.4-B workstation attempt 4 — post-render path-resolution failure

Date: 2026-09-19

Classification:

```text
POST_RENDER_PRE_SCORE_PATH_RESOLUTION_FAILURE
NO_SCIENTIFIC_VERDICT
```

Observed:

```text
[120/120] R120 rendered 26 views
Blender quit

example Blender output:
C:\r2_4_b_results\renders\R120\d+1+1+1.png

then:
render completeness FAIL: 120 case(s) invalid
first=R001
```

Root cause:

The frozen render job completed, but `out-dir` was still relative when passed across the Python → Blender process boundary. Blender resolved the relative render root onto drive C:, while the Python verifier resolved its own relative path from the repository/workstation context on drive D:.

No PO-DINO score or R2.2 evaluation was produced.

Response:

- all cross-process output roots are now resolved to absolute paths;
- a recovery mode `ExistingRendersDir` preserves and verifies the already-completed render set;
- recovery skips Blender and proceeds only if exactly 120 × 26 = 3120 frozen PNGs are present;
- scoring/evaluation reset no longer deletes reused renders.

QA:

```text
commit a2e7bc460a69bc856b6e98c923c2d3741cee936f
runtime-integrity 17/17 PASS
GitHub Actions PASS
```

Scientific candidate remains unchanged and holdout100 remains sealed.
