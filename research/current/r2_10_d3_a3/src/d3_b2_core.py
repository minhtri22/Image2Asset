from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence

import numpy as np

STAGE = "R2.10-D3-B2-IMPLEMENTATION"
SPEC_BLOB = "c7f9947475bd2cfc03bcb280e5668d146590c70a"
SPEC_CONTRACT_BLOB = "497cb83cff5b5a2f96f2441dc15b13c5ae92bc4d"
SPEC_QA_RUNNER_BLOB = "3788435601af9be768b3ca6b40ed865b6881aaa7"

GRID = 14
CELLS = GRID * GRID
DINO_WIDTH = 768
BRANCH_WIDTH = 64
XFEAT_WIDTH = 64
FUSED_WIDTH = 128
MAX_XFEAT = 1024
RIDGE_LAMBDA = 1e-3
VIEWS_PER_CASE = 26
SCIENTIFIC_EXECUTION_AUTHORIZED = False

ARMS = ("A", "B", "C")
ARM_IDS = {
    "A": "D3-B2-A-SHARED-BLOCK-v0",
    "B": "D3-B2-B-RELIABILITY-GATED-v0",
    "C": "D3-B2-C-RESIDUAL-COMPLEMENT-v0",
}
VIEW_IDS = tuple(
    f"d{x:+d}{y:+d}{z:+d}"
    for x in (-1, 0, 1)
    for y in (-1, 0, 1)
    for z in (-1, 0, 1)
    if not (x == 0 and y == 0 and z == 0)
)

SCORE_COLUMNS = ("case_id", "cohort", "object_id", "score", "best_view")
FORBIDDEN_SCORE_KEYS = frozenset({
    "review_label", "utility", "label", "decision", "accept", "reject",
    "borderline", "private_mapping", "threshold", "product_risk",
})


def canonical_json_bytes(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def l2_rows(x: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    if a.ndim != 2:
        raise ValueError("expected rank-2 matrix")
    if not np.isfinite(a).all():
        raise ValueError("non-finite matrix")
    norms = np.linalg.norm(a, axis=1, keepdims=True)
    out = np.zeros_like(a)
    good = norms[:, 0] > eps
    out[good] = a[good] / norms[good]
    return out


@dataclass(frozen=True)
class PCA64:
    mean: np.ndarray
    components: np.ndarray

    def digest(self) -> str:
        payload = (
            np.asarray(self.mean, dtype="<f8").tobytes(order="C")
            + np.asarray(self.components, dtype="<f8").tobytes(order="C")
        )
        return sha256_bytes(payload)


@dataclass(frozen=True)
class Ridge64:
    matrix: np.ndarray

    def digest(self) -> str:
        return sha256_bytes(
            np.asarray(self.matrix, dtype="<f8").tobytes(order="C")
        )


@dataclass(frozen=True)
class RawImageRepresentation:
    dino_tokens: np.ndarray
    dino_foreground: np.ndarray
    xfeat_keypoints: np.ndarray
    xfeat_scores: np.ndarray
    xfeat_descriptors: np.ndarray


@dataclass(frozen=True)
class CanonicalImage:
    dino: np.ndarray
    dino_active: np.ndarray
    xfeat: np.ndarray
    xfeat_gate: np.ndarray
    xfeat_active: np.ndarray


def fit_pca64(tokens: np.ndarray) -> PCA64:
    x = np.asarray(tokens, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != DINO_WIDTH:
        raise ValueError("DINO training tokens must be Nx768")
    if x.shape[0] < BRANCH_WIDTH + 1:
        raise ValueError("insufficient rows for PCA-64")
    if not np.isfinite(x).all():
        raise ValueError("non-finite DINO training token")

    mean = x.mean(axis=0)
    centered = x - mean
    _, singular, vt = np.linalg.svd(centered, full_matrices=False)
    if singular.size == 0:
        raise ValueError("empty PCA spectrum")
    tol = singular[0] * max(centered.shape) * np.finfo(np.float64).eps
    rank = int(np.count_nonzero(singular > tol))
    if rank < BRANCH_WIDTH:
        raise ValueError("PCA rank < 64")

    components = vt[:BRANCH_WIDTH].copy()
    for i, row in enumerate(components):
        absrow = np.abs(row)
        pivot = int(np.flatnonzero(absrow == absrow.max())[0])
        if row[pivot] < 0:
            components[i] *= -1.0

    return PCA64(mean=mean, components=components)


def transform_dino(
    tokens: np.ndarray,
    foreground: np.ndarray,
    pca: PCA64,
) -> np.ndarray:
    x = np.asarray(tokens, dtype=np.float64)
    fg = np.asarray(foreground, dtype=bool)
    mean = np.asarray(pca.mean, dtype=np.float64)
    components = np.asarray(pca.components, dtype=np.float64)

    if x.shape != (CELLS, DINO_WIDTH):
        raise ValueError(f"DINO case interface mismatch: {x.shape}")
    if fg.shape != (CELLS,):
        raise ValueError("DINO foreground interface mismatch")
    if mean.shape != (DINO_WIDTH,) or components.shape != (BRANCH_WIDTH, DINO_WIDTH):
        raise ValueError("PCA interface mismatch")
    if not np.isfinite(x).all():
        raise ValueError("non-finite DINO token")

    z = (x - mean) @ components.T
    z = l2_rows(z)
    z[~fg] = 0.0
    return z


def csp14_cell_index(x: float, y: float) -> int:
    xx, yy = float(x), float(y)
    if not (math.isfinite(xx) and math.isfinite(yy)):
        raise ValueError("non-finite keypoint")
    if xx < 0.0 or yy < 0.0 or xx > 256.0 or yy > 256.0:
        raise ValueError("keypoint outside 256x256 crop")
    cx = min(13, int(math.floor(GRID * xx / 256.0)))
    cy = min(13, int(math.floor(GRID * yy / 256.0)))
    return GRID * cy + cx


def xfeat_to_grid(
    keypoints: np.ndarray,
    scores: np.ndarray,
    descriptors: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    keypoints = np.asarray(keypoints, dtype=np.float64)
    scores = np.asarray(scores, dtype=np.float64)
    descriptors = np.asarray(descriptors, dtype=np.float64)

    if keypoints.ndim != 2 or keypoints.shape[1:] != (2,):
        raise ValueError("XFeat keypoints must be Nx2")
    n = len(keypoints)
    if n > MAX_XFEAT:
        raise ValueError("XFeat N > 1024")
    if scores.shape != (n,) or descriptors.shape != (n, XFEAT_WIDTH):
        raise ValueError("XFeat interface mismatch")
    if not (
        np.isfinite(keypoints).all()
        and np.isfinite(scores).all()
        and np.isfinite(descriptors).all()
    ):
        raise ValueError("non-finite XFeat output")
    if n and not np.all(scores > 0):
        raise ValueError("XFeat returned valid score must be > 0")

    z = l2_rows(descriptors)
    weighted = np.zeros((CELLS, XFEAT_WIDTH), dtype=np.float64)
    qsum = np.zeros(CELLS, dtype=np.float64)
    gate = np.zeros(CELLS, dtype=np.float64)
    active = np.zeros(CELLS, dtype=bool)

    for xy, q, desc in zip(keypoints, scores, z):
        cell = csp14_cell_index(xy[0], xy[1])
        weighted[cell] += q * desc
        qsum[cell] += q
        gate[cell] = max(gate[cell], float(q))
        active[cell] = True

    idx = np.flatnonzero(active)
    if len(idx):
        weighted[idx] /= qsum[idx, None]
        weighted[idx] = l2_rows(weighted[idx])

    return weighted, gate, active


def canonicalize_image(raw: RawImageRepresentation, pca: PCA64) -> CanonicalImage:
    dino_active = np.asarray(raw.dino_foreground, dtype=bool)
    dino = transform_dino(raw.dino_tokens, dino_active, pca)
    xfeat, gate, xfeat_active = xfeat_to_grid(
        raw.xfeat_keypoints, raw.xfeat_scores, raw.xfeat_descriptors
    )
    return CanonicalImage(
        dino=dino,
        dino_active=dino_active.copy(),
        xfeat=xfeat,
        xfeat_gate=gate,
        xfeat_active=xfeat_active,
    )


def fit_fold_pca(raw_images: Sequence[RawImageRepresentation]) -> PCA64:
    rows: list[np.ndarray] = []
    for raw in raw_images:
        tok = np.asarray(raw.dino_tokens, dtype=np.float64)
        fg = np.asarray(raw.dino_foreground, dtype=bool)
        if tok.shape != (CELLS, DINO_WIDTH) or fg.shape != (CELLS,):
            raise ValueError("raw DINO interface mismatch while fitting fold PCA")
        if fg.any():
            rows.append(tok[fg])
    if not rows:
        raise ValueError("no foreground DINO tokens in fold")
    return fit_pca64(np.concatenate(rows, axis=0))


def fit_ridge64(
    dino_cells: np.ndarray,
    xfeat_cells: np.ndarray,
    lam: float = RIDGE_LAMBDA,
) -> Ridge64:
    d = np.asarray(dino_cells, dtype=np.float64)
    x = np.asarray(xfeat_cells, dtype=np.float64)
    if d.ndim != 2 or x.ndim != 2 or d.shape != x.shape:
        raise ValueError("ridge interface mismatch")
    if d.shape[1] != BRANCH_WIDTH:
        raise ValueError("ridge width must be 64")
    if len(d) == 0:
        raise ValueError("ridge requires at least one co-active cell")
    if not (np.isfinite(d).all() and np.isfinite(x).all()):
        raise ValueError("non-finite ridge input")
    if float(lam) != RIDGE_LAMBDA:
        raise ValueError("ridge lambda drift")

    gram = d.T @ d + RIDGE_LAMBDA * np.eye(BRANCH_WIDTH, dtype=np.float64)
    rhs = d.T @ x
    matrix = np.linalg.solve(gram, rhs)
    return Ridge64(matrix=matrix)


def fit_fold_ridge(
    raw_images: Sequence[RawImageRepresentation],
    pca: PCA64,
) -> Ridge64:
    drows: list[np.ndarray] = []
    xrows: list[np.ndarray] = []
    for raw in raw_images:
        c = canonicalize_image(raw, pca)
        both = c.dino_active & c.xfeat_active
        if both.any():
            drows.append(c.dino[both])
            xrows.append(c.xfeat[both])
    if not drows:
        raise ValueError("no co-active cells for Arm-C ridge")
    return fit_ridge64(np.concatenate(drows), np.concatenate(xrows))


def fused_tokens(
    canonical: CanonicalImage,
    arm: str,
    ridge: Ridge64 | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    if arm not in ARMS:
        raise ValueError("unknown arm")

    d = np.asarray(canonical.dino, dtype=np.float64)
    da = np.asarray(canonical.dino_active, dtype=bool)
    x = np.asarray(canonical.xfeat, dtype=np.float64)
    gate = np.asarray(canonical.xfeat_gate, dtype=np.float64)
    xa = np.asarray(canonical.xfeat_active, dtype=bool)

    if d.shape != (CELLS, BRANCH_WIDTH) or x.shape != (CELLS, XFEAT_WIDTH):
        raise ValueError("canonical block shape drift")
    if da.shape != (CELLS,) or xa.shape != (CELLS,) or gate.shape != (CELLS,):
        raise ValueError("canonical mask/gate shape drift")
    if not (np.isfinite(d).all() and np.isfinite(x).all() and np.isfinite(gate).all()):
        raise ValueError("non-finite canonical image")

    active = da | xa
    if arm == "A":
        second = x.copy()
    elif arm == "B":
        second = gate[:, None] * x
    else:
        if ridge is None:
            raise ValueError("Arm C requires ridge")
        w = np.asarray(ridge.matrix, dtype=np.float64)
        if w.shape != (BRANCH_WIDTH, XFEAT_WIDTH):
            raise ValueError("Arm-C ridge shape drift")
        second = np.zeros_like(x)
        both = da & xa
        xonly = (~da) & xa
        second[both] = x[both] - d[both] @ w
        second[xonly] = x[xonly]
        second = l2_rows(second)

    fused = np.concatenate([d, second], axis=1)
    norms = np.linalg.norm(fused, axis=1)
    if np.any(active & (norms <= 1e-12)):
        raise ValueError("zero-norm active fused token")
    out = np.zeros((CELLS, FUSED_WIDTH), dtype=np.float64)
    out[active] = fused[active] / norms[active, None]
    return out, active


def symmetric_nn_view_score(
    source_tokens: np.ndarray,
    source_active: np.ndarray,
    render_tokens: np.ndarray,
    render_active: np.ndarray,
) -> float:
    s = np.asarray(source_tokens, dtype=np.float64)[np.asarray(source_active, dtype=bool)]
    r = np.asarray(render_tokens, dtype=np.float64)[np.asarray(render_active, dtype=bool)]
    if len(s) == 0 or len(r) == 0:
        raise ValueError("empty active token set")
    if s.shape[1:] != (FUSED_WIDTH,) or r.shape[1:] != (FUSED_WIDTH,):
        raise ValueError("fused token width drift")
    if not (np.isfinite(s).all() and np.isfinite(r).all()):
        raise ValueError("non-finite fused tokens")
    sim = s @ r.T
    score = 0.5 * (sim.max(axis=1).mean() + sim.max(axis=0).mean())
    if not math.isfinite(float(score)):
        raise ValueError("non-finite view score")
    return float(score)


def score_case_views(
    source: CanonicalImage,
    renders: Mapping[str, CanonicalImage],
    arm: str,
    ridge: Ridge64 | None = None,
) -> tuple[float, str, dict[str, float]]:
    if set(renders) != set(VIEW_IDS) or len(renders) != VIEWS_PER_CASE:
        raise ValueError("exact frozen 26-view set required")
    sf, sa = fused_tokens(source, arm, ridge)
    view_scores: dict[str, float] = {}
    for view_id in VIEW_IDS:
        rf, ra = fused_tokens(renders[view_id], arm, ridge)
        view_scores[view_id] = symmetric_nn_view_score(sf, sa, rf, ra)
    best = sorted(view_scores, key=lambda v: (-view_scores[v], v))[0]
    return view_scores[best], best, view_scores


def cluster_id(cohort: str, object_id: str) -> str:
    if not cohort or not object_id:
        raise ValueError("cohort/object_id required")
    return f"{cohort}::{object_id}"


def leave_one_cluster_out(clusters: Sequence[str]) -> tuple[tuple[str, tuple[str, ...]], ...]:
    c = tuple(str(x) for x in clusters)
    if len(c) != 20 or len(set(c)) != 20:
        raise ValueError("exact 20 unique clusters required")
    return tuple(
        (held, tuple(x for x in c if x != held))
        for held in c
    )


def assert_fold_excludes_heldout(
    heldout: str,
    training_clusters: Sequence[str],
    training_records: Sequence[Mapping[str, str]],
) -> None:
    tr = tuple(training_clusters)
    if heldout in tr or len(tr) != 19 or len(set(tr)) != 19:
        raise ValueError("LOOCV training-cluster boundary violation")
    for row in training_records:
        cid = cluster_id(str(row["cohort"]), str(row["object_id"]))
        if cid == heldout:
            raise ValueError("held-out object leaked into fold fitting")
        if cid not in tr:
            raise ValueError("training record outside declared fold clusters")


def assert_score_plane_label_free(rows: Sequence[Mapping[str, object]]) -> None:
    for row in rows:
        bad = FORBIDDEN_SCORE_KEYS.intersection(row)
        if bad:
            raise ValueError(
                "label/downstream field in frozen score plane: "
                + ",".join(sorted(bad))
            )
        extra = set(row).difference(SCORE_COLUMNS)
        if extra:
            raise ValueError("unexpected score-plane field: " + ",".join(sorted(extra)))
        missing = set(SCORE_COLUMNS).difference(row)
        if missing:
            raise ValueError("missing score-plane field: " + ",".join(sorted(missing)))
        score = float(row["score"])
        if not math.isfinite(score):
            raise ValueError("non-finite score")
        if str(row["best_view"]) not in VIEW_IDS:
            raise ValueError("best_view outside frozen 26-view set")


def _score_csv_bytes(rows: Sequence[Mapping[str, object]]) -> bytes:
    assert_score_plane_label_free(rows)
    lines = [",".join(SCORE_COLUMNS)]
    for row in rows:
        vals = [
            str(row["case_id"]),
            str(row["cohort"]),
            str(row["object_id"]),
            repr(float(row["score"])),
            str(row["best_view"]),
        ]
        if any("," in x or "\n" in x or "\r" in x for x in vals):
            raise ValueError("commas/newlines forbidden in canonical score-plane fields")
        lines.append(",".join(vals))
    return ("\n".join(lines) + "\n").encode("utf-8")


def freeze_score_planes(
    out_dir: Path,
    planes: Mapping[str, Sequence[Mapping[str, object]]],
    fold_model_digests: Mapping[str, Mapping[str, str]],
    provenance: Mapping[str, object],
    *,
    expected_rows: int = 200,
) -> dict[str, object]:
    expected = ("A", "B", "C", "CONTROL")
    if tuple(sorted(planes)) != tuple(sorted(expected)):
        raise ValueError("exact A/B/C/CONTROL planes required")
    if expected_rows != 200:
        raise ValueError("scientific score-freeze row count is frozen at 200")
    if len(fold_model_digests) != 20:
        raise ValueError("exact 20 fold-model digest records required")

    ids_ref: tuple[str, ...] | None = None
    artifacts: dict[str, dict[str, object]] = {}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    names = {
        "A": "d3_b2_a_oof_scores.csv",
        "B": "d3_b2_b_oof_scores.csv",
        "C": "d3_b2_c_oof_scores.csv",
        "CONTROL": "d3_b2_control_scores.csv",
    }

    for arm in expected:
        rows = list(planes[arm])
        if len(rows) != expected_rows:
            raise ValueError(f"{arm}: expected exactly {expected_rows} rows")
        ids = tuple(str(r["case_id"]) for r in rows)
        if len(set(ids)) != expected_rows:
            raise ValueError(f"{arm}: duplicate case_id")
        if ids_ref is None:
            ids_ref = ids
        elif ids != ids_ref:
            raise ValueError("score-plane case order/identity mismatch")
        payload = _score_csv_bytes(rows)
        path = out / names[arm]
        path.write_bytes(payload)
        artifacts[arm] = {
            "path": path.name,
            "sha256": sha256_bytes(payload),
            "rows": len(rows),
        }

    forbidden_provenance = FORBIDDEN_SCORE_KEYS.intersection(provenance)
    if forbidden_provenance:
        raise ValueError("downstream field in provenance")
    aggregate = {
        "stage": STAGE + "-SCORE-FREEZE",
        "case_count": expected_rows,
        "planes": artifacts,
        "fold_model_digests": {
            k: dict(v) for k, v in sorted(fold_model_digests.items())
        },
        "provenance": dict(provenance),
        "labels_read_before_freeze": False,
        "private_mapping_read_before_freeze": False,
        "holdout100": "SEALED",
    }
    payload = json.dumps(aggregate, indent=2, sort_keys=True) + "\n"
    agg_path = out / "d3_b2_score_freeze.json"
    agg_path.write_text(payload, encoding="utf-8")
    aggregate["aggregate_sha256"] = sha256_bytes(payload.encode("utf-8"))
    return aggregate


def synthetic_score_rows(seed: int = 20260923) -> list[dict[str, object]]:
    """Synthetic-only helper for zero-science score-freeze QA."""
    rows: list[dict[str, object]] = []
    for i in range(200):
        rows.append({
            "case_id": f"S{i:03d}",
            "cohort": "SYNTH",
            "object_id": f"O{i//10:02d}",
            "score": (seed % 997 + i) / 2000.0,
            "best_view": VIEW_IDS[i % len(VIEW_IDS)],
        })
    return rows
