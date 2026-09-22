# R2.10-D3-A3-M2 — Reconstruction Specification

Date: 2026-09-22

Status: **FROZEN SPECIFICATION / ZERO-RECONSTRUCTION PREFLIGHT ONLY**

## Question

Can the exact100 independently verified M1 RGBA inputs be reconstructed through the exact historical TripoSR pipeline already qualified by D0.1/D1, without any model, checkpoint, runtime, preprocessing, device, or parameter change?

This is exact reuse, not a new reconstruction method and not a rescue/tuning study.

## Input lock

M1 is formally closed PASS.

```text
case_count = 100
materialization_manifest_sha256 = 78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a
output_hash_inventory_sha256 = 69fccdec1f8d3864c40907d0d61d09730543936df4ffd168e85762270eb154ff
```

All 100 input PNG names and SHA-256 values are embedded in the M2 contract. No substitution or post-view filtering is allowed.

## Historical pipeline lock

Exact reuse:

```text
TripoSR commit = 4feebafc0d09fb7006deec09d25a978b03e793de
checkpoint SHA-256 = 429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee
Python = 3.12.10
Torch = 2.13.0+xpu
device = Intel(R) Arc(TM) 140V GPU (16GB)
MC resolution = 256
chunk size = 4096
foreground ratio = 0.85
timeout = 1200 s/case
concurrency = 1
offline model mode = true
```

Historical preprocessing remains:

```text
verified RGBA
  -> alpha bounding-box
  -> fit foreground longest side to 0.85
  -> composite on RGB(128,128,128)
  -> pinned TripoSR --no-remove-bg
```

Historical adapter remains:

```text
ProcessReconstructionAdapter([worker_python, triposr_worker.py], timeout_s=1200)
```

No Blender, scoring, labels, GT utility, thresholding, or holdout access is part of M2 reconstruction.

## Current gate

Only a zero-reconstruction workstation preflight is authorized.

The preflight must verify exact100 PNG hashes, local M1 result/manifest/marker hashes, historical package/runtime/checkpoint hashes, TripoSR Git identity, Python/Torch/XPU identity, disk floor, and that reconstruction authorization is still false.

A preflight PASS is necessary but not sufficient for reconstruction. Reconstruction requires a later separate authorization.

`holdout100 = SEALED`.
