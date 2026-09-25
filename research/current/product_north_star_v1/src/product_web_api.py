from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from product_web_runner import JobManager

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
STATIC_ROOT = REPO_ROOT / "product_ui/static"
JOBS_ROOT = Path(os.environ.get("I2A_PRODUCT_WEB_JOBS", r"D:\I2A\product_ns_v1\web_jobs")).resolve()
MAX_UPLOAD_BYTES = 25 * 1024 * 1024

app = FastAPI(title="Image2Asset Product MVP", version="0.1")
manager = JobManager(REPO_ROOT, JOBS_ROOT)

app.mount("/static", StaticFiles(directory=str(STATIC_ROOT)), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_ROOT / "index.html", media_type="text/html")


@app.get("/api/health")
def health():
    return {
        "status": "OK",
        "jobs_root": str(JOBS_ROOT),
        "pipeline": "A-lite -> TripoSR -> Smart Mesh -> E-lite",
    }


@app.post("/api/jobs", status_code=202)
async def create_job(file: UploadFile = File(...)):
    filename = file.filename or "upload"
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds 25 MB upload limit")
    try:
        job = manager.create_job(filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return public_job(job)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    try:
        return public_job(manager.get_job(job_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Job not found") from exc


@app.get("/api/jobs/{job_id}/result")
def get_result(job_id: str):
    try:
        paths = manager.result_paths(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Job not found") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "job_id": job_id,
        "decision": paths["decision"],
        "selected": paths["selected"],
        "background_removal_applied": paths["background_removal_applied"],
        "asset_url": f"/api/jobs/{job_id}/asset.glb",
        "download_url": f"/api/jobs/{job_id}/download",
        "prepared_url": f"/api/jobs/{job_id}/prepared.png",
        "preview_urls": [
            f"/api/jobs/{job_id}/preview/{i}" for i in range(len(paths["preview_paths"]))
        ],
    }


@app.get("/api/jobs/{job_id}/asset.glb")
def asset(job_id: str):
    paths = result_or_http(job_id)
    return FileResponse(paths["final_glb"], media_type="model/gltf-binary")


@app.get("/api/jobs/{job_id}/download")
def download(job_id: str):
    paths = result_or_http(job_id)
    return FileResponse(
        paths["final_glb"],
        media_type="model/gltf-binary",
        filename=f"image2asset_{job_id}.glb",
    )


@app.get("/api/jobs/{job_id}/prepared.png")
def prepared(job_id: str):
    paths = result_or_http(job_id)
    return FileResponse(paths["prepared_rgba"], media_type="image/png")


@app.get("/api/jobs/{job_id}/preview/{index}")
def preview(job_id: str, index: int):
    paths = result_or_http(job_id)
    previews = paths["preview_paths"]
    if index < 0 or index >= len(previews):
        raise HTTPException(status_code=404, detail="Preview not found")
    return FileResponse(previews[index], media_type="image/png")


def result_or_http(job_id: str):
    try:
        return manager.result_paths(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Job not found") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def public_job(job: dict):
    return {
        "job_id": job.get("job_id"),
        "status": job.get("status"),
        "stage": job.get("stage"),
        "message": job.get("message"),
        "original_filename": job.get("original_filename"),
        "created_unix": job.get("created_unix"),
        "started_unix": job.get("started_unix"),
        "finished_unix": job.get("finished_unix"),
        "decision": job.get("decision"),
        "selected": job.get("selected"),
        "background_removal_applied": job.get("background_removal_applied"),
        "log_tail": (job.get("log_tail") or [])[-12:],
    }
