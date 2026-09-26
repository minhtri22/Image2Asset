# Product NS v1 — QH1 Stable Fast 3D CPU Quality Smoke

Date: 2026-09-25  
Status: STATIC PACKAGE REVIEW PASS / EXECUTION AUTHORIZED  
Scope: QH1 exact-six only

## Question

Does Stable Fast 3D (SF3D) on local CPU visibly improve the exact QH1 failing core cases versus the reuse-only TripoSR incumbent while preserving the two controls?

This is a product-quality endpoint comparison, not a new training program and not a reopening of the closed TripoSR research plane.

## Preflight basis

Canonical preflight result:

    evidence/product_north_star_v1/qh1_sf3d_preflight_result.json

Result:

    QH1_SF3D_PREFLIGHT_PASS
    24/24 blocking checks passed
    0 blockers
    zero_generation = true

Locked source:

    Stability-AI/stable-fast-3d
    ff21fc491b4dc5314bf6734c7c0dabd86b5f5bb2

Locked model:

    stabilityai/stable-fast-3d
    f0c9a8ffd62cb1bbc8a7a53c9f87a0be1b6be778

## Exact cohort

Only these six cases may run:

1. E01 Windex bottle — failing core / GLOBAL_SHAPE
2. E03 Fork — failing core / THIN_STRUCTURE
3. E04 Padlock — failing core / HOLE_CAVITY
4. E07 Chain — failing core / LINKED_THIN_STRUCTURE
5. E05 Adjustable Wrench — control / USABLE_WITH_MINOR_DEFECTS
6. E02 Foam Brick — control / USABLE

Incumbent final GLBs and previews are reuse-only. TripoSR must not be regenerated.

## Comparison plane

The comparison is endpoint-level product quality.

SF3D receives each exact source file and uses the preprocessing frozen in the pinned upstream implementation:

    remove_background(...)
    resize_foreground(..., foreground_ratio=0.85)

The resulting prepared input.png is retained as evidence.

This deliberately evaluates "would switching the generator endpoint improve the product?" rather than trying to isolate one internal neural component.

The candidate arm does NOT run:

- A-lite external preprocessing before SF3D;
- Smart Mesh;
- E-lite selection;
- XPU adaptation;
- any learned routing.

The incumbent arm is the already-reviewed Product Usability Envelope output.

## Runtime lock

CPU only:

    SF3D_USE_CPU=1
    device=cpu

Target isolated runtime:

    D:\I2A\product_ns_v1\sf3d\

Target smoke output:

    D:\I2A\product_ns_v1\qh1_sf3d_cpu_smoke\

Python target: 3.12.

PyTorch target: 2.4.0 CPU build with torchvision 0.19.0, selected because it is contemporaneous with the pinned upstream README and supports the Windows CPU path.

Acquisition policy is transport-resilient but runtime-strict:

1. first try the official PyTorch CPU wheel index;
2. if that host is unreachable/reset, retry the exact versions from PyPI's Windows CPython 3.12 wheels;
3. accept the fallback only if runtime qualification proves torch 2.4.0, torchvision 0.19.0, `torch.version.cuda is None`, and `torch.cuda.is_available() is False`.

Therefore a package mirror fallback cannot silently change the CPU runtime contract.

The setup script adapts only the rembg dependency from the upstream non-Darwin GPU extra to the same rembg 2.0.57 CPU package. This avoids introducing an NVIDIA-only ONNX runtime into a CPU smoke while preserving the same rembg version and preprocessing code.

### remesh=none unused-dependency import shim

The pinned SF3D `sf3d/models/mesh.py` imports `gpytoolbox` at module-import time even though QH1 locks `remesh_option=none`. In the pinned call path, `gpytoolbox` is used only by `Mesh.triangle_remesh()`, and `generate_mesh(..., remesh="none")` does not call that method.

The PyPI `gpytoolbox==0.2.0` source distribution fails on this Windows/Python 3.12 environment because the extracted build root lacks the `CMakeLists.txt` present in the official v0.2.0 Git tag. QH1 therefore applies a narrow compatibility shim after verifying the exact upstream `mesh.py` Git blob:

    sf3d/models/mesh.py blob = 6b56cc2f054cbeaa0966c890c31a3839a3f1e206

The shim:

- removes only the top-level `import gpytoolbox`;
- imports `gpytoolbox` inside `Mesh.triangle_remesh()` instead;
- omits `gpytoolbox==0.2.0` from installation for this remesh=none smoke;
- verifies gpytoolbox is absent while `from sf3d.system import SF3D` still succeeds;
- records patched `mesh.py` SHA256 in setup evidence;
- requires the generation launcher to recheck that SHA256 and `remesh_option=none`.

No executed QH1 remesh=none algorithm is changed. If triangle remeshing is selected later, exact gpytoolbox must be installed/built and this exception must be removed.

### Windows CPU extension build shim

The pinned upstream `texture_baker/setup.py` and `uv_unwrapper/setup.py` import PyTorch at setup time. pip's default isolated build environment therefore cannot see the already-pinned torch installation. The same setup files use GCC/Clang CPU flags while the documented Windows path uses Visual Studio/MSVC.

QH1 applies an infrastructure-only Windows shim after verifying the exact upstream Git blobs:

    texture_baker/setup.py blob = d0fbf096096d2e0838a19491859fbb134e249515
    uv_unwrapper/setup.py blob   = 7e2dc686d541760b5c16da0d88251e0392026c19

The shim changes only build mechanics:

- local extensions use `--no-build-isolation --no-deps` so pinned torch is visible;
- CPU build is forced with `USE_CUDA=0`, `USE_METAL=0`, `USE_NATIVE_ARCH=0`;
- Windows uses MSVC `/O2 /openmp` instead of GCC/Clang `-O3 -fopenmp -march=native`;
- C++ kernels and runtime Python algorithms are unchanged;
- patched setup.py SHA256 values and import qualification are recorded in setup evidence.

This is an installation compatibility shim, not a candidate-model or quality intervention.

The native preprocessing dependency is also frozen before generation:

    rembg == 2.0.57
    model = u2net
    expected MD5 = 60024c5c889badc19c04ad937298a77b
    provider = CPUExecutionProvider
    U2NET_HOME = D:\I2A\product_ns_v1\sf3d\models\rembg\u2net

Setup materializes and verifies u2net.onnx. The generation launcher rechecks MD5 and the setup-recorded SHA256 before loading SF3D, so background-removal model download cannot occur implicitly during the exact-six attempt.

### Resumable immutable model acquisition

The setup downloader does not use repository-level `snapshot_download()` for QH1. Network resets were observed during Hub metadata resolution before any checkpoint bytes were transferred.

Instead it downloads exactly:

    /resolve/f0c9a8ffd62cb1bbc8a7a53c9f87a0be1b6be778/config.yaml
    /resolve/f0c9a8ffd62cb1bbc8a7a53c9f87a0be1b6be778/model.safetensors

using authenticated HTTPS with a persistent `.part` file, HTTP Range resume, bounded retry/backoff, and no repository metadata discovery. The checkpoint is accepted only after:

    bytes  = 4024289892
    SHA256 = a3416e1cf654e7d4f5e75f116cec2c3f0a14501a77d30c2f6068bbda178de388

The prior authenticated 64-hex value `3318c1b94770b2793f3d83b11eb4d3110ef9f1e901fd3358084fc9979e529b5c` is retained separately as the Xet/observed ETag identifier; it is not the file-content SHA256. The content SHA256 is `a3416e1cf654e7d4f5e75f116cec2c3f0a14501a77d30c2f6068bbda178de388`. A partial or corrupt checkpoint cannot pass setup. A future true hash mismatch is quarantined rather than deleted.

## Execution shape

The runner loads the locked SF3D model once on CPU, then processes the six cases sequentially with batch_size=1.

Per case it records:

- exact source SHA256;
- preprocessing time;
- inference time;
- GLB export time;
- total case wall time;
- GLB byte size;
- GLB load validation;
- failure text if the case does not complete.

No automatic retry is performed.

## Neutral review materialization

Successful candidate GLBs are rendered through the already-established neutral Blender renderer:

    research/archive/r2_4_b/blender/render_neutral_multiview.py

It produces 26 neutral RGBA views per successful case.

The review ZIP contains the source plus three matched views for each endpoint:

    d+0+0+1
    d+1+0+0
    d+1-1+1

The TripoSR images come from the existing UAT artifacts; the SF3D images come from the new neutral render set.

## Review fields

For each case:

- generation success;
- GLB load/export success;
- SF3D verdict: USABLE / USABLE_WITH_MINOR_DEFECTS / NOT_USABLE;
- dominant defect;
- generation time;
- visual improvement versus incumbent: IMPROVED / NEUTRAL / REGRESSED;
- short notes.

No statistical gate is required.

## Decision rule

Promote SF3D as an alternate endpoint only if there is visible product-quality uplift on the failing core cases without unacceptable regression of the controls.

Otherwise keep TripoSR as incumbent and move to the next justified free/local candidate.

## Hard boundaries

- exact six cases only;
- holdout100 remains SEALED;
- no retraining;
- no QH2 character cases;
- no QH3 routing;
- no QH4 runtime optimization;
- no XPU adaptation before visible CPU quality uplift;
- no paid-cloud dependency;
- no automatic generation retry.

## Authorized commands

Setup is separate from generation:

    & .\ops\windows\product_north_star_v1\qh1_sf3d_cpu_smoke_setup.ps1

After setup PASS:

    & .\ops\windows\product_north_star_v1\qh1_sf3d_cpu_smoke_run.ps1

The second command is the only command authorized to generate SF3D meshes in QH1.
