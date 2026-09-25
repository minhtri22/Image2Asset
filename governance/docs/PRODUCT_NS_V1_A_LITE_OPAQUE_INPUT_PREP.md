# Product NS v1 — A-lite Opaque Input Preparation

Date: 2026-09-25

Status: IMPLEMENTED / WORKSTATION OPAQUE-INPUT SMOKE PENDING

## Product reason

The working C + D + E-lite MVP requires meaningful foreground alpha. Real users commonly provide ordinary JPG/PNG images with backgrounds, and the Ramzer challenge required manual background removal before the product path could run.

A-lite removes that manual prerequisite.

## Product path

    PNG/JPG/JPEG
       |
       +-- meaningful alpha already present -> reuse alpha
       |
       +-- opaque image -> local background-removal adapter
                              |
                              -> transparent RGBA
    -> local TripoSR
    -> transactional Smart Mesh v0.1
    -> E-lite selection
    -> final GLB + previews + manifest

## Default local adapter

Development default:

- rembg 2.0.85 CPU/ONNX runtime
- model: birefnet-general-lite
- isolated environment: D:\I2A\product_ns_v1\bgremove\venv
- isolated model cache: D:\I2A\product_ns_v1\bgremove\models

The adapter is intentionally swappable and is not part of the TripoSR runtime.

The rembg project is MIT-licensed. BiRefNet upstream/model card is MIT-licensed. This records development provenance and is not legal advice.

## Safety boundary

A-lite output must have:

- non-empty alpha;
- some transparent background;
- a non-empty foreground bounding box;
- nonzero-alpha coverage between 0.5% and 99.5%.

Implausible cutouts fail before 3D generation so a background-removal failure is not silently treated as valid reconstruction input.

## Setup

    powershell -NoProfile -ExecutionPolicy Bypass -File .\ops\windows\product_north_star_v1\setup_background_removal.ps1

## Smoke

Use one ordinary opaque JPG/PNG with a single centered object or character.

Then run the existing product entrypoint. Existing transparent PNG inputs bypass A-lite without loading the background-removal runtime.

This is product hardening, not a scientific segmentation benchmark.
