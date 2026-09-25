# Product NS v1 — W1 Interactive Local Viewer Shell

Date: 2026-09-25

Status: IMPLEMENTED / WORKSTATION UAT PENDING

Level: L0/L1 product hardening. No scientific claim.

## Goal

Make the already-working local product path feel like an actual product:

    upload image
      -> queued local processing
      -> A-lite -> TripoSR -> Smart Mesh -> E-lite
      -> interactive GLB viewer
      -> preview prepared foreground / neutral views
      -> download GLB

## Scope

Included:

- one-image PNG/JPG/JPEG upload;
- local FastAPI shell bound to 127.0.0.1;
- one-job-at-a-time execution queue for the shared local GPU path;
- reuse of the existing PowerShell product entrypoint without reimplementing the pipeline;
- coarse progress/status log;
- interactive GLB rotation/zoom/turntable;
- prepared-foreground display;
- three neutral previews;
- GLB download.

Deferred:

- authentication;
- multi-user scheduling;
- database;
- cloud deployment;
- advanced queue persistence/recovery;
- turntable video/GIF;
- generator changes;
- research/quality-gate changes.

## Runtime isolation

Web runtime:

    D:\I2A\product_ns_v1\web\venv

Pinned development dependencies:

- FastAPI 0.141.1
- Uvicorn 0.54.0
- python-multipart 0.0.32
- model-viewer 4.3.1 browser bundle, downloaded once and served locally

The web runtime never loads TripoSR. It invokes the existing product launcher, which retains the existing TripoSR/XPU and A-lite runtimes.

## Acceptance

W1 product UAT passes when at least one real image can:

1. upload through the browser;
2. transition QUEUED -> RUNNING -> SUCCESS;
3. complete the existing product pipeline;
4. display final GLB in the interactive viewer;
5. rotate and zoom with user input;
6. show prepared foreground and preview images;
7. download the exact final GLB.

A second smoke with the opposite input mode (opaque vs already-transparent) is useful but non-blocking for W1.

No holdout or scientific benchmark is required.
