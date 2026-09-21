# R2.1-B QA Report

## Final delivery status
**PASS — 32/32 checks**

## Executed tests
- self-test: 7/7 PASS
- synthetic end-to-end: 24/24 PASS
- real replay4 GLB load + exact triangle projection smoke: 2/2 PASS
- Python compile: PASS

## QA corrections before delivery
1. Rejected stochastic surface-point rasterization because it created false topology holes.
2. Rejected RGB-derived source masks because neutral-background-colored object pixels created false internal holes.
3. Final contract uses exact triangle-union mesh silhouettes + official staged RGBA alpha masks.

## Final checks
| Check | Status | Detail |
|---|---|---|
| Python syntax/AST | PASS | 5 files |
| Python compileall | PASS | PASS |
| Frozen review rows | PASS | 120 |
| No holdout rows | PASS |  |
| Split counts | PASS | 80/40 |
| Label counts | PASS | 31/17/72 |
| Frozen A.d view rows | PASS | 120 |
| Frozen A.d review IDs exact | PASS |  |
| A.d predecessor is fail silhouette | PASS | FAIL_SILHOUETTE_FAMILY |
| No model/network imports: r2_1_b_lib.py | PASS | clean |
| No model/network imports: run.py | PASS | clean |
| No model/network imports: analyze.py | PASS | clean |
| No model/network imports: extract_part_features.py | PASS | clean |
| Holdout fail-closed | PASS |  |
| Exact staged alpha source mask | PASS |  |
| No RGB source re-segmentation | PASS |  |
| Triangle rasterizer exact | PASS |  |
| No stochastic surface rasterization | PASS |  |
| A.d best direction reused | PASS |  |
| Calibration/validation split explicit | PASS |  |
| Borderline excluded only from binary fit | PASS |  |
| Object-level LOOO | PASS |  |
| Predeclared PASS/FAIL/INCONCLUSIVE gate | PASS |  |
| PowerShell interpolation sanity | PASS | [] |
| DatasetRoot required | PASS |  |
| No model execution/recreate flags | PASS |  |
| Self-test | PASS | 7/7 PASS |
| Synthetic end-to-end | PASS | 24/24 feature extraction + analysis PASS |
| Real GLB projection smoke | PASS | 2/2 replay4 GLBs PASS |
| QA caught pre-delivery raster/source-mask defects | PASS | point-sampling holes + RGB-mask holes fixed before packaging |
| Required outputs documented | PASS |  |
| Clean-segmentation scope documented | PASS |  |

## Scientific boundary
- R2.1-A is closed as `FAIL_SILHOUETTE_FAMILY`.
- R2.1-B changes only the measurement feature family.
- Exact R2.1-A.d best-view direction is reused; no re-optimization.
- Source masks come from the already-staged official YCB RGBA alpha.
- Existing `final.glb` artifacts only; no reconstruction inference.
- Calibration/validation only; `holdout100` remains sealed.
- If R2.1-B fails, the runner stops; it does not automatically open another metric family.
