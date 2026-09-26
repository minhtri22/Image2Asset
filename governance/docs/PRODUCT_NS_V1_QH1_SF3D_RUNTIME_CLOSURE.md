# Product North Star v1 — QH1 SF3D Runtime Closure

## Why this stage exists

The original setup qualified installation, imports, native extensions, rembg, and the main SF3D checkpoint, but it did not instantiate the complete SF3D model. The first exact-six launch therefore exposed a transitive runtime dependency during model construction: `DINOV2SingleImageTokenizer` loads `facebook/dinov2-large`.

This stage closes the runtime dependency surface before any case is attempted.

## Frozen dependency

- SF3D source: `ff21fc491b4dc5314bf6734c7c0dabd86b5f5bb2`
- SF3D model revision: `f0c9a8ffd62cb1bbc8a7a53c9f87a0be1b6be778`
- DINOv2 repository: `facebook/dinov2-large`
- DINOv2 revision: `47b73eefe95e8d44ec3623f8890bd894b6ea2d6c`
- DINOv2 safetensors bytes: `1217522888`
- DINOv2 content SHA256: `399fba97a95f22c36834418bc69373364a99af3a1153da1c0fb31db567c92e23`
- DINOv2 Xet hash: `14377984bf1cbe0fea804ba125fca8f5575d7fdb55424ca594f8698e41bd25f7`
- image tokenizer upstream blob: `73dff311158c2932b1f0cf69a34c1dedfaddb374`

Only `config.json` and `model.safetensors` are required because SF3D directly instantiates `Dinov2Model`; no image processor is used on this path.

## Local redirect

The pinned `sf3d/models/tokenizers/image.py` is blob-guarded and receives a narrow compatibility redirect:

- original default remains `facebook/dinov2-large`;
- when `SF3D_DINOV2_LOCAL_DIR` is present, the exact local directory is passed to `Dinov2Model.from_pretrained`;
- `local_files_only=True` is forced for that local redirect;
- no DINOv2 architecture or weights are modified.

## Qualification gate

Runtime closure PASS requires all of the following:

1. exact DINOv2 revision materialized locally with resumable file acquisition;
2. DINOv2 model byte-size and SHA256 match the lock;
3. DINOv2 config critical architecture fields match;
4. `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`;
5. full `SF3D.from_pretrained(local_sf3d_dir,...)` succeeds;
6. model moves to CPU and enters eval mode;
7. `run_image()` is not called;
8. no case execution occurs; Holdout100 remains sealed.

The verdict is `QH1_SF3D_RUNTIME_CLOSURE_PASS`.

## Existing exact-six attempt

The launch at repo head `381a66ea59a643b0406700f8656c68586810f758` wrote the attempt marker and then failed during DINOv2 resolution before model construction completed. The case loop occurs after model load, so no QH1 case was attempted.

This is classified as `PRE_CASE_TRANSITIVE_RUNTIME_DEPENDENCY_CLOSURE_FAILURE`, not a scientific result. The original attempt marker must be preserved. After runtime-closure PASS, the same attempt may continue only if local residue audit confirms:

- no `generation_result.json`;
- no case files under `runs/`;
- no render files;
- no review files.

This is continuation after a pre-case harness repair, not an automatic scientific retry.

## Boundaries

Exact six only. CPU only. remesh=none. No QH2/QH3/QH4. No retraining. No paid cloud. Holdout100 SEALED.


## Runtime closure extension — OpenCLIP

The first offline full-model construction progressed past DINOv2 and then stopped in `ClipBasedHeadEstimator.configure()`. The pinned SF3D source requests OpenCLIP `ViT-B-32` with pretrained tag `laion2b_s34b_b79k`, which open_clip_torch 2.24.0 maps to `laion/CLIP-ViT-B-32-laion2B-s34B-b79K/open_clip_pytorch_model.bin`.

Pinned local artifact:

- repository: `laion/CLIP-ViT-B-32-laion2B-s34B-b79K`
- revision: `1a25a446712ba5ee05982a381eed697ef9b435cf`
- file: `open_clip_pytorch_model.bin`
- bytes: `605219813`
- SHA256: `1bd3c7172de5b207ceac554f5ab5266166f3b9baccc9af5989bc801016d080ad`
- Xet hash: `ad1203a17ef4d53b418cec05d433c59f2be4d0f25c985da5b66bb64d01ee0a1e`
- SF3D estimator upstream blob: `e267c7c7be25cbee73b0655777f7e84dd3992fa7`

OpenCLIP 2.24.0 accepts an existing local filesystem path in its `pretrained` argument. QH1 redirects only that argument via `SF3D_OPENCLIP_LOCAL_PATH`; model architecture and weights are unchanged. Offline full-model construction remains the gate.


## Formal close — runtime closure PASS

The workstation return was adjudicated as `QH1_SF3D_RUNTIME_CLOSURE_PASS`.

- SF3D checkpoint SHA256 matched the frozen lock.
- DINOv2 was reused from the pinned local artifact and re-verified.
- OpenCLIP ViT-B-32 was materialized from the pinned revision and matched the frozen byte-size and SHA256.
- `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` remained enabled.
- Full `SF3D.from_pretrained(...)` completed, the model moved to CPU, and eval mode was set.
- `run_image()` was not called; no QH1 case was attempted; Holdout100 remained SEALED.

This closes runtime dependency qualification only. It is not a product-quality result and is not added to LINEAGE. The existing exact-six attempt may continue only through the guarded launcher, which must preserve the original attempt marker and pass its residue audit before case 1.
