#!/usr/bin/env python
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import socket
import sys
import threading
import time
import traceback
from pathlib import Path


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256_file(path: Path, chunk: int = 16 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def load_lock(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if data.get("stage") != "QH1_HY3D2MINI_ZERO_GENERATION_PREFLIGHT":
        raise RuntimeError("wrong preflight lock")
    return data


def config_value(cfg: dict, *keys):
    cur = cfg
    for key in keys:
        cur = cur[key]
    return cur


def validate_config(cfg: dict, lock: dict) -> list[str]:
    c = lock["config_contract"]
    checks = [
        ("model_target", config_value(cfg, "model", "target"), c["model_target"]),
        ("model_hidden_size", config_value(cfg, "model", "params", "hidden_size"), c["model_hidden_size"]),
        ("model_context_in_dim", config_value(cfg, "model", "params", "context_in_dim"), c["model_context_in_dim"]),
        ("model_num_heads", config_value(cfg, "model", "params", "num_heads"), c["model_num_heads"]),
        ("model_depth", config_value(cfg, "model", "params", "depth"), c["model_depth"]),
        ("model_depth_single_blocks", config_value(cfg, "model", "params", "depth_single_blocks"), c["model_depth_single_blocks"]),
        ("model_guidance_embed", config_value(cfg, "model", "params", "guidance_embed"), c["model_guidance_embed"]),
        ("vae_target", config_value(cfg, "vae", "target"), c["vae_target"]),
        ("vae_num_latents", config_value(cfg, "vae", "params", "num_latents"), c["vae_num_latents"]),
        ("vae_embed_dim", config_value(cfg, "vae", "params", "embed_dim"), c["vae_embed_dim"]),
        ("vae_width", config_value(cfg, "vae", "params", "width"), c["vae_width"]),
        ("vae_num_decoder_layers", config_value(cfg, "vae", "params", "num_decoder_layers"), c["vae_num_decoder_layers"]),
        ("conditioner_target", config_value(cfg, "conditioner", "target"), c["conditioner_target"]),
        ("conditioner_type", config_value(cfg, "conditioner", "params", "main_image_encoder", "type"), c["conditioner_type"]),
        ("conditioner_hidden_size", config_value(cfg, "conditioner", "params", "main_image_encoder", "kwargs", "config", "hidden_size"), c["conditioner_hidden_size"]),
        ("conditioner_num_hidden_layers", config_value(cfg, "conditioner", "params", "main_image_encoder", "kwargs", "config", "num_hidden_layers"), c["conditioner_num_hidden_layers"]),
        ("conditioner_num_attention_heads", config_value(cfg, "conditioner", "params", "main_image_encoder", "kwargs", "config", "num_attention_heads"), c["conditioner_num_attention_heads"]),
        ("conditioner_image_size", config_value(cfg, "conditioner", "params", "main_image_encoder", "kwargs", "config", "image_size"), c["conditioner_image_size"]),
        ("scheduler_target", config_value(cfg, "scheduler", "target"), c["scheduler_target"]),
        ("image_processor_size", config_value(cfg, "image_processor", "params", "size"), c["image_processor_size"]),
        ("pipeline_target", config_value(cfg, "pipeline", "target"), c["pipeline_target"]),
    ]
    bad = [f"{name}: {actual!r} != {expected!r}" for name, actual, expected in checks if actual != expected]
    return bad


def mode_operator(args) -> int:
    out = Path(args.output)
    result = {
        "schema_version": 1,
        "stage": "QH1_HY3D2MINI_PREFLIGHT_OPERATOR_QUAL",
        "verdict": "FAIL",
        "device": "cpu",
        "canonical_dtype": "float32",
        "exact_six_generation_attempted": False,
        "quality_generation_attempted": False,
    }
    try:
        source = Path(args.source_repo).resolve()
        sys.path.insert(0, str(source))

        import cv2
        import diffusers
        import einops
        import numpy as np
        import omegaconf
        import PIL
        import psutil
        import pymeshlab
        import safetensors
        import skimage
        import torch
        import torch.nn as nn
        import torch.nn.functional as F
        import torchvision
        import transformers
        import trimesh
        from skimage import measure

        if torch.version.cuda is not None:
            raise RuntimeError(f"CPU-only torch required; torch.version.cuda={torch.version.cuda}")
        if torch.cuda.is_available():
            raise RuntimeError("torch.cuda.is_available() unexpectedly true")

        torch.set_num_threads(6)
        torch.set_num_interop_threads(1)

        q = torch.randn(1, 4, 16, 64, dtype=torch.float32)
        with torch.backends.cuda.sdp_kernel(enable_flash=True, enable_math=False, enable_mem_efficient=True):
            attn = F.scaled_dot_product_attention(q, q, q)
        if not torch.isfinite(attn).all():
            raise RuntimeError("float32 SDPA produced non-finite values")

        x = torch.randn(2, 16, 128, dtype=torch.float32)
        y = nn.Linear(128, 256)(x)
        y = nn.GELU()(y)
        y = nn.RMSNorm(256)(y)
        y = nn.LayerNorm(256)(y)
        if not torch.isfinite(y).all():
            raise RuntimeError("float32 linear/GELU/norm operator chain produced non-finite values")

        conv = nn.Conv2d(3, 16, 14, stride=14)
        z = conv(torch.randn(1, 3, 518, 518))
        if z.shape[-1] != 37 or not torch.isfinite(z).all():
            raise RuntimeError(f"conv2d patch operator unexpected result: {tuple(z.shape)}")

        n = 24
        coords = np.linspace(-1, 1, n, dtype=np.float32)
        xx, yy, zz = np.meshgrid(coords, coords, coords, indexing="ij")
        sphere = 0.55 - np.sqrt(xx * xx + yy * yy + zz * zz)
        verts, faces, _, _ = measure.marching_cubes(sphere, level=0.0)
        if len(verts) == 0 or len(faces) == 0:
            raise RuntimeError("synthetic marching-cubes returned empty geometry")

        fp16 = {"supported": True}
        try:
            h = torch.randn(1, 2, 8, 64, dtype=torch.float16)
            with torch.backends.cuda.sdp_kernel(enable_flash=True, enable_math=False, enable_mem_efficient=True):
                hh = F.scaled_dot_product_attention(h, h, h)
            fp16["finite"] = bool(torch.isfinite(hh).all())
        except Exception as exc:
            fp16 = {"supported": False, "error": repr(exc)}

        import hy3dgen.shapegen  # dependency-closure import

        result.update({
            "verdict": "PASS",
            "python": platform.python_version(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "transformers": transformers.__version__,
            "diffusers": diffusers.__version__,
            "numpy": np.__version__,
            "opencv": cv2.__version__,
            "trimesh": trimesh.__version__,
            "pymeshlab_import": "PASS",
            "skimage": skimage.__version__,
            "safetensors": safetensors.__version__,
            "fp16_advisory": fp16,
            "float32_sdpa_source_context": "PASS",
            "synthetic_marching_cubes": {"vertices": int(len(verts)), "faces": int(len(faces))},
            "hy3dgen_shapegen_import": "PASS",
        })
        write_json(out, result)
        return 0
    except Exception as exc:
        result["error"] = repr(exc)
        result["traceback"] = traceback.format_exc()
        write_json(out, result)
        return 2


def download_one(session, url: str, final: Path, expected_size: int | None, attempts: int = 12) -> dict:
    part = Path(str(final) + ".part")
    final.parent.mkdir(parents=True, exist_ok=True)

    if final.is_file():
        size = final.stat().st_size
        if expected_size is None and size > 0:
            return {"status": "reuse_final", "bytes": size, "attempts": 0}
        if expected_size is not None and size == expected_size:
            return {"status": "reuse_final", "bytes": size, "attempts": 0}
        quarantine = Path(str(final) + f".size_mismatch_{size}")
        if quarantine.exists():
            quarantine.unlink()
        final.replace(quarantine)

    if part.exists() and expected_size is not None and part.stat().st_size > expected_size:
        quarantine = Path(str(part) + f".oversize_{part.stat().st_size}")
        if quarantine.exists():
            quarantine.unlink()
        part.replace(quarantine)

    last = None
    for attempt in range(1, attempts + 1):
        offset = part.stat().st_size if part.exists() else 0
        headers = {}
        token = os.environ.get("HF_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if offset:
            headers["Range"] = f"bytes={offset}-"
        try:
            with session.get(url, headers=headers, stream=True, allow_redirects=True, timeout=(30, 120)) as resp:
                if resp.status_code in (401, 403):
                    raise RuntimeError(f"HTTP {resp.status_code}: access denied")
                if offset and resp.status_code == 416 and expected_size is not None and offset == expected_size:
                    part.replace(final)
                    return {"status": "resume_complete_416", "bytes": expected_size, "attempts": attempt}
                if resp.status_code not in (200, 206):
                    raise RuntimeError(f"HTTP {resp.status_code}")
                mode = "ab" if offset and resp.status_code == 206 else "wb"
                with part.open(mode) as f:
                    for chunk in resp.iter_content(chunk_size=8 * 1024 * 1024):
                        if chunk:
                            f.write(chunk)
            size = part.stat().st_size
            if expected_size is not None and size != expected_size:
                raise IOError(f"incomplete download {size}/{expected_size}")
            if expected_size is None and size <= 0:
                raise IOError("empty download")
            part.replace(final)
            return {"status": "downloaded", "bytes": size, "attempts": attempt}
        except RuntimeError:
            raise
        except Exception as exc:
            last = repr(exc)
            current = part.stat().st_size if part.exists() else 0
            print(f"download attempt {attempt}/{attempts} interrupted at {current} bytes: {exc}", file=sys.stderr, flush=True)
            if attempt < attempts:
                time.sleep(min(30, 2 ** min(attempt, 5)))
    raise RuntimeError(f"download retries exhausted: {last}")


def mode_download(args) -> int:
    out = Path(args.output)
    lock = load_lock(Path(args.lock))
    c = lock["candidate"]
    result = {
        "schema_version": 1,
        "stage": "QH1_HY3D2MINI_PREFLIGHT_MODEL_MATERIALIZATION",
        "verdict": "FAIL",
        "model_repository": c["model_repository"],
        "model_revision": c["model_revision"],
        "exact_six_generation_attempted": False,
    }
    try:
        import requests
        import yaml
        from safetensors import safe_open

        root = Path(args.models_root).resolve()
        local = root / "tencent" / "Hunyuan3D-2mini" / c["subfolder"]
        config_path = local / c["config_filename"]
        weight_path = local / c["weight_filename"]
        base = f"https://huggingface.co/{c['model_repository']}/resolve/{c['model_revision']}/{c['subfolder']}"

        session = requests.Session()
        session.headers.update({"User-Agent": "Image2Asset-QH1-HY3D2MINI-Preflight"})
        config_result = download_one(session, base + "/" + c["config_filename"], config_path, None)
        weight_result = download_one(session, base + "/" + c["weight_filename"], weight_path, int(c["weight_bytes"]))

        actual_sha = sha256_file(weight_path)
        if actual_sha != c["weight_sha256"]:
            quarantine = Path(str(weight_path) + f".sha256_mismatch_{actual_sha[:12]}")
            if quarantine.exists():
                quarantine.unlink()
            weight_path.replace(quarantine)
            raise RuntimeError(f"checkpoint SHA256 mismatch: {actual_sha}")

        cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        bad = validate_config(cfg, lock)
        if bad:
            raise RuntimeError("config contract drift: " + "; ".join(bad))

        prefixes = {"model": 0, "vae": 0, "conditioner": 0}
        with safe_open(str(weight_path), framework="pt", device="cpu") as sf:
            keys = list(sf.keys())
        for k in keys:
            for p in prefixes:
                if k.startswith(p + "."):
                    prefixes[p] += 1
        missing = [p for p, n in prefixes.items() if n == 0]
        if missing:
            raise RuntimeError(f"unified checkpoint missing prefixes: {missing}")

        result.update({
            "verdict": "PASS",
            "local_model_dir": str(local),
            "config_path": str(config_path),
            "config_sha256": sha256_file(config_path),
            "config_download": config_result,
            "weight_path": str(weight_path),
            "weight_bytes": weight_path.stat().st_size,
            "weight_sha256": actual_sha,
            "weight_download": weight_result,
            "checkpoint_key_count": len(keys),
            "checkpoint_prefix_counts": prefixes,
            "transitive_remote_conditioner_required": False,
        })
        write_json(out, result)
        return 0
    except Exception as exc:
        result["error"] = repr(exc)
        result["traceback"] = traceback.format_exc()
        write_json(out, result)
        return 3


class MemoryMonitor:
    def __init__(self):
        import psutil
        self.psutil = psutil
        self.proc = psutil.Process(os.getpid())
        self.peak_rss = 0
        self.min_available = 2**63 - 1
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self.stop_event.is_set():
            try:
                self.peak_rss = max(self.peak_rss, int(self.proc.memory_info().rss))
                self.min_available = min(self.min_available, int(self.psutil.virtual_memory().available))
            except Exception:
                pass
            self.stop_event.wait(0.1)

    def start(self):
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join(timeout=2)
        try:
            self.peak_rss = max(self.peak_rss, int(self.proc.memory_info().rss))
            self.min_available = min(self.min_available, int(self.psutil.virtual_memory().available))
        except Exception:
            pass


def mode_runtime(args) -> int:
    out = Path(args.output)
    lock = load_lock(Path(args.lock))
    c = lock["candidate"]
    g = lock["resource_gates"]
    m = lock["runtime_microprobe"]
    result = {
        "schema_version": 1,
        "stage": "QH1_HY3D2MINI_PREFLIGHT_RUNTIME",
        "verdict": "FAIL",
        "device": "cpu",
        "dtype": c["runtime_dtype"],
        "noncohort_runtime_microprobe_attempted": True,
        "exact_six_generation_attempted": False,
        "quality_generation_attempted": False,
        "glb_materialized": False,
        "holdout100": "SEALED",
    }

    watchdog = threading.Timer(float(m["hard_watchdog_seconds"]), lambda: os._exit(124))
    monitor = MemoryMonitor()
    network_attempts = []
    original_connect = socket.socket.connect
    original_create = socket.create_connection

    try:
        source = Path(args.source_repo).resolve()
        models_root = Path(args.models_root).resolve()
        sys.path.insert(0, str(source))

        os.environ["HY3DGEN_MODELS"] = str(models_root)
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HY3DGEN_DEBUG"] = "0"
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
        os.environ["OMP_NUM_THREADS"] = str(m["torch_num_threads"])
        os.environ["MKL_NUM_THREADS"] = str(m["torch_num_threads"])

        import numpy as np
        import psutil
        import torch
        from PIL import Image

        if torch.version.cuda is not None or torch.cuda.is_available():
            raise RuntimeError("runtime must use CPU-only torch")

        torch.set_num_threads(int(m["torch_num_threads"]))
        torch.set_num_interop_threads(int(m["torch_num_interop_threads"]))

        def deny_connect(sock, address):
            network_attempts.append(repr(address))
            raise RuntimeError(f"network denied during offline runtime qualification: {address!r}")

        def deny_create(address, *a, **kw):
            network_attempts.append(repr(address))
            raise RuntimeError(f"network denied during offline runtime qualification: {address!r}")

        socket.socket.connect = deny_connect
        socket.create_connection = deny_create

        from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
        from hy3dgen.shapegen.models.autoencoders.surface_extractors import MCSurfaceExtractor

        watchdog.start()
        monitor.start()

        load_t0 = time.perf_counter()
        pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
            c["model_repository"],
            device="cpu",
            dtype=torch.float32,
            use_safetensors=True,
            variant=c["variant"],
            subfolder=c["subfolder"],
        )
        load_seconds = time.perf_counter() - load_t0

        components = {"model": pipe.model, "vae": pipe.vae, "conditioner": pipe.conditioner}
        devices = {}
        dtypes = {}
        param_counts = {}
        for name, module in components.items():
            params = list(module.parameters())
            devices[name] = sorted({p.device.type for p in params})
            dtypes[name] = sorted({str(p.dtype) for p in params})
            param_counts[name] = int(sum(p.numel() for p in params))
            if devices[name] != ["cpu"]:
                raise RuntimeError(f"{name} not fully on CPU: {devices[name]}")
            if any(dt != "torch.float32" for dt in dtypes[name]):
                raise RuntimeError(f"{name} parameter dtype drift: {dtypes[name]}")

        demo = source / "assets" / "demo.png"
        if not demo.is_file():
            raise RuntimeError("pinned upstream demo asset missing")
        demo_sha = sha256_file(demo)
        image = Image.open(demo).convert("RGBA")

        callback_times = []
        latent_t0 = time.perf_counter()

        def callback(step_idx, timestep, outputs):
            callback_times.append({
                "step_idx": int(step_idx),
                "timestamp": time.perf_counter(),
                "timestep": float(timestep.detach().cpu().item()) if hasattr(timestep, "detach") else float(timestep),
            })

        latents = pipe(
            image=image,
            num_inference_steps=int(m["num_inference_steps"]),
            guidance_scale=float(m["guidance_scale"]),
            generator=torch.Generator(device="cpu").manual_seed(int(m["generator_seed"])),
            output_type="latent",
            enable_pbar=False,
            callback=callback,
            callback_steps=1,
        )
        latent_seconds = time.perf_counter() - latent_t0
        if not isinstance(latents, torch.Tensor):
            raise RuntimeError(f"latent microprobe returned {type(latents)!r}, expected torch.Tensor")
        if not torch.isfinite(latents).all():
            raise RuntimeError("latent microprobe produced non-finite values")
        if len(callback_times) != int(m["num_inference_steps"]):
            raise RuntimeError(f"callback count drift: {len(callback_times)}")

        second_step_seconds = callback_times[1]["timestamp"] - callback_times[0]["timestamp"]
        fixed_plus_first_step_seconds = callback_times[0]["timestamp"] - latent_t0

        vae_t0 = time.perf_counter()
        vae_latents = pipe.vae((1.0 / pipe.vae.scale_factor) * latents)
        vae_seconds = time.perf_counter() - vae_t0
        if not torch.isfinite(vae_latents).all():
            raise RuntimeError("VAE forward produced non-finite values")

        volume_res = int(m["vae_volume_probe_octree_resolution"])
        volume_t0 = time.perf_counter()
        grid = pipe.vae.volume_decoder(
            vae_latents,
            pipe.vae.geo_decoder,
            bounds=1.01,
            num_chunks=int(m["vae_volume_probe_num_chunks"]),
            octree_resolution=volume_res,
            enable_pbar=False,
        )
        volume_seconds = time.perf_counter() - volume_t0
        if not torch.isfinite(grid).all():
            raise RuntimeError("volume decoder produced non-finite values")
        expected_grid = volume_res + 1
        if tuple(grid.shape[-3:]) != (expected_grid, expected_grid, expected_grid):
            raise RuntimeError(f"volume grid shape drift: {tuple(grid.shape)}")

        synth_res = int(m["synthetic_marching_cubes_resolution"])
        coords = torch.linspace(-1.0, 1.0, synth_res, dtype=torch.float32)
        xx, yy, zz = torch.meshgrid(coords, coords, coords, indexing="ij")
        sphere = 0.55 - torch.sqrt(xx * xx + yy * yy + zz * zz)
        mc = MCSurfaceExtractor()
        mesh = mc(sphere.unsqueeze(0), mc_level=0.0, bounds=1.01, octree_resolution=synth_res - 1)[0]
        if mesh is None or len(mesh.mesh_v) == 0 or len(mesh.mesh_f) == 0:
            raise RuntimeError("source MCSurfaceExtractor synthetic probe returned empty mesh")

        monitor.stop()
        watchdog.cancel()

        probe_queries = int((volume_res + 1) ** 3)
        target_res = int(m["target_projection_octree_resolution"])
        target_queries = int((target_res + 1) ** 3)
        projected_volume_seconds = float(volume_seconds) * target_queries / probe_queries
        target_steps = int(m["target_projection_inference_steps"])
        projected_denoise_seconds = fixed_plus_first_step_seconds + max(0, target_steps - 1) * second_step_seconds
        projected_per_case_seconds = projected_denoise_seconds + vae_seconds + projected_volume_seconds
        projected_exact_six_seconds = projected_per_case_seconds * 6

        checks = {
            "model_load_seconds": load_seconds <= float(m["max_model_load_seconds"]),
            "second_denoise_step_seconds": second_step_seconds <= float(m["max_second_denoise_step_seconds"]),
            "vae_forward_seconds": vae_seconds <= float(m["max_vae_forward_seconds"]),
            "volume_probe_seconds": volume_seconds <= float(m["max_volume_probe_seconds"]),
            "projected_target_volume_decode_seconds": projected_volume_seconds <= float(m["max_projected_target_volume_decode_seconds"]),
            "projected_exact_six_seconds": projected_exact_six_seconds <= float(m["max_projected_exact_six_seconds"]),
            "peak_rss_bytes": monitor.peak_rss <= int(g["max_peak_rss_bytes"]),
            "min_system_available_bytes": monitor.min_available >= int(g["min_system_available_during_probe_bytes"]),
            "network_attempts": len(network_attempts) == 0,
        }

        result.update({
            "verdict": "PASS" if all(checks.values()) else "FAIL",
            "python": platform.python_version(),
            "torch": torch.__version__,
            "source_demo_sha256": demo_sha,
            "model_load_seconds": load_seconds,
            "component_devices": devices,
            "component_dtypes": dtypes,
            "component_parameter_counts": param_counts,
            "total_parameter_count": int(sum(param_counts.values())),
            "latent_probe_seconds": latent_seconds,
            "callback_times": callback_times,
            "fixed_plus_first_step_seconds": fixed_plus_first_step_seconds,
            "second_denoise_step_seconds": second_step_seconds,
            "latent_shape": list(latents.shape),
            "latent_finite": True,
            "vae_forward_seconds": vae_seconds,
            "vae_latent_shape": list(vae_latents.shape),
            "volume_probe_seconds": volume_seconds,
            "volume_probe_octree_resolution": volume_res,
            "volume_probe_query_count": probe_queries,
            "volume_grid_shape": list(grid.shape),
            "target_projection_octree_resolution": target_res,
            "target_projection_query_count": target_queries,
            "projected_target_volume_decode_seconds": projected_volume_seconds,
            "projected_30step_denoise_seconds": projected_denoise_seconds,
            "projected_per_case_seconds": projected_per_case_seconds,
            "projected_exact_six_seconds": projected_exact_six_seconds,
            "synthetic_source_mc_vertices": int(len(mesh.mesh_v)),
            "synthetic_source_mc_faces": int(len(mesh.mesh_f)),
            "peak_rss_bytes": int(monitor.peak_rss),
            "min_system_available_bytes": int(monitor.min_available),
            "network_attempts": network_attempts,
            "blocking_checks": checks,
        })
        if not all(checks.values()):
            result["failed_checks"] = [k for k, ok in checks.items() if not ok]
        write_json(out, result)
        return 0 if result["verdict"] == "PASS" else 4
    except Exception as exc:
        try:
            monitor.stop()
        except Exception:
            pass
        watchdog.cancel()
        result["error"] = repr(exc)
        result["traceback"] = traceback.format_exc()
        result["network_attempts"] = network_attempts
        result["peak_rss_bytes"] = int(getattr(monitor, "peak_rss", 0))
        result["min_system_available_bytes"] = int(getattr(monitor, "min_available", 0))
        write_json(out, result)
        return 5
    finally:
        socket.socket.connect = original_connect
        socket.create_connection = original_create


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    op = sub.add_parser("operator")
    op.add_argument("--source-repo", required=True)
    op.add_argument("--output", required=True)

    dl = sub.add_parser("download")
    dl.add_argument("--lock", required=True)
    dl.add_argument("--models-root", required=True)
    dl.add_argument("--output", required=True)

    rt = sub.add_parser("runtime")
    rt.add_argument("--lock", required=True)
    rt.add_argument("--source-repo", required=True)
    rt.add_argument("--models-root", required=True)
    rt.add_argument("--output", required=True)

    args = ap.parse_args()
    if args.cmd == "operator":
        return mode_operator(args)
    if args.cmd == "download":
        return mode_download(args)
    return mode_runtime(args)


if __name__ == "__main__":
    raise SystemExit(main())
