from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np

import d3_b2_core as core
import d3_b2_fast_train as fast


def _stats_from_rows(cluster_id: str, rows: np.ndarray) -> fast.ClusterTrainingStats:
    x = np.asarray(rows, dtype=np.float64)
    return fast.ClusterTrainingStats(
        cluster_id=cluster_id,
        pca_count=len(x),
        pca_sum=x.sum(axis=0, dtype=np.float64),
        pca_gram=x.T @ x,
        ridge_dino_tokens=np.zeros((0, core.DINO_WIDTH), dtype=np.float64),
        ridge_xfeat_cells=np.zeros((0, core.XFEAT_WIDTH), dtype=np.float64),
    )


def test_pca_sufficient_stats_matches_reference_subspace():
    rng = np.random.default_rng(20260923)
    x = rng.normal(size=(1200, core.DINO_WIDTH))
    ref = core.fit_pca64(x)
    parts = np.array_split(x, 6)
    stats = [_stats_from_rows(f"C{i}", p) for i, p in enumerate(parts)]
    got = fast.fit_pca64_from_stats(stats)

    assert np.allclose(ref.mean, got.mean, atol=1e-12, rtol=0.0)
    pref = ref.components.T @ ref.components
    pgot = got.components.T @ got.components
    assert np.linalg.norm(pref - pgot) < 1e-8
    assert np.max(np.abs(pref - pgot)) < 1e-9


def test_streaming_ridge_matches_reference_for_same_pca():
    rng = np.random.default_rng(20260924)
    pca_rows = rng.normal(size=(1000, core.DINO_WIDTH))
    pca = core.fit_pca64(pca_rows)

    stats = []
    ref_d = []
    ref_x = []
    for i in range(5):
        raw_d = rng.normal(size=(350, core.DINO_WIDTH))
        x = core.l2_rows(rng.normal(size=(350, core.XFEAT_WIDTH)))
        st = _stats_from_rows(f"C{i}", rng.normal(size=(100, core.DINO_WIDTH)))
        st = fast.ClusterTrainingStats(
            cluster_id=st.cluster_id,
            pca_count=st.pca_count,
            pca_sum=st.pca_sum,
            pca_gram=st.pca_gram,
            ridge_dino_tokens=raw_d,
            ridge_xfeat_cells=x,
        )
        stats.append(st)
        d = core.l2_rows((raw_d - pca.mean) @ pca.components.T)
        ref_d.append(d); ref_x.append(x)

    ref = core.fit_ridge64(np.concatenate(ref_d), np.concatenate(ref_x))
    got = fast.fit_ridge64_from_stats(stats, pca)
    assert np.allclose(ref.matrix, got.matrix, atol=2e-11, rtol=2e-11)


def test_build_cluster_stats_preserves_reference_training_rows():
    rng = np.random.default_rng(20260925)
    raws = []
    ref_pca_rows = []
    ref_rd = []
    ref_rx = []
    for _ in range(4):
        tok = rng.normal(size=(core.CELLS, core.DINO_WIDTH))
        fg = rng.random(core.CELLS) < 0.55
        n = 96
        kp = rng.uniform(0.0, 255.999, size=(n, 2))
        scores = rng.uniform(0.05, 1.0, size=n)
        desc = core.l2_rows(rng.normal(size=(n, core.XFEAT_WIDTH)))
        raw = core.RawImageRepresentation(tok, fg, kp, scores, desc)
        raws.append(raw)
        ref_pca_rows.append(tok[fg])
        x, _, xa = core.xfeat_to_grid(kp, scores, desc)
        both = fg & xa
        if both.any():
            ref_rd.append(tok[both]); ref_rx.append(x[both])

    st = fast.build_cluster_training_stats("SYNTH::O00", raws)
    ref = np.concatenate(ref_pca_rows)
    assert st.pca_count == len(ref)
    assert np.allclose(st.pca_sum, ref.sum(axis=0), atol=1e-10)
    assert np.allclose(st.pca_gram, ref.T @ ref, atol=1e-9)
    if ref_rd:
        assert np.allclose(st.ridge_dino_tokens, np.concatenate(ref_rd))
        assert np.allclose(st.ridge_xfeat_cells, np.concatenate(ref_rx))


def test_stats_roundtrip_is_digest_and_provenance_bound():
    rng = np.random.default_rng(20260926)
    st = _stats_from_rows("SYNTH::O01", rng.normal(size=(200, core.DINO_WIDTH)))
    prov = {"source":"synthetic","core_blob":"frozen"}
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "stats.npz"
        meta = fast.save_cluster_training_stats(p, st, provenance=prov)
        got = fast.load_cluster_training_stats(p, expected_provenance=prov)
        assert got.digest() == st.digest() == meta["stats_digest"]
        failed = False
        try:
            fast.load_cluster_training_stats(p, expected_provenance={"source":"changed"})
        except RuntimeError:
            failed = True
        assert failed


def test_fast_backend_has_no_tall_svd():
    src = (Path(__file__).resolve().parent / "d3_b2_fast_train.py").read_text(encoding="utf-8")
    assert "np.linalg.svd" not in src
    assert "np.linalg.eigh" in src
    assert "SCIENTIFIC_EXECUTION_AUTHORIZED = False" in src
