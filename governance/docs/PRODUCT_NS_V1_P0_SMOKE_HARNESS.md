# Product North Star v1 — P0 Smoke Harness

Status: **IMPLEMENTED / OFFLINE QA PASS / WORKSTATION SMOKE NEXT**

The P0 harness is the smallest real product loop currently supported:

```text
exact source image
   ├─ historical TripoSR → REUSE exact closed artifact
   └─ Tripo v3          → upload → image-to-model → poll → GLB
                                      ↓
                              validate GLB
                                      ↓
                         frozen neutral renderer
                                      ↓
                          comparable 26-view output
```

## Product behavior

- baseline reconstruction is never rerun when D1/M2 evidence and artifact SHA verify;
- historical preview views are reused;
- Tripo API key is read only from `TRIPO_API_KEY`;
- provider task IDs are persisted;
- interrupted polling resumes the same task;
- uncertain task creation fails closed rather than silently spending credits on a duplicate;
- failed/cancelled generation is not automatically regenerated;
- the provider's first canonical model output is used;
- successful model URLs are downloaded immediately into a durable local GLB;
- the existing neutral Blender renderer is reused rather than redesigned.

## Smoke cases

1. `022_windex_bottle__v00`
2. `051_large_clamp__v00`
3. `062_dice__v00`

These are spent inputs. The smoke run is product engineering evidence, not confirmation.

## Windows entrypoint

`ops/windows/product_north_star_v1/run_product_smoke.ps1`

Default:

- lane: `both`;
- cases: all three smoke cases;
- output: `D:\I2A\product_ns_v1\smoke_p0`;
- modern model: `v3.1-20260211` (Tripo H3.1 current stable snapshot);
- standardized renderer: inherited 26-view neutral renderer.

The launcher compiles and runs the offline tests before touching provider execution.

## External dependency

The only missing runtime dependency not available inside the ChatGPT/GitHub session is the user's Tripo API credential plus workstation-local D:\ artifacts/Blender.

No credential is committed or logged.

After a workstation smoke run, the primary return artifact is:

`D:\I2A\product_ns_v1\smoke_p0\smoke_summary.json`

Do not open exact20 until smoke output is inspected and the P0 path is usable.
## 2026-09-23 model-ID repair

A workstation smoke reached the Tripo API successfully but the provider rejected the alias `tripo-v3.1` with HTTP 400 / code 1004. The API response listed exact accepted snapshots, including `v3.1-20260211`.

The harness now pins `v3.1-20260211`, queries `/account/balance` before creating tasks, records deterministic HTTP 4xx create rejections as `CREATE_REJECTED`, and preserves fail-closed behavior for uncertain network failures. The prior rejected request returned no task_id; baseline reuse succeeded and is preserved.
