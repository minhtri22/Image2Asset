# Product NS v1 — QH1 Stable Fast 3D Zero-Generation Preflight

Date: 2026-09-25  
Status: PREPARED / EXECUTION PENDING  
Scope: QH1 only

## Purpose

Determine whether Stable Fast 3D (SF3D) is a feasible free/local CPU alternate generator for the exact six-case QH1 cohort before any generation is allowed.

This step is deliberately ZERO-GENERATION. It may inspect local prerequisites, hash inputs, query public source metadata, and verify gated-model access. It must not import/load the SF3D model, allocate model weights for inference, or generate any mesh.

Allowed result values after the local preflight runs:

    QH1_SF3D_PREFLIGHT_PASS
    QH1_SF3D_PREFLIGHT_BLOCKED

A PASS authorizes only preparation of the bounded six-case CPU quality smoke. It does not authorize XPU adaptation, character work, routing, runtime optimization, holdout access, or global replacement of TripoSR.

## Locked incumbent and cohort

TripoSR remains the incumbent and its QH1 artifacts are reuse-only.

Exact cohort:

- E01 Windex bottle — failing core / GLOBAL_SHAPE
- E03 Fork — failing core / THIN_STRUCTURE
- E04 Padlock — failing core / HOLE_CAVITY
- E07 Chain — failing core / LINKED_THIN_STRUCTURE
- E05 Adjustable Wrench — USABLE_WITH_MINOR_DEFECTS control
- E02 Foam Brick — USABLE control

Canonical cohort manifest:

    research/current/product_north_star_v1/QH1_SF3D_COHORT.json

Do not expand this cohort before the first alternate endpoint is adjudicated.

## Upstream source pin

Official code repository:

    https://github.com/Stability-AI/stable-fast-3d

Pinned source revision for QH1:

    ff21fc491b4dc5314bf6734c7c0dabd86b5f5bb2

At package preparation time on 2026-09-25, this revision was identical to official main.

The preflight reads only small static files at this immutable revision (README, requirements, run.py, LICENSE, sf3d/utils.py) and verifies the expected CPU/Windows/GLB contract. No SF3D source code is executed.

## Model/checkpoint provenance

Official model repository:

    stabilityai/stable-fast-3d
    https://huggingface.co/stabilityai/stable-fast-3d

The model is gated. Access requires accepting the Stability AI terms on Hugging Face and authenticating with read access.

The preflight must resolve main to an immutable Hugging Face revision SHA and verify that the resolved revision contains:

    config.yaml
    model.safetensors

The public repository listing reports model.safetensors at approximately 4.02 GB.

The immutable Hugging Face revision discovered during the local authenticated preflight becomes the QH1 checkpoint provenance pin. The preflight does not download the full checkpoint.

## License suitability

The pinned source carries the Stability AI Community License Agreement (last updated 2024-07-05).

For the current QH1 local research/evaluation smoke, the license is suitable subject to its terms.

Important product constraints from the license:

- research and non-commercial use is permitted under the Community License;
- limited commercial use is permitted subject to the license terms;
- commercial users must register with Stability AI;
- if annual revenue exceeds USD 1,000,000, commercial use requires an enterprise license;
- redistribution/product use carries attribution and notice requirements, including the license's "Powered by Stability AI" requirement;
- this is a community/source-available license, not an unrestricted permissive OSS license.

Therefore the preflight records license suitability as CONDITIONAL_PASS_FOR_CURRENT_RESEARCH_EVALUATION, not as an unconditional open-source clearance. Product integration later must preserve the applicable license obligations.

## Windows and CPU feasibility

Official upstream documentation states:

- Python >= 3.8;
- Windows support is experimental;
- Windows requires Visual Studio 2022;
- CPU backend is available;
- setting SF3D_USE_CPU=1 forces CPU selection;
- run.py can also be invoked with --device cpu.

At the pinned revision, sf3d/utils.py implements the CPU selection path. texture_baker and uv_unwrapper both have PyTorch C++ CPU-extension paths. Windows build remains experimental, so successful compilation/install is intentionally deferred until this preflight passes.

The preflight therefore requires a visible Visual Studio 2022 C++ toolchain before PASS, but does not compile the extensions.

## Dependency contract

Pinned requirements.txt at the official source revision contains:

    einops==0.7.0
    jaxtyping==0.2.31
    omegaconf==2.3.0
    transformers==4.42.3
    open_clip_torch==2.24.0
    trimesh==4.4.1
    numpy==1.26.4
    huggingface-hub==0.23.4
    rembg[gpu]==2.0.57; sys_platform != 'darwin'
    rembg==2.0.57; sys_platform == 'darwin'
    pynanoinstantmeshes==0.0.3
    gpytoolbox==0.2.0
    ./texture_baker/
    ./uv_unwrapper/

PyTorch is intentionally not version-pinned by upstream requirements.txt; upstream instructs users to install a platform-appropriate PyTorch first. QH1 remains CPU-first. The later environment-setup step must pin the actually installed Python/PyTorch versions before smoke execution.

No package is installed by this preflight.

## Resource working budget

Upstream states the default GPU path uses about 6 GB VRAM for one image. Upstream does not publish a Windows CPU RAM requirement.

For this preflight only, use conservative project planning values:

- model artifact: ~4.02 GB;
- free disk working budget: >= 12 GB on the target drive;
- physical RAM working floor: >= 16 GB, with 32 GB preferred.

The RAM/disk values above are project planning estimates, not upstream guarantees.

## Input contract

Official run.py accepts one or more image paths (or a folder) and handles PNG/JPG/JPEG. The upstream preprocessing removes the background when needed and resizes the foreground. The model card describes 512x512 input conditioning.

QH1 does not change the six source cases in this preflight. The script verifies that every exact source path exists and records SHA256, file size, and extension. It does not transform the images.

The later six-case smoke must lock the exact preprocessing choice before generation so that the endpoint comparison remains interpretable.

## Output / GLB contract

Pinned upstream run.py exports a GLB named:

    output/<index>/mesh.glb

through trimesh mesh export with normals included.

The preflight statically verifies that the pinned run.py still contains the GLB export contract. It does not create a GLB.

## Runtime isolation

Reserved SF3D root:

    D:\I2A\product_ns_v1\sf3d\
        repo\
        venv\
        models\

Preserve and do not modify:

    D:\I2A\r1-xpu\
    D:\I2A\product_ns_v1\bgremove\
    D:\I2A\product_ns_v1\web\

The preflight checks path separation only. It does not create or install a venv.

## PASS rule

QH1_SF3D_PREFLIGHT_PASS requires all blocking checks to pass:

1. current Image2Asset branch is research/product-north-star-v1;
2. Windows host detected;
3. Git available;
4. pinned official source files reachable at the exact commit;
5. pinned source statically exposes CPU and GLB contracts;
6. Visual Studio 2022 C++ build tools detected;
7. a Python >= 3.8 interpreter is discoverable;
8. target runtime path is isolated from preserved environments;
9. target drive has >= 12 GB free;
10. machine has >= 16 GB physical RAM;
11. all six exact inputs exist and SHA256 successfully;
12. Hugging Face token/cache authentication exists;
13. authenticated model metadata resolves an immutable revision;
14. config.yaml is readable at that revision;
15. model.safetensors is listed at that revision;
16. no generation command is executed.

Any failed blocking check yields QH1_SF3D_PREFLIGHT_BLOCKED with exact blockers.

## Execution

From the Image2Asset repository root:

    git pull --ff-only origin research/product-north-star-v1
    & .\ops\windows\product_north_star_v1\qh1_sf3d_preflight.ps1

If Hugging Face access has not yet been granted, accept the model terms on the official model page and authenticate locally. Do not paste a Hugging Face token into chat or commit it to the repository.

The script writes:

    evidence/product_north_star_v1/qh1_sf3d_preflight.json

That JSON is the only preflight evidence artifact needed for adjudication.

## Hard stop

After the script prints PASS or BLOCKED, stop. Do not install SF3D, do not download the full checkpoint, and do not run any of the six cases until the preflight result is reviewed.
