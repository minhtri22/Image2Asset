# Product North Star v1 — QH1 Hunyuan3D-2mini Zero-Generation Preflight

## Question

Before spending the exact-six QH1 cohort, can the selected **Hunyuan3D-2mini base** endpoint be shown to be locally feasible on the current Windows CPU host?

This is a feasibility gate, not a quality experiment.

## Candidate lock

- source: `Tencent-Hunyuan/Hunyuan3D-2`
- source commit: `f8db63096c8282cb27354314d896feba5ba6ff8a`
- model: `tencent/Hunyuan3D-2mini`
- model revision: `f90a0f7df7d5e6f71109cf333f6a95a0ae3194a6`
- subfolder: `hunyuan3d-dit-v2-mini`
- file: `model.fp16.safetensors`
- bytes: `3819958234`
- content SHA256: `3cc66f3bea33e4062b7dbc875ffe1d70c4888914aec3e91b60f94e9bd01b522b`
- Xet hash: `e5d04846c8b192f340a77c49516af174ea0bb61dd6fcc3eee39ef65264aee681`
- local execution device: CPU
- canonical CPU dtype for this gate: float32

The fp16 checkpoint is loaded and cast to float32 for CPU compatibility. This is a runtime representation choice, not a weight or architecture modification.

## Why this preflight is deep

A package/import PASS is insufficient. The gate must traverse the complete runtime dependency chain before exact-six is authorized.

The preflight therefore checks, in order:

1. host disk and total RAM;
2. exact source commit and critical Git blobs;
3. isolated Python 3.12 shape-only environment;
4. CPU-only PyTorch plus import/dependency closure;
5. the same SDPA context used by the pinned Hunyuan source, plus core float32 operators;
6. source marching-cubes wrapper capability;
7. disk capacity again before model acquisition;
8. exact immutable config + safetensors download with Range resume;
9. checkpoint SHA256 and unified `model/vae/conditioner` key presence;
10. configuration contract;
11. host free RAM before model construction;
12. hard-offline full model construction on CPU;
13. two-step non-cohort DiT/conditioner probe using upstream `assets/demo.png`;
14. VAE forward;
15. bounded volume decoder probe;
16. measured RSS and latency projections to the prospective 30-step / octree-380 workload.

## Shape-only dependency boundary

The preflight intentionally excludes:

- Hunyuan texture generation;
- custom rasterizers;
- differentiable texture renderer builds;
- FlashVDM;
- `diso`;
- XPU/CUDA;
- rembg;
- any exact-six input.

The base shape pipeline uses the unified base-mini checkpoint. Its DINO conditioner is instantiated from the inline config and loaded from the same checkpoint; no second remote DINO model is expected.

## Non-cohort runtime microprobe

The microprobe uses only the upstream demo asset pinned by the source commit.

It does **not** write a GLB and it does not score visual quality.

Locked probe:

- 2 flow-matching steps;
- guidance scale 5.0;
- seed 12345;
- latent output only from the pipeline;
- VAE forward exercised separately;
- volume decoding at octree resolution 32;
- source marching-cubes wrapper exercised on a synthetic sphere.

The probe records the second denoise-step latency and volume-decoder throughput, then projects the prospective exact-six workload at:

- 30 inference steps;
- octree resolution 380;
- six cases.

This projection is a resource-feasibility estimate, not a quality result or performance guarantee.

## Blocking resource gates

- total physical RAM >= 24 GiB;
- available RAM before runtime >= 12 GiB, otherwise the run is BLOCKED by current host pressure and may be retried after closing other workloads;
- process peak RSS <= 24 GiB;
- system available RAM never below 2 GiB during the probe;
- free disk >= 8 GiB before setup;
- free disk >= 6 GiB immediately before model acquisition;
- free disk >= 2 GiB after model acquisition;
- full model load <= 600 s;
- second denoise step <= 180 s;
- VAE forward <= 300 s;
- bounded volume probe <= 300 s;
- projected octree-380 volume decode <= 3600 s/case;
- projected exact-six <= 12 h.

## Network policy

Model materialization is the only stage allowed to contact Hugging Face.

Runtime qualification sets:

`HF_HUB_OFFLINE=1`
`TRANSFORMERS_OFFLINE=1`

and additionally replaces Python socket connection functions with a deny guard. Any attempted network access during full model construction or the microprobe is a blocking runtime failure.

## Verdicts

### PASS

`QH1_HY3D2MINI_PREFLIGHT_PASS`

Consequence: candidate becomes exact-six **eligible**, but exact-six remains unauthorized until the returned evidence is formal-closed in the repository.

### KILL

`QH1_HY3D2MINI_PREFLIGHT_KILL`

Used for demonstrated host/candidate infeasibility: insufficient fixed resources, CPU operator incompatibility, offline model construction failure, runtime crash, excessive RSS, or a prelocked runtime projection gate failure.

Consequence: close Hunyuan3D-2mini and do not spend the exact-six cohort.

### BLOCKED_INFRA

`QH1_HY3D2MINI_PREFLIGHT_BLOCKED_INFRA`

Transport, source-provenance, or temporary host-pressure failures do not establish candidate infeasibility. They do not authorize exact-six and do not silently convert into PASS.

## Boundaries

- exact-six: not opened;
- Holdout100: SEALED;
- no QH2/QH3/QH4;
- no XPU;
- no texture generation;
- no GLB generated by the preflight;
- the upstream demo microprobe must never be interpreted as product-quality evidence.
