from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

SUPPORTED_SUFFIXES = {".png", ".jpg", ".jpeg"}
TERMINAL = {"SUCCESS", "FAILED"}


def atomic_json(path: Path, data: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def progress_from_line(line: str) -> tuple[str | None, str | None]:
    text = line.strip()
    if not text:
        return None, None
    if text.startswith("INPUT PREPARED"):
        return "GENERATING_3D", "Input prepared; generating 3D asset."
    if text.startswith("INPUT PREP MODE"):
        mode = text.split(":", 1)[-1].strip()
        return "GENERATING_3D", f"Input preparation: {mode}."
    if text.startswith("RAW GLB"):
        return "SMART_MESH", "Raw GLB ready; validating and applying Smart Mesh."
    if text.startswith("DECISION"):
        decision = text.split(":", 1)[-1].strip()
        return "FINALIZING", f"Selection complete: {decision}."
    if text.startswith("FINAL GLB"):
        return "FINALIZING", "Final GLB ready; packaging result."
    return None, None


def safe_suffix(filename: str) -> str:
    suffix = Path(filename or "").suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError("Supported uploads: PNG, JPG, JPEG")
    return suffix


def is_under(path: Path, root: Path) -> bool:
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except ValueError:
        return False


class JobManager:
    def __init__(
        self,
        repo_root: Path,
        jobs_root: Path,
        *,
        powershell: str = "powershell.exe",
        launcher: Path | None = None,
    ) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.jobs_root = Path(jobs_root).resolve()
        self.jobs_root.mkdir(parents=True, exist_ok=True)
        self.powershell = powershell
        self.launcher = (
            Path(launcher).resolve()
            if launcher is not None
            else self.repo_root / "ops/windows/product_north_star_v1/run_fresh_product_entrypoint.ps1"
        )
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="i2a-product-job")

    def _job_root(self, job_id: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{16}", job_id):
            raise KeyError(job_id)
        return self.jobs_root / job_id

    def _status_path(self, job_id: str) -> Path:
        return self._job_root(job_id) / "job_status.json"

    def create_job(self, filename: str, content: bytes) -> dict[str, Any]:
        suffix = safe_suffix(filename)
        if not content:
            raise ValueError("Upload is empty")
        job_id = uuid.uuid4().hex[:16]
        root = self._job_root(job_id)
        input_dir = root / "input"
        output_dir = root / "output"
        input_dir.mkdir(parents=True, exist_ok=False)
        output_dir.mkdir(parents=True, exist_ok=True)
        source = input_dir / f"source{suffix}"
        source.write_bytes(content)
        now = time.time()
        status = {
            "job_id": job_id,
            "status": "QUEUED",
            "stage": "QUEUED",
            "message": "Queued for local Image2Asset processing.",
            "original_filename": Path(filename).name,
            "source_path": str(source),
            "output_root": str(output_dir),
            "created_unix": now,
            "updated_unix": now,
            "log_tail": [],
        }
        atomic_json(self._status_path(job_id), status)
        self._executor.submit(self._run_job, job_id)
        return status

    def get_job(self, job_id: str) -> dict[str, Any]:
        path = self._status_path(job_id)
        if not path.is_file():
            raise KeyError(job_id)
        return json.loads(path.read_text(encoding="utf-8"))

    def _update(self, job_id: str, **changes: Any) -> dict[str, Any]:
        with self._lock:
            current = self.get_job(job_id)
            current.update(changes)
            current["updated_unix"] = time.time()
            atomic_json(self._status_path(job_id), current)
            return current

    def _append_log(self, job_id: str, line: str) -> None:
        clean = line.rstrip()
        if not clean:
            return
        with self._lock:
            current = self.get_job(job_id)
            tail = list(current.get("log_tail") or [])
            tail.append(clean)
            current["log_tail"] = tail[-80:]
            stage, message = progress_from_line(clean)
            if stage:
                current["stage"] = stage
            if message:
                current["message"] = message
            current["updated_unix"] = time.time()
            atomic_json(self._status_path(job_id), current)

    def _run_job(self, job_id: str) -> None:
        job = self.get_job(job_id)
        root = self._job_root(job_id)
        input_dir = root / "input"
        output_dir = root / "output"
        log_path = root / "pipeline.log"
        self._update(
            job_id,
            status="RUNNING",
            stage="STARTING",
            message="Starting local product pipeline.",
            started_unix=time.time(),
        )
        cmd = [
            self.powershell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(self.launcher),
            "-InputDir",
            str(input_dir),
            "-OutputRoot",
            str(output_dir),
            "-SkipSelfTest",
        ]
        try:
            with log_path.open("w", encoding="utf-8", newline="\n") as log:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(self.repo_root),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                )
                assert proc.stdout is not None
                for line in proc.stdout:
                    log.write(line)
                    log.flush()
                    self._append_log(job_id, line)
                rc = proc.wait()
            if rc != 0:
                raise RuntimeError(f"product pipeline exited with code {rc}")

            summary_path = output_dir / "product_entrypoint_summary.json"
            if not summary_path.is_file():
                raise RuntimeError("product pipeline completed without summary")
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            if summary.get("status") != "COMPLETE" or int(summary.get("success_cases", 0)) != 1:
                raise RuntimeError(f"unexpected product summary status: {summary.get('status')}")
            cases = summary.get("cases") or []
            if len(cases) != 1 or cases[0].get("status") != "SUCCESS":
                raise RuntimeError("product summary does not contain exactly one successful case")
            case = cases[0]
            final_path = Path(case["final_asset"]["path"]).resolve()
            prepared_path = Path(case["source"]["prepared_path"]).resolve()
            previews = [Path(p).resolve() for p in case.get("preview_paths") or []]
            for path in [final_path, prepared_path, *previews]:
                if not path.is_file() or not is_under(path, output_dir):
                    raise RuntimeError(f"result artifact outside job output or missing: {path}")
            self._update(
                job_id,
                status="SUCCESS",
                stage="SUCCESS",
                message="3D asset ready.",
                finished_unix=time.time(),
                summary_path=str(summary_path.resolve()),
                final_glb=str(final_path),
                prepared_rgba=str(prepared_path),
                preview_paths=[str(p) for p in previews],
                decision=case.get("decision", {}).get("decision"),
                selected=case.get("selected"),
                background_removal_applied=bool(case.get("source", {}).get("background_removal_applied")),
            )
        except Exception as exc:
            self._update(
                job_id,
                status="FAILED",
                stage="FAILED",
                message=str(exc),
                error_type=type(exc).__name__,
                error=str(exc),
                finished_unix=time.time(),
            )

    def result_paths(self, job_id: str) -> dict[str, Any]:
        job = self.get_job(job_id)
        if job.get("status") != "SUCCESS":
            raise RuntimeError("job is not complete")
        final_glb = Path(job["final_glb"]).resolve()
        prepared = Path(job["prepared_rgba"]).resolve()
        previews = [Path(p).resolve() for p in job.get("preview_paths") or []]
        output_root = Path(job["output_root"]).resolve()
        for path in [final_glb, prepared, *previews]:
            if not path.is_file() or not is_under(path, output_root):
                raise RuntimeError(f"job artifact unavailable: {path}")
        return {
            "final_glb": final_glb,
            "prepared_rgba": prepared,
            "preview_paths": previews,
            "decision": job.get("decision"),
            "selected": job.get("selected"),
            "background_removal_applied": job.get("background_removal_applied"),
        }