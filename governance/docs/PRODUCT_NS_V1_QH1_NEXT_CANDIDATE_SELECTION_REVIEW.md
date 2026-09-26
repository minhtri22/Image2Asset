# Product North Star v1 — QH1 Next Candidate Selection Review

## Decision question

After formally closing the locked SF3D endpoint for quality failure, is Hunyuan3D-2 / Hunyuan3D-2mini different enough in mechanism and plausible enough on the local workstation to justify another bounded preflight?

## Mechanism review

**PASS — materially distinct.**

The official Hunyuan3D-2mini shape configuration is not another direct single-pass reconstruction endpoint. Its shape path is:

    image
      -> configured DINOv2 image conditioner
      -> Hunyuan3D DiT
      -> iterative flow-matching scheduler
      -> learned 3D latent
      -> ShapeVAE decode
      -> volume / surface extraction
      -> mesh

The base mini configuration uses a 512 input setting and 512 latent tokens. The official loader reconstructs model, VAE and conditioner from the checkpoint state and then moves those components to the requested device/dtype.

This is sufficiently different from the already-tested TripoSR/SF3D family to make another bounded candidate test non-redundant.

## Which Hunyuan candidate first?

### Hunyuan3D-2 full

Deferred as the first local test. It is larger and does not buy a new mechanism relative to mini for the purpose of this boundary question.

### Hunyuan3D-2mini base

**Selected for preflight.**

Proposed lock:

- source repository: `Tencent-Hunyuan/Hunyuan3D-2`
- source commit reviewed: `f8db63096c8282cb27354314d896feba5ba6ff8a`
- model repository: `tencent/Hunyuan3D-2mini`
- proposed immutable model revision: `f90a0f7df7d5e6f71109cf333f6a95a0ae3194a6`
- subfolder: `hunyuan3d-dit-v2-mini`
- variant: `fp16`
- safetensors bytes: `3819958234`
- safetensors SHA256: `3cc66f3bea33e4062b7dbc875ffe1d70c4888914aec3e91b60f94e9bd01b522b`

The base variant is preferred over Fast/Turbo for the first quality boundary because it avoids making distillation an additional explanatory variable.

## Local feasibility

**CONDITIONAL — not killed, not proven.**

Positive evidence:

- the shape pipeline exposes arbitrary `device` and `dtype`;
- pipeline construction moves model, VAE and conditioner with `.to(device, dtype)`;
- upstream application code contains CPU/MPS-specific mesh-extraction handling;
- the exact base mini shape artifact is bounded (~3.82 GB), so the full 25.3 GB model repository need not be downloaded;
- 32 GB system RAM does not create an obvious source-level capacity contradiction.

Unresolved:

- upstream examples are CUDA/fp16-first;
- Windows CPU operator compatibility is not yet demonstrated;
- CPU runtime could be impractically slow because the standard path is iterative;
- actual peak RAM during latent sampling and surface extraction is unknown;
- Intel Arc XPU is not upstream-qualified for this path;
- the Tencent community license is custom and has territorial/distribution obligations that must be preserved if this becomes a product dependency.

## Selection verdict

`QH1_NEXT_CANDIDATE_SELECTION_REVIEW_PASS`

Selected candidate: **Hunyuan3D-2mini base**.

Authorized now:

- zero-generation source/runtime preflight;
- exact-file provenance/capacity checks;
- isolated environment qualification;
- offline full-model construction on CPU;
- bounded non-cohort runtime microprobe if full construction passes.

Not authorized yet:

- exact-six quality generation;
- XPU adaptation;
- texture model;
- Hunyuan3D full model;
- QH2/QH3/QH4.

Kill the candidate at preflight if local CPU/Windows feasibility fails. Only a preflight PASS may authorize another exact-six quality smoke.
