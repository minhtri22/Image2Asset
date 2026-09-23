from __future__ import annotations

import hashlib
import importlib.util
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from d3_b2_core import (
    CELLS,
    DINO_WIDTH,
    MAX_XFEAT,
    RawImageRepresentation,
    XFEAT_WIDTH,
)

STAGE = "R2.10-D3-B2-IMPLEMENTATION-ADAPTERS"
SCIENTIFIC_EXECUTION_AUTHORIZED = False

DINO_MODEL_ID = "facebook/dino-vitb16"
DINO_REVISION = "f010b0593df30cda23c40c5fb62811f21e53f5ec"
DINO_WEIGHT_SHA256 = "a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e"
DINO_SCORER_BLOB = "dbb7a656a114b9a168320a1d2f8ef23dbbfb6c9f"
DINO_LIB_BLOB = "f33e781faae20c51a1735ae1d7a116caac626b5c"
DINO_SOURCE_BLOB = "81dcaeb26e00168ee4b8eb483672b81b221fdb95"

XFEAT_COMMIT = "e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
XFEAT_WEIGHT_BLOB = "9da942e9c7406b8add3746bf98d4b1840233cd92"
XFEAT_ADAPTER_BLOB = "7b7468f2ca03aa1cd333907d73887c76533cfc5e"
XFEAT_LIB_BLOB = "ac3ad368957b028e2a70e62ac2b34a840270f368"
XFEAT_UPSTREAM_XFEAT_BLOB = "ce6c512d10d1e060e2264ba71725f81a3d31f0d4"
XFEAT_UPSTREAM_MODEL_BLOB = "57539fd35f881348b6bf9887738c7b56a6cbea4f"
XFEAT_TOP_K = 1024
XFEAT_DETECTION_THRESHOLD = 0.05


def _git_blob(repo_root: Path, relpath: str) -> str:
    p = Path(repo_root) / relpath
    cp = subprocess.run(
        ["git", "-C", str(repo_root), "hash-object", str(p)],
        capture_output=True,
        text=True,
        check=True,
    )
    return cp.stdout.strip()


def _git_head(repo_root: Path) -> str:
    cp = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return cp.stdout.strip()


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_local_source_bindings(repo_root: Path, xfeat_root: Path) -> dict[str, str]:
    repo_root = Path(repo_root).resolve()
    xfeat_root = Path(xfeat_root).resolve()

    local = {
        "dino_scorer": _git_blob(repo_root, "research/archive/r2_4_b/scripts/score_po_dino.py"),
        "dino_lib": _git_blob(repo_root, "research/archive/r2_4_b/scripts/po_dino_lib.py"),
        "dino_source": _git_blob(repo_root, "research/archive/r2_4_b/scripts/dino_source.py"),
        "xfeat_adapter": _git_blob(repo_root, "research/archive/r2_10_d2/xfeat_fresh_adapter.py"),
        "xfeat_lib": _git_blob(repo_root, "research/archive/r2_6_xf0/xfeat_lib.py"),
    }
    expected = {
        "dino_scorer": DINO_SCORER_BLOB,
        "dino_lib": DINO_LIB_BLOB,
        "dino_source": DINO_SOURCE_BLOB,
        "xfeat_adapter": XFEAT_ADAPTER_BLOB,
        "xfeat_lib": XFEAT_LIB_BLOB,
    }
    if local != expected:
        raise RuntimeError(f"local frozen-source binding mismatch: {local}")

    if _git_head(xfeat_root) != XFEAT_COMMIT:
        raise RuntimeError("XFeat commit drift")
    upstream = {
        "xfeat_py": _git_blob(xfeat_root, "modules/xfeat.py"),
        "model_py": _git_blob(xfeat_root, "modules/model.py"),
        "weight": _git_blob(xfeat_root, "weights/xfeat.pt"),
    }
    expected_upstream = {
        "xfeat_py": XFEAT_UPSTREAM_XFEAT_BLOB,
        "model_py": XFEAT_UPSTREAM_MODEL_BLOB,
        "weight": XFEAT_WEIGHT_BLOB,
    }
    if upstream != expected_upstream:
        raise RuntimeError(f"XFeat pinned-source binding mismatch: {upstream}")

    return {**local, **upstream, "xfeat_commit": XFEAT_COMMIT}


def validate_dino_representation(
    tokens: np.ndarray,
    foreground: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    tokens = np.asarray(tokens, dtype=np.float64)
    foreground = np.asarray(foreground, dtype=bool)
    if tokens.shape != (CELLS, DINO_WIDTH):
        raise RuntimeError(f"DINO pre-scalar shape drift: {tokens.shape}")
    if foreground.shape != (CELLS,):
        raise RuntimeError("DINO foreground shape drift")
    if not np.isfinite(tokens).all():
        raise RuntimeError("non-finite DINO pre-scalar output")
    return tokens, foreground


def validate_xfeat_representation(
    keypoints: np.ndarray,
    scores: np.ndarray,
    descriptors: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    keypoints = np.asarray(keypoints, dtype=np.float64)
    scores = np.asarray(scores, dtype=np.float64)
    descriptors = np.asarray(descriptors, dtype=np.float64)
    n = len(keypoints)
    if n > MAX_XFEAT:
        raise RuntimeError("XFeat N > 1024")
    if keypoints.shape != (n, 2):
        raise RuntimeError("XFeat keypoint interface drift")
    if scores.shape != (n,):
        raise RuntimeError("XFeat score interface drift")
    if descriptors.shape != (n, XFEAT_WIDTH):
        raise RuntimeError("XFeat descriptor interface drift")
    if not (
        np.isfinite(keypoints).all()
        and np.isfinite(scores).all()
        and np.isfinite(descriptors).all()
    ):
        raise RuntimeError("non-finite XFeat pre-scalar output")
    if n and not np.all(scores > 0):
        raise RuntimeError("XFeat valid-score semantics drift")
    return keypoints, scores, descriptors


@dataclass
class FrozenDINOAdapter:
    model: Any
    torch: Any
    dino_lib: Any
    device: str

    @classmethod
    def load(cls, repo_root: Path, model_dir: Path, device: str = "xpu") -> "FrozenDINOAdapter":
        repo_root = Path(repo_root).resolve()
        dino_lib_path = repo_root / "research/archive/r2_4_b/scripts/po_dino_lib.py"
        dino_source_path = repo_root / "research/archive/r2_4_b/scripts/dino_source.py"
        if _git_blob(repo_root, "research/archive/r2_4_b/scripts/po_dino_lib.py") != DINO_LIB_BLOB:
            raise RuntimeError("DINO scoring library drift")
        if _git_blob(repo_root, "research/archive/r2_4_b/scripts/dino_source.py") != DINO_SOURCE_BLOB:
            raise RuntimeError("DINO source validator drift")

        lib = _load_module("d3_b2_dino_lib", dino_lib_path)
        source = _load_module("d3_b2_dino_source", dino_source_path)
        info = source.validate_local_snapshot(model_dir)
        if info["pytorch_model_sha256"] != DINO_WEIGHT_SHA256:
            raise RuntimeError("DINO weight drift")

        import torch
        from transformers import AutoModel

        if device == "xpu":
            if not hasattr(torch, "xpu") or not torch.xpu.is_available():
                raise RuntimeError("requested XPU unavailable")
        elif device == "cuda":
            if not torch.cuda.is_available():
                raise RuntimeError("requested CUDA unavailable")
        elif device != "cpu":
            raise ValueError("device must be xpu, cuda, or cpu")

        model = AutoModel.from_pretrained(
            info["model_dir"],
            local_files_only=True,
        )
        model.eval().to(device)
        return cls(model=model, torch=torch, dino_lib=lib, device=device)

    def extract(self, image: Image.Image) -> tuple[np.ndarray, np.ndarray]:
        cropped, mask = self.dino_lib.crop_square_rgba(
            image, out_size=224, grayscale=True
        )
        x = self.torch.from_numpy(self.dino_lib.image_to_tensor(cropped))[None].to(self.device)
        with self.torch.no_grad():
            tokens = self.model(pixel_values=x).last_hidden_state[0, 1:].float().cpu().numpy()
        foreground = self.dino_lib.patch_mask(mask, grid=14, threshold=0.25)
        return validate_dino_representation(tokens, foreground)


@dataclass
class FrozenXFeatAdapter:
    model: Any
    torch: Any
    historical_adapter: Any
    device: str = "cpu"

    @classmethod
    def load(cls, repo_root: Path, xfeat_root: Path) -> "FrozenXFeatAdapter":
        repo_root = Path(repo_root).resolve()
        xfeat_root = Path(xfeat_root).resolve()

        if _git_blob(repo_root, "research/archive/r2_10_d2/xfeat_fresh_adapter.py") != XFEAT_ADAPTER_BLOB:
            raise RuntimeError("historical XFeat adapter drift")
        if _git_head(xfeat_root) != XFEAT_COMMIT:
            raise RuntimeError("XFeat commit drift")
        if _git_blob(xfeat_root, "weights/xfeat.pt") != XFEAT_WEIGHT_BLOB:
            raise RuntimeError("XFeat weight drift")
        if _git_blob(xfeat_root, "modules/xfeat.py") != XFEAT_UPSTREAM_XFEAT_BLOB:
            raise RuntimeError("XFeat inference source drift")
        if _git_blob(xfeat_root, "modules/model.py") != XFEAT_UPSTREAM_MODEL_BLOB:
            raise RuntimeError("XFeat model source drift")

        hist = _load_module(
            "d3_b2_xfeat_historical_adapter",
            repo_root / "research/archive/r2_10_d2/xfeat_fresh_adapter.py",
        )
        if str(xfeat_root) not in sys.path:
            sys.path.insert(0, str(xfeat_root))

        import torch
        from modules.xfeat import XFeat

        model = XFeat(
            weights=str(xfeat_root / "weights/xfeat.pt"),
            top_k=XFEAT_TOP_K,
            detection_threshold=XFEAT_DETECTION_THRESHOLD,
        )
        model = model.to("cpu")
        model.dev = torch.device("cpu")
        model.net = model.net.to("cpu").eval()
        return cls(model=model, torch=torch, historical_adapter=hist)

    def extract(self, image: Image.Image) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        cropped, _ = self.historical_adapter.crop_square_rgba(
            image, out_size=256, grayscale=False
        )
        x = self.historical_adapter.to_xfeat_tensor(
            cropped, self.torch, self.device
        )
        with self.torch.inference_mode():
            out = self.model.detectAndCompute(
                x,
                top_k=XFEAT_TOP_K,
                detection_threshold=XFEAT_DETECTION_THRESHOLD,
            )[0]

        keypoints = out["keypoints"].detach().cpu().numpy()
        scores = out["scores"].detach().cpu().numpy()
        descriptors = out["descriptors"].detach().cpu().numpy()

        return validate_xfeat_representation(keypoints, scores, descriptors)


@dataclass
class FrozenRepresentationAdapters:
    dino: FrozenDINOAdapter
    xfeat: FrozenXFeatAdapter

    def extract(self, image: Image.Image) -> RawImageRepresentation:
        dino_tokens, dino_foreground = self.dino.extract(image)
        keypoints, scores, descriptors = self.xfeat.extract(image)
        return RawImageRepresentation(
            dino_tokens=dino_tokens,
            dino_foreground=dino_foreground,
            xfeat_keypoints=keypoints,
            xfeat_scores=scores,
            xfeat_descriptors=descriptors,
        )
