# R2.4-B — PO-DINO-MVC-v1 QA

## Status

**STATIC QA PASS — WORKSTATION RERUN REQUIRED; candidate not yet evaluated.**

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

## 2026-09-19 workstation attempt 1 — pre-score failure

Observed:

```text
ASSET PREP PASS 120/120
Blender 5.2.1 LTS
TypeError: enum "BLENDER_EEVEE_NEXT" not found; supported enum includes "BLENDER_EEVEE"
DINO cache miss with outgoing traffic disabled
R2.4-B failed before any PO-DINO score was produced
```

This is **not** a scientific FAIL of `PO-DINO-MVC-v1`. The run did not reach score generation or R2.2 evaluation.

The attempt also exposed an execution-integrity bug: Blender can terminate after a Python-script exception without making the orchestrator fail at that boundary. The runtime patch therefore:

1. uses Blender 5.2's explicit Eevee identifier `BLENDER_EEVEE`;
2. invokes Blender with `--python-exit-code 1`;
3. removes stale render/score/evaluation outputs before rerun;
4. requires exactly 120 cases × 26 expected PNG views before DINO scoring;
5. adds a runtime-integrity test that deliberately removes one render and requires fail-closed behavior;
6. preflights the exact pinned DINO model/revision before Blender so cache/network failure occurs before the 3120-render stage.

No frozen scientific variable changed: DINO model/revision, 26-view set, preprocessing, patch threshold, view score, case score, label isolation, and evaluation gate are unchanged.

The DINO cache miss is handled by rerunning with `-AllowDownload`; it is not a candidate change.

Post-patch static QA:

```text
runtime-integrity tests       6/6 PASS
Python syntax / AST               PASS
real Blender/DINO rerun       REQUIRED
holdout100 access                  NO
```

## Pre-rerun hardening verification

GitHub Actions on commit `107d08bcf8e183549b91f5df0926e4ddb5961c5e` completed successfully.

```text
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    PASS
overall lightweight QA     PASS
```

The runtime-integrity suite is now 6/6, including the requirement that the pinned DINO model is preflighted before Blender rendering.


## 2026-09-19 workstation attempt 2 — DINO download policy/environment failure

Attempt 2 used `-AllowDownload` and reached the early DINO preflight before Blender.

Observed:

```text
ASSET PREP PASS 120/120
allow-download argument reached the child process
facebook/dino-vitb16 still failed before cache population
LocalEntryNotFoundError / outgoing traffic disabled or unavailable
no Blender render stage started
no PO-DINO score produced
```

The pinned revision was independently verified to exist on Hugging Face. Therefore this is not a bad-revision failure and remains **pre-score infrastructure**, not a scientific candidate failure.

Runtime hardening after attempt 2:

- `-AllowDownload` now removes inherited `HF_HUB_OFFLINE` and `TRANSFORMERS_OFFLINE` from the DINO subprocess environment only;
- the same environment policy is applied both to the preflight and the later scoring subprocess;
- without `-AllowDownload`, inherited offline flags are preserved;
- if the preflight still fails after this patch, the remaining cause is external connectivity/proxy/firewall rather than the runner's local-only policy.

GitHub Actions on commit `f3f3d4f11fde25958cd198b183df1b4bd81bf4a2` completed successfully.

```text
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    8/8 PASS
overall lightweight QA     PASS
```

Frozen scientific variables remain unchanged.


## 2026-09-19 workstation attempt 3 — external TLS reset

Attempt 3 confirmed that the runner's download policy was no longer the blocker.

Observed:

```text
ASSET PREP PASS 120/120
DINO DOWNLOAD POLICY remote enabled
cleared inherited offline flags: HF_HUB_OFFLINE,TRANSFORMERS_OFFLINE
TLS handshake/request path reached huggingface.co
ConnectionResetError [WinError 10054]
no Blender render stage started
no PO-DINO score produced
```

This moves the root cause outside the experiment runner: the workstation network path to Hugging Face is being reset before the pinned model can populate the cache.

Scientific status remains unchanged:

```text
PO-DINO-MVC-v1 = NOT YET EVALUATED
holdout100     = SEALED
post-hoc tune  = NO
```

### Verified local-snapshot fallback

To remove the transport dependency without changing the candidate, the runtime now supports a local model directory containing the exact frozen model bytes.

Required weight identity:

```text
model_id              facebook/dino-vitb16
revision              f010b0593df30cda23c40c5fb62811f21e53f5ec
pytorch_model.bin SHA256
a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
```

The local path is accepted only if:

1. `config.json` exists and matches the frozen ViT-B/16 architecture fields;
2. `pytorch_model.bin` exists;
3. the full weights SHA256 matches the value above;
4. scoring re-verifies the snapshot immediately before model load;
5. provenance continues to record the canonical model ID/revision and records `model_load_mode=local_verified_snapshot`.

This changes transport only, not scientific signal definition.

Latest GitHub Actions verification:

```text
commit                     ddfe0cad7a4a952ee9bc84d897603357778446d0
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    13/13 PASS
overall lightweight QA     PASS
```

Intermediate CI failures on commits `83a86ea...` and `cd7ebd9...` occurred while the implementation had landed but the old runtime-integrity test still expected the previous function signature. They were superseded by the updated tests and final PASS above; they are engineering integration failures, not experiment results.


## 2026-09-19 workstation attempt 4 — completed renders written to a different relative-path root

Attempt 4 successfully passed the verified local DINO preflight and completed Blender rendering for all 120 development-visible cases:

```text
[120/120] R120 rendered 26 views
Blender quit
```

The failure occurred immediately afterward at the render-completeness verifier.

Observed path evidence:

```text
Blender saved renders under:
C:\r2_4_b_results\renders\...

the Python orchestrator was launched from the repository on D:
and the relative out-dir was interpreted independently by the two processes
```

Therefore all 120 cases appeared missing to the verifier even though Blender had completed the frozen 26-view render set. This is classified as:

```text
POST_RENDER_PRE_SCORE_PATH_RESOLUTION_FAILURE
NO SCIENTIFIC VERDICT
```

No PO-DINO score or R2.2 evaluation had been produced.

### Path-resolution and render-reuse fix

The runner now:

1. resolves `repo-root`, `out-dir`, render roots, and verifier paths to absolute paths before cross-process use;
2. prints the absolute output/render roots at run start;
3. supports `--existing-renders-dir` / PowerShell `-ExistingRendersDir`;
4. when existing renders are supplied, preserves them, skips Blender, verifies exactly 120 × 26 = 3120 expected PNGs, then continues to DINO scoring;
5. keeps score/evaluation reset separate from render reset so recovery cannot accidentally delete completed renders.

GitHub Actions verification:

```text
commit                     a2e7bc460a69bc856b6e98c923c2d3741cee936f
Compile                    PASS
Feature-library tests      PASS
Governance tests           PASS
Runtime-integrity tests    17/17 PASS
overall lightweight QA     PASS
```

Frozen scientific variables remain unchanged.


## 2026-09-19 final workstation run — scientific gate reached

The recovery run completed the full frozen path:

```text
PO-DINO scoring       120/120
LABEL ATTACH          PASS 120
R2.2 evaluator        completed
```

Evaluator summary:

```json
{
  "group_discrimination_eligible": false,
  "budget_complete": false,
  "selected_operating_point": null
}
```

Frozen adjudication:

```text
R2.4-B / PO-DINO-MVC-v1 = FAIL_GROUP_DISCRIMINATION_GATE
```

Reason: the preregistered candidate is eligible only when all three object-balanced discrimination metrics have 95% object-cluster-bootstrap lower bounds strictly above 0.5. The canonical evaluator returned `group_discrimination_eligible=false`.

`budget_complete=false` and `selected_operating_point=null` are not alternate failure reasons at this stage; the frozen candidate contract explicitly states that a product risk budget is not required for the R2.4-B discrimination gate.

Governance consequence:

- close `PO-DINO-MVC-v1`;
- do not tune DINO model/revision, view set, preprocessing, patch threshold, view score, or max-over-view case score on the current 120 reviewed labels;
- any changed signal definition requires a new candidate ID and preregistration;
- `holdout100` remains sealed;
- exact metric values/CIs and scorer provenance still need to be ingested from the workstation result files for complete evidence archival.
