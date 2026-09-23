from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

import d3_b2_core as core

STAGE = "R2.10-D3-B2-PERFORMANCE-V1"
METHOD = "cluster-sufficient-statistics+covariance-eigh+streaming-ridge"
SCIENTIFIC_EXECUTION_AUTHORIZED = False


@dataclass(frozen=True)
class ClusterTrainingStats:
    cluster_id: str
    pca_count: int
    pca_sum: np.ndarray
    pca_gram: np.ndarray
    ridge_dino_tokens: np.ndarray
    ridge_xfeat_cells: np.ndarray

    def validate(self) -> None:
        s = np.asarray(self.pca_sum, dtype=np.float64)
        g = np.asarray(self.pca_gram, dtype=np.float64)
        d = np.asarray(self.ridge_dino_tokens, dtype=np.float64)
        x = np.asarray(self.ridge_xfeat_cells, dtype=np.float64)
        if not self.cluster_id:
            raise ValueError("cluster_id required")
        if int(self.pca_count) < 0:
            raise ValueError("pca_count must be nonnegative")
        if s.shape != (core.DINO_WIDTH,):
            raise ValueError("pca_sum shape drift")
        if g.shape != (core.DINO_WIDTH, core.DINO_WIDTH):
            raise ValueError("pca_gram shape drift")
        if d.ndim != 2 or d.shape[1] != core.DINO_WIDTH:
            raise ValueError("ridge DINO row shape drift")
        if x.shape != (len(d), core.XFEAT_WIDTH):
            raise ValueError("ridge XFeat row shape drift")
        if not (
            np.isfinite(s).all() and np.isfinite(g).all()
            and np.isfinite(d).all() and np.isfinite(x).all()
        ):
            raise ValueError("non-finite cluster training stats")

    def digest(self) -> str:
        self.validate()
        payload = (
            self.cluster_id.encode("utf-8") + b"\0"
            + int(self.pca_count).to_bytes(8, "little", signed=False)
            + np.asarray(self.pca_sum, dtype="<f8").tobytes(order="C")
            + np.asarray(self.pca_gram, dtype="<f8").tobytes(order="C")
            + np.asarray(self.ridge_dino_tokens, dtype="<f8").tobytes(order="C")
            + np.asarray(self.ridge_xfeat_cells, dtype="<f8").tobytes(order="C")
        )
        return hashlib.sha256(payload).hexdigest()


def build_cluster_training_stats(
    cluster_id: str,
    raw_images: Sequence[core.RawImageRepresentation],
) -> ClusterTrainingStats:
    pca_rows: list[np.ndarray] = []
    ridge_dino: list[np.ndarray] = []
    ridge_xfeat: list[np.ndarray] = []

    for raw in raw_images:
        tok = np.asarray(raw.dino_tokens, dtype=np.float64)
        fg = np.asarray(raw.dino_foreground, dtype=bool)
        if tok.shape != (core.CELLS, core.DINO_WIDTH) or fg.shape != (core.CELLS,):
            raise ValueError("raw DINO interface mismatch while building stats")
        if not np.isfinite(tok).all():
            raise ValueError("non-finite raw DINO token")

        if fg.any():
            pca_rows.append(tok[fg])

        xfeat, _, xactive = core.xfeat_to_grid(
            raw.xfeat_keypoints, raw.xfeat_scores, raw.xfeat_descriptors
        )
        both = fg & xactive
        if both.any():
            ridge_dino.append(tok[both])
            ridge_xfeat.append(xfeat[both])

    # One BLAS-3 Gram construction per cluster, not one small GEMM per image.
    # This keeps the statistics pass efficient while bounding peak memory to
    # a single cluster's foreground-token matrix.
    pca_matrix = (
        np.concatenate(pca_rows, axis=0)
        if pca_rows else np.zeros((0, core.DINO_WIDTH), dtype=np.float64)
    )
    pca_count = len(pca_matrix)
    pca_sum = pca_matrix.sum(axis=0, dtype=np.float64)
    pca_gram = pca_matrix.T @ pca_matrix

    d = (
        np.concatenate(ridge_dino, axis=0)
        if ridge_dino else np.zeros((0, core.DINO_WIDTH), dtype=np.float64)
    )
    x = (
        np.concatenate(ridge_xfeat, axis=0)
        if ridge_xfeat else np.zeros((0, core.XFEAT_WIDTH), dtype=np.float64)
    )
    out = ClusterTrainingStats(
        cluster_id=str(cluster_id),
        pca_count=int(pca_count),
        pca_sum=pca_sum,
        pca_gram=pca_gram,
        ridge_dino_tokens=d,
        ridge_xfeat_cells=x,
    )
    out.validate()
    return out


def merge_pca_stats(
    stats: Sequence[ClusterTrainingStats],
) -> tuple[int, np.ndarray, np.ndarray]:
    if not stats:
        raise ValueError("no cluster stats")
    n = 0
    s = np.zeros(core.DINO_WIDTH, dtype=np.float64)
    g = np.zeros((core.DINO_WIDTH, core.DINO_WIDTH), dtype=np.float64)
    seen: set[str] = set()
    for st in stats:
        st.validate()
        if st.cluster_id in seen:
            raise ValueError("duplicate cluster stats")
        seen.add(st.cluster_id)
        n += int(st.pca_count)
        s += np.asarray(st.pca_sum, dtype=np.float64)
        g += np.asarray(st.pca_gram, dtype=np.float64)
    if n < core.BRANCH_WIDTH + 1:
        raise ValueError("insufficient rows for PCA-64")
    return n, s, g


def fit_pca64_from_stats(
    stats: Sequence[ClusterTrainingStats],
) -> core.PCA64:
    n, sum_vec, gram = merge_pca_stats(stats)
    mean = sum_vec / float(n)

    # Algebraically equivalent to centered.T @ centered without materializing
    # the tall N x 768 matrix:
    # sum((x-mean)^T(x-mean)) = sum(x^T x) - N mean^T mean.
    centered_gram = gram - float(n) * np.outer(mean, mean)
    centered_gram = 0.5 * (centered_gram + centered_gram.T)

    evals, evecs = np.linalg.eigh(centered_gram)
    order = np.argsort(evals)[::-1]
    evals = np.asarray(evals[order], dtype=np.float64)
    evecs = np.asarray(evecs[:, order], dtype=np.float64)
    if evals.size == 0:
        raise ValueError("empty PCA spectrum")

    # Roundoff can create tiny negative eigenvalues in a PSD Gram matrix.
    scale = max(float(abs(evals[0])), 1.0)
    neg_tol = (
        scale * max(n, core.DINO_WIDTH)
        * np.finfo(np.float64).eps * 16.0
    )
    if np.any(evals < -neg_tol):
        raise ValueError("centered Gram has materially negative eigenvalue")
    singular = np.sqrt(np.maximum(evals, 0.0))
    tol = (
        singular[0] * max(n, core.DINO_WIDTH)
        * np.finfo(np.float64).eps
    )
    if int(np.count_nonzero(singular > tol)) < core.BRANCH_WIDTH:
        raise ValueError("PCA rank < 64")

    components = evecs[:, :core.BRANCH_WIDTH].T.copy()
    for i, row in enumerate(components):
        absrow = np.abs(row)
        pivot = int(np.flatnonzero(absrow == absrow.max())[0])
        if row[pivot] < 0:
            components[i] *= -1.0
    return core.PCA64(mean=mean, components=components)


def fit_ridge64_from_stats(
    stats: Sequence[ClusterTrainingStats],
    pca: core.PCA64,
) -> core.Ridge64:
    if not stats:
        raise ValueError("no cluster stats")

    mean = np.asarray(pca.mean, dtype=np.float64)
    components = np.asarray(pca.components, dtype=np.float64)
    if mean.shape != (core.DINO_WIDTH,) or components.shape != (
        core.BRANCH_WIDTH, core.DINO_WIDTH
    ):
        raise ValueError("PCA interface mismatch")

    gram = np.zeros(
        (core.BRANCH_WIDTH, core.BRANCH_WIDTH), dtype=np.float64
    )
    rhs = np.zeros(
        (core.BRANCH_WIDTH, core.XFEAT_WIDTH), dtype=np.float64
    )
    rows = 0
    seen: set[str] = set()

    # Streaming normal equations. We never materialize the concatenated
    # co-active training matrix across 19 clusters.
    for st in stats:
        st.validate()
        if st.cluster_id in seen:
            raise ValueError("duplicate cluster stats")
        seen.add(st.cluster_id)
        raw_d = np.asarray(st.ridge_dino_tokens, dtype=np.float64)
        x = np.asarray(st.ridge_xfeat_cells, dtype=np.float64)
        if len(raw_d) == 0:
            continue
        d = (raw_d - mean) @ components.T
        d = core.l2_rows(d)
        gram += d.T @ d
        rhs += d.T @ x
        rows += len(d)

    if rows == 0:
        raise ValueError("no co-active cells for Arm-C ridge")

    matrix = np.linalg.solve(
        gram + core.RIDGE_LAMBDA
        * np.eye(core.BRANCH_WIDTH, dtype=np.float64),
        rhs,
    )
    return core.Ridge64(matrix=matrix)


def save_cluster_training_stats(
    path: Path,
    stats: ClusterTrainingStats,
    *,
    provenance: Mapping[str, object],
) -> dict[str, object]:
    stats.validate()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    prov_bytes = json.dumps(
        dict(provenance),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    prov_sha = hashlib.sha256(prov_bytes).hexdigest()
    np.savez(
        path,
        cluster_id=np.asarray(stats.cluster_id),
        pca_count=np.asarray(stats.pca_count, dtype=np.int64),
        pca_sum=np.asarray(stats.pca_sum, dtype=np.float64),
        pca_gram=np.asarray(stats.pca_gram, dtype=np.float64),
        ridge_dino_tokens=np.asarray(
            stats.ridge_dino_tokens, dtype=np.float64
        ),
        ridge_xfeat_cells=np.asarray(
            stats.ridge_xfeat_cells, dtype=np.float64
        ),
        stats_digest=np.asarray(stats.digest()),
        provenance_sha256=np.asarray(prov_sha),
    )
    return {
        "path": path.name,
        "cluster_id": stats.cluster_id,
        "stats_digest": stats.digest(),
        "provenance_sha256": prov_sha,
    }


def _expected_provenance_sha(expected_provenance: Mapping[str, object]) -> str:
    payload = json.dumps(
        dict(expected_provenance),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_pca_summary(
    path: Path,
    *,
    expected_provenance: Mapping[str, object],
) -> tuple[str, int, np.ndarray, np.ndarray]:
    path = Path(path)
    with np.load(path, allow_pickle=False) as z:
        if str(z["provenance_sha256"].item()) != _expected_provenance_sha(expected_provenance):
            raise RuntimeError("training-stats provenance drift")
        cluster_id = str(z["cluster_id"].item())
        count = int(z["pca_count"].item())
        pca_sum = np.asarray(z["pca_sum"], dtype=np.float64)
        pca_gram = np.asarray(z["pca_gram"], dtype=np.float64)
    if pca_sum.shape != (core.DINO_WIDTH,) or pca_gram.shape != (core.DINO_WIDTH, core.DINO_WIDTH):
        raise RuntimeError("PCA summary shape drift")
    return cluster_id, count, pca_sum, pca_gram


def fit_pca64_from_stat_paths(
    paths: Sequence[Path],
    *,
    expected_provenance: Mapping[str, object],
) -> core.PCA64:
    if not paths:
        raise ValueError("no training-stat paths")
    n = 0
    s = np.zeros(core.DINO_WIDTH, dtype=np.float64)
    g = np.zeros((core.DINO_WIDTH, core.DINO_WIDTH), dtype=np.float64)
    seen: set[str] = set()
    for path in paths:
        cluster_id, count, pca_sum, pca_gram = load_pca_summary(
            path, expected_provenance=expected_provenance
        )
        if cluster_id in seen:
            raise ValueError("duplicate cluster stats")
        seen.add(cluster_id)
        n += count; s += pca_sum; g += pca_gram

    lightweight = ClusterTrainingStats(
        cluster_id="__AGGREGATE__",
        pca_count=n,
        pca_sum=s,
        pca_gram=g,
        ridge_dino_tokens=np.zeros((0, core.DINO_WIDTH), dtype=np.float64),
        ridge_xfeat_cells=np.zeros((0, core.XFEAT_WIDTH), dtype=np.float64),
    )
    return fit_pca64_from_stats([lightweight])


def fit_ridge64_from_stat_items(
    items: Sequence[tuple[Path, Mapping[str, object]]],
    pca: core.PCA64,
) -> core.Ridge64:
    if not items:
        raise ValueError("no training-stat items")
    mean = np.asarray(pca.mean, dtype=np.float64)
    components = np.asarray(pca.components, dtype=np.float64)
    gram = np.zeros((core.BRANCH_WIDTH, core.BRANCH_WIDTH), dtype=np.float64)
    rhs = np.zeros((core.BRANCH_WIDTH, core.XFEAT_WIDTH), dtype=np.float64)
    rows = 0
    seen: set[str] = set()

    for path, expected_provenance in items:
        with np.load(Path(path), allow_pickle=False) as z:
            if str(z["provenance_sha256"].item()) != _expected_provenance_sha(expected_provenance):
                raise RuntimeError("training-stats provenance drift")
            cluster_id = str(z["cluster_id"].item())
            if cluster_id in seen:
                raise ValueError("duplicate cluster stats")
            seen.add(cluster_id)
            raw_d = np.asarray(z["ridge_dino_tokens"], dtype=np.float64)
            x = np.asarray(z["ridge_xfeat_cells"], dtype=np.float64)
        if len(raw_d) == 0:
            continue
        d = core.l2_rows((raw_d - mean) @ components.T)
        gram += d.T @ d
        rhs += d.T @ x
        rows += len(d)
        del raw_d, x, d

    if rows == 0:
        raise ValueError("no co-active cells for Arm-C ridge")
    matrix = np.linalg.solve(
        gram + core.RIDGE_LAMBDA * np.eye(core.BRANCH_WIDTH, dtype=np.float64),
        rhs,
    )
    return core.Ridge64(matrix=matrix)


def fit_ridge64_from_stat_paths(
    paths: Sequence[Path],
    pca: core.PCA64,
    *,
    expected_provenance: Mapping[str, object],
) -> core.Ridge64:
    return fit_ridge64_from_stat_items(
        [(Path(p), expected_provenance) for p in paths],
        pca,
    )


def load_cluster_training_stats(
    path: Path,
    *,
    expected_provenance: Mapping[str, object],
) -> ClusterTrainingStats:
    path = Path(path)
    z = np.load(path, allow_pickle=False)
    prov_bytes = json.dumps(
        dict(expected_provenance),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    expected_prov_sha = hashlib.sha256(prov_bytes).hexdigest()
    if str(z["provenance_sha256"].item()) != expected_prov_sha:
        raise RuntimeError("training-stats provenance drift")

    out = ClusterTrainingStats(
        cluster_id=str(z["cluster_id"].item()),
        pca_count=int(z["pca_count"].item()),
        pca_sum=np.asarray(z["pca_sum"], dtype=np.float64),
        pca_gram=np.asarray(z["pca_gram"], dtype=np.float64),
        ridge_dino_tokens=np.asarray(
            z["ridge_dino_tokens"], dtype=np.float64
        ),
        ridge_xfeat_cells=np.asarray(
            z["ridge_xfeat_cells"], dtype=np.float64
        ),
    )
    out.validate()
    if str(z["stats_digest"].item()) != out.digest():
        raise RuntimeError("training-stats digest drift")
    return out