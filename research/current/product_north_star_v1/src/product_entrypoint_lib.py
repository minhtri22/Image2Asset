from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from PIL import Image

EXPECTED_TRIPOSR_COMMIT = "4feebafc0d09fb7006deec09d25a978b03e793de"
EXPECTED_CKPT_SHA = "429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"
EXPECTED_WORKER_SHA = "6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810"
EXPECTED_HIST_RUNNER_SHA = "c95fb2ab87ce24505d4512e3ec9029d1acef6ec9e5a078e65a1b20695e0f2bb4"
DEFAULT_BACKGROUND_MODEL = "birefnet-general-lite"
SUPPORTED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def safe_stem(path: Path) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(path).stem).strip("._-")
    return stem or "input"


def _rgba_stats(path: Path) -> dict[str, Any]:
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        alpha = rgba.getchannel("A")
        lo, hi = alpha.getextrema()
        bbox = alpha.getbbox()
        width, height = rgba.size
        nonzero = sum(1 for value in alpha.getdata() if value > 0)
    return {
        "width": int(width),
        "height": int(height),
        "alpha_min": int(lo),
        "alpha_max": int(hi),
        "foreground_bbox": [int(x) for x in bbox] if bbox else None,
        "foreground_fraction_nonzero": float(nonzero / max(width * height, 1)),
    }


def _run_background_worker(
    source: Path,
    dest: Path,
    background_python: Path,
    background_worker: Path,
    background_model: str,
    background_model_home: Path | None,
) -> dict[str, Any]:
    python = Path(background_python).resolve()
    worker = Path(background_worker).resolve()
    require(
        python.is_file(),
        "opaque/JPEG input needs the A-lite background-removal runtime. "
        f"Missing: {python}. Run ops/windows/product_north_star_v1/setup_background_removal.ps1 first.",
    )
    require(worker.is_file(), f"background-removal worker missing: {worker}")
    env = os.environ.copy()
    if background_model_home is not None:
        model_home = Path(background_model_home).resolve()
        model_home.mkdir(parents=True, exist_ok=True)
        env["U2NET_HOME"] = str(model_home)
    dest.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            str(python),
            str(worker),
            "--input", str(source),
            "--output", str(dest),
            "--model", background_model,
        ],
        capture_output=True,
        text=True,
        env=env,
        timeout=600,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "background removal failed "
            f"(rc={proc.returncode}): {(proc.stderr or proc.stdout).strip()}"
        )
    require(dest.is_file(), f"background worker did not produce output: {dest}")
    metadata: dict[str, Any] = {}
    for line in reversed((proc.stdout or "").splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            metadata = json.loads(line)
            break
        except json.JSONDecodeError:
            continue
    return metadata


def prepare_rgba_input(
    source: Path,
    dest: Path,
    *,
    background_python: Path | None = None,
    background_worker: Path | None = None,
    background_model: str = DEFAULT_BACKGROUND_MODEL,
    background_model_home: Path | None = None,
) -> dict[str, Any]:
    source = Path(source).resolve()
    dest = Path(dest).resolve()
    require(source.is_file(), f"input missing: {source}")
    require(
        source.suffix.lower() in SUPPORTED_IMAGE_SUFFIXES,
        "MVP product entrypoint supports PNG/JPG/JPEG input",
    )

    with Image.open(source) as im:
        source_mode = im.mode
        source_format = im.format
        rgba = im.convert("RGBA")
        alpha = rgba.getchannel("A")
        lo, hi = alpha.getextrema()
        meaningful_alpha = hi > 0 and lo < 255
        if meaningful_alpha:
            dest.parent.mkdir(parents=True, exist_ok=True)
            rgba.save(dest, format="PNG")

    removal_meta: dict[str, Any] = {}
    if not meaningful_alpha:
        require(
            background_python is not None and background_worker is not None,
            "opaque/JPEG input needs A-lite background removal. "
            "Run ops/windows/product_north_star_v1/setup_background_removal.ps1 "
            "and pass the configured background runtime.",
        )
        removal_meta = _run_background_worker(
            source,
            dest,
            Path(background_python),
            Path(background_worker),
            background_model,
            background_model_home,
        )

    stats = _rgba_stats(dest)
    require(stats["alpha_max"] > 0, f"prepared foreground alpha is empty: {dest}")
    require(stats["alpha_min"] < 255, f"prepared image still has no transparent background: {dest}")
    require(stats["foreground_bbox"] is not None, f"cannot resolve foreground bbox: {dest}")
    require(
        0.005 <= stats["foreground_fraction_nonzero"] <= 0.995,
        "prepared foreground coverage is implausible; inspect the cutout before 3D generation",
    )

    return {
        "source_path": str(source),
        "source_sha256": sha256_file(source),
        "source_mode": source_mode,
        "source_format": source_format,
        "prepared_path": str(dest),
        "prepared_sha256": sha256_file(dest),
        "background_removal_applied": not meaningful_alpha,
        "background_model": background_model if not meaningful_alpha else None,
        "background_worker_metadata": removal_meta if not meaningful_alpha else None,
        **stats,
    }


def configure_triposr_env(runtime_root: Path, models_root: Path) -> None:
    runtime_root = Path(runtime_root).resolve()
    models_root = Path(models_root).resolve()
    os.environ["I2A_TRIPOSR_REPO"] = str(runtime_root / "TripoSR")
    os.environ["I2A_TRIPOSR_REPO_COMMIT"] = EXPECTED_TRIPOSR_COMMIT
    os.environ["I2A_TRIPOSR_MODEL_PATH"] = str(models_root / "triposr-model")
    os.environ["I2A_TRIPOSR_MODEL_SHA256"] = EXPECTED_CKPT_SHA
    os.environ["I2A_TRIPOSR_DEVICE"] = "xpu"
    os.environ["I2A_TRIPOSR_MC_RESOLUTION"] = "256"
    os.environ["I2A_TRIPOSR_CHUNK_SIZE"] = "4096"
    os.environ["I2A_TRIPOSR_FOREGROUND_RATIO"] = "0.85"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"


def qualify_local_triposr(historical_root: Path, runtime_root: Path, models_root: Path) -> dict[str, Any]:
    historical_root = Path(historical_root).resolve()
    runtime_root = Path(runtime_root).resolve()
    models_root = Path(models_root).resolve()
    worker = historical_root / "r1/workers/triposr_worker.py"
    hist_runner = historical_root / "r2/scripts/run_real_staging.py"
    triposr_repo = runtime_root / "TripoSR"
    checkpoint = models_root / "triposr-model/model.ckpt"
    python = runtime_root / "venv/Scripts/python.exe"
    for p, label in (
        (worker, "TripoSR worker"),
        (hist_runner, "historical staging runner"),
        (triposr_repo, "TripoSR repo"),
        (checkpoint, "TripoSR checkpoint"),
        (python, "TripoSR Python"),
    ):
        require(p.exists(), f"{label} missing: {p}")
    require(sha256_file(worker) == EXPECTED_WORKER_SHA, "historical TripoSR worker SHA drift")
    require(sha256_file(hist_runner) == EXPECTED_HIST_RUNNER_SHA, "historical staging runner SHA drift")
    require(sha256_file(checkpoint) == EXPECTED_CKPT_SHA, "TripoSR checkpoint SHA drift")
    head = subprocess.run(
        ["git", "-C", str(triposr_repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True, timeout=20,
    ).stdout.strip().lower()
    require(head == EXPECTED_TRIPOSR_COMMIT, f"TripoSR HEAD drift: {head}")
    probe_code = (
        "import json,platform,torch;"
        "x=bool(hasattr(torch,'xpu') and torch.xpu.is_available());"
        "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,"
        "'xpu':x,'count':torch.xpu.device_count() if x else 0,"
        "'name':torch.xpu.get_device_name(0) if x else None}))"
    )
    probe = json.loads(subprocess.run(
        [str(python), "-c", probe_code],
        capture_output=True, text=True, check=True, timeout=60,
    ).stdout.strip())
    require(probe.get("xpu") is True and int(probe.get("count", 0)) >= 1, "Intel XPU unavailable")
    return {
        "historical_root": str(historical_root),
        "runtime_root": str(runtime_root),
        "models_root": str(models_root),
        "worker": str(worker),
        "worker_sha256": EXPECTED_WORKER_SHA,
        "historical_runner": str(hist_runner),
        "historical_runner_sha256": EXPECTED_HIST_RUNNER_SHA,
        "triposr_repo": str(triposr_repo),
        "triposr_commit": head,
        "checkpoint": str(checkpoint),
        "checkpoint_sha256": EXPECTED_CKPT_SHA,
        "python": str(python),
        "runtime_probe": probe,
    }


def load_historical_execution(historical_root: Path):
    historical_root = Path(historical_root).resolve()
    src = historical_root / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    runner = historical_root / "r2/scripts/run_real_staging.py"
    spec = importlib.util.spec_from_file_location("i2a_product_entrypoint_hist", runner)
    require(spec is not None and spec.loader is not None, f"cannot import historical runner: {runner}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    require(hasattr(mod, "ProcessReconstructionAdapter"), "ProcessReconstructionAdapter missing")
    require(hasattr(mod, "registry"), "historical registry missing")
    return mod


def _valid_raw_resume(manifest_path: Path, input_sha: str) -> dict[str, Any] | None:
    if not manifest_path.is_file():
        return None
    try:
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        if m.get("status") != "SUCCESS" or m.get("input_sha256") != input_sha:
            return None
        if m.get("triposr_commit") != EXPECTED_TRIPOSR_COMMIT or m.get("checkpoint_sha256") != EXPECTED_CKPT_SHA:
            return None
        art = Path(m["artifact_path"])
        if not art.is_file() or sha256_file(art) != m.get("artifact_sha256"):
            return None
        return m
    except Exception:
        return None


def generate_raw_glb(prepared_path: Path, prepared_sha: str, case_id: str, case_root: Path,
                     historical_root: Path, runtime_root: Path, models_root: Path) -> dict[str, Any]:
    case_root = Path(case_root)
    raw_root = case_root / "raw"
    manifest_path = raw_root / "generation_manifest.json"
    resumed = _valid_raw_resume(manifest_path, prepared_sha)
    if resumed is not None:
        resumed = dict(resumed)
        resumed["resume"] = True
        return resumed
    configure_triposr_env(runtime_root, models_root)
    hist = load_historical_execution(historical_root)
    worker_python = Path(runtime_root).resolve() / "venv/Scripts/python.exe"
    worker = Path(historical_root).resolve() / "r1/workers/triposr_worker.py"
    recon = hist.ProcessReconstructionAdapter(
        [str(worker_python.resolve()), str(worker.resolve())], timeout_s=1200
    )
    registry = hist.registry(EXPECTED_CKPT_SHA)
    reconstruction_dir = raw_root / "reconstruction"
    if reconstruction_dir.exists():
        shutil.rmtree(reconstruction_dir)
    reconstruction_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    result = recon.reconstruct(
        {
            "normalized_path": str(Path(prepared_path).resolve()),
            "normalized_uri": f"product://{case_id}",
            "input_sha256": prepared_sha,
        },
        registry,
        reconstruction_dir,
    )
    artifact = Path(result.artifact_path).resolve()
    require(artifact.is_file(), f"TripoSR artifact missing: {artifact}")
    artifact_sha = sha256_file(artifact)
    manifest = {
        "status": "SUCCESS",
        "resume": False,
        "case_id": case_id,
        "input_path": str(Path(prepared_path).resolve()),
        "input_sha256": prepared_sha,
        "artifact_path": str(artifact),
        "artifact_sha256": artifact_sha,
        "artifact_bytes": artifact.stat().st_size,
        "adapter_runtime_ms": getattr(result, "runtime_ms", None),
        "worker_seed": getattr(result, "seed", None),
        "worker_warnings": list(getattr(result, "warnings", []) or []),
        "elapsed_seconds": time.time() - started,
        "triposr_commit": EXPECTED_TRIPOSR_COMMIT,
        "checkpoint_sha256": EXPECTED_CKPT_SHA,
        "device": "xpu",
        "mc_resolution": 256,
        "chunk_size": 4096,
        "foreground_ratio": 0.85,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest