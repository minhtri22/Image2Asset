# R2.4-B — Verified local DINO snapshot

Purpose: bypass workstation network transport failures without changing the frozen `PO-DINO-MVC-v1` encoder.

Canonical identity:

```text
model_id  facebook/dino-vitb16
revision  f010b0593df30cda23c40c5fb62811f21e53f5ec
```

Required local directory contents:

```text
<model-dir>/
  config.json
  pytorch_model.bin
```

Required weights SHA256:

```text
a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
```

Runtime behavior:

- `-DinoModelDir` and `-AllowDownload` are mutually exclusive.
- local `config.json` must match the frozen ViT-B/16 architecture fields.
- local `pytorch_model.bin` must match the exact SHA256 above.
- preflight verifies the snapshot before Blender.
- scorer verifies the snapshot again immediately before `AutoModel.from_pretrained(..., local_files_only=True)`.
- provenance keeps canonical model ID/revision and records the local verified load mode and weights SHA.
- no label, GT metric, holdout information, view set, preprocessing, patch threshold, or score definition changes.

Workstation invocation:

```powershell
.\RUN_R2_4_B_WINDOWS.ps1 `
  -DatasetRoot "D:\I2A\r2-ycb" `
  -CalibrationZip $cal `
  -ReplayZip $rep `
  -DinoModelDir $Dino
```

Do not add `-AllowDownload` when `-DinoModelDir` is supplied.


## Recovery after completed Blender render

If Blender already completed all 120 × 26 views but a previous relative-path bug caused the verifier to look elsewhere, reuse the completed frozen renders instead of rendering again:

```powershell
.\RUN_R2_4_B_WINDOWS.ps1 `
  -DatasetRoot "D:\I2A\r2-ycb" `
  -CalibrationZip $cal `
  -ReplayZip $rep `
  -DinoModelDir $Dino `
  -ExistingRendersDir "C:\r2_4_b_results\renders"
```

With `-ExistingRendersDir`:

- Blender is skipped;
- existing render files are not deleted;
- the runner requires exactly the frozen 3120 PNGs before scoring;
- score/evaluation outputs are reset independently;
- all paths are normalized to absolute paths before cross-process use.
