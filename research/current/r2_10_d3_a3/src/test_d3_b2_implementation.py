from __future__ import annotations

import importlib.util
import json
import math
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent

def _load(name, path):
    import sys
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

c = _load("d3_b2_core", HERE / "d3_b2_core.py")
import sys
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
a = _load("d3_b2_adapters", HERE / "d3_b2_adapters.py")


def _raw(rng, foreground_count=120, keypoints=180):
    toks = rng.normal(size=(c.CELLS, c.DINO_WIDTH))
    fg = np.zeros(c.CELLS, dtype=bool)
    fg[:foreground_count] = True
    kp = rng.uniform(0.0, 256.0, size=(keypoints, 2))
    qs = rng.uniform(0.05, 1.0, size=(keypoints,))
    desc = rng.normal(size=(keypoints, c.XFEAT_WIDTH))
    return c.RawImageRepresentation(toks, fg, kp, qs, desc)


def test_frozen_constants_and_no_science_flag():
    assert c.GRID == 14
    assert c.CELLS == 196
    assert c.DINO_WIDTH == 768
    assert c.BRANCH_WIDTH == 64
    assert c.XFEAT_WIDTH == 64
    assert c.FUSED_WIDTH == 128
    assert c.MAX_XFEAT == 1024
    assert c.RIDGE_LAMBDA == 1e-3
    assert c.VIEWS_PER_CASE == 26
    assert len(c.VIEW_IDS) == 26
    assert c.SCIENTIFIC_EXECUTION_AUTHORIZED is False


def test_pca64_rank_sign_transform_determinism():
    rng = np.random.default_rng(11)
    x = rng.normal(size=(180, 768))
    p1 = c.fit_pca64(x)
    p2 = c.fit_pca64(x.copy())
    assert p1.mean.shape == (768,)
    assert p1.components.shape == (64, 768)
    assert np.array_equal(p1.mean, p2.mean)
    assert np.array_equal(p1.components, p2.components)
    assert p1.digest() == p2.digest()
    for row in p1.components:
        a = np.abs(row)
        pivot = int(np.flatnonzero(a == a.max())[0])
        assert row[pivot] > 0

    bad = False
    try:
        c.fit_pca64(np.ones((80, 768)))
    except ValueError:
        bad = True
    assert bad

    toks = rng.normal(size=(196, 768))
    fg = np.zeros(196, dtype=bool)
    fg[:101] = True
    z = c.transform_dino(toks, fg, p1)
    assert z.shape == (196, 64)
    assert np.allclose(np.linalg.norm(z[fg], axis=1), 1.0)
    assert np.array_equal(z[~fg], np.zeros_like(z[~fg]))


def test_csp14_and_xfeat_aggregation_guards():
    rng = np.random.default_rng(12)
    assert c.csp14_cell_index(0, 0) == 0
    assert c.csp14_cell_index(128, 128) == 105
    assert c.csp14_cell_index(256, 256) == 195

    for xy in [(-0.1, 2), (2, -0.1), (256.1, 1), (1, 256.1), (np.nan, 1)]:
        failed = False
        try:
            c.csp14_cell_index(*xy)
        except ValueError:
            failed = True
        assert failed

    kp = np.asarray([[0.,0.], [1.,1.], [128.,128.], [256.,256.]])
    qs = np.asarray([0.2, 0.8, 0.5, 0.6])
    desc = rng.normal(size=(4, 64))
    x, g, active = c.xfeat_to_grid(kp, qs, desc)
    assert x.shape == (196, 64)
    assert g.shape == (196,)
    assert active.shape == (196,)
    assert active.sum() == 3
    assert math.isclose(g[0], 0.8)
    assert math.isclose(g[105], 0.5)
    assert math.isclose(g[195], 0.6)
    assert np.allclose(np.linalg.norm(x[active], axis=1), 1.0)

    bad = False
    try:
        c.xfeat_to_grid(
            np.zeros((1025,2)),
            np.ones(1025),
            np.ones((1025,64)),
        )
    except ValueError:
        bad = True
    assert bad


def test_fold_local_pca_and_ridge_from_raw_images():
    rng = np.random.default_rng(13)
    raws = [_raw(rng, foreground_count=110 + (i % 20), keypoints=160) for i in range(6)]
    pca = c.fit_fold_pca(raws)
    ridge = c.fit_fold_ridge(raws, pca)
    assert pca.components.shape == (64, 768)
    assert ridge.matrix.shape == (64, 64)
    assert len(pca.digest()) == 64
    assert len(ridge.digest()) == 64


def test_abc_math_and_scoring():
    rng = np.random.default_rng(14)
    train = rng.normal(size=(180, 768))
    pca = c.fit_pca64(train)
    raw = _raw(rng, foreground_count=130, keypoints=190)
    can = c.canonicalize_image(raw, pca)

    d = c.l2_rows(rng.normal(size=(300,64)))
    true_w = rng.normal(scale=0.05, size=(64,64))
    x = d @ true_w
    ridge = c.fit_ridge64(d, x)
    assert np.linalg.norm(x - d @ ridge.matrix) < np.linalg.norm(x) * 0.01

    fa, aa = c.fused_tokens(can, "A")
    fb, ab = c.fused_tokens(can, "B")
    fc, ac = c.fused_tokens(can, "C", ridge)
    for f, active in [(fa, aa), (fb, ab), (fc, ac)]:
        assert f.shape == (196, 128)
        assert np.allclose(np.linalg.norm(f[active], axis=1), 1.0)
    both = can.dino_active & can.xfeat_active
    assert both.any()
    assert not np.allclose(fa[both], fb[both])

    assert math.isclose(
        c.symmetric_nn_view_score(fa, aa, fa, aa),
        1.0,
        abs_tol=1e-12,
    )

    renders = {vid: can for vid in c.VIEW_IDS}
    score, best, view_scores = c.score_case_views(can, renders, "A")
    assert math.isclose(score, 1.0, abs_tol=1e-12)
    assert best == sorted(c.VIEW_IDS)[0]
    assert len(view_scores) == 26



def test_abc_fused_mechanisms_are_distinct_on_synthetic_input():
    rng = np.random.default_rng(1401)
    pca = c.fit_pca64(rng.normal(size=(180, 768)))
    raw = _raw(rng, foreground_count=132, keypoints=210)
    can = c.canonicalize_image(raw, pca)

    # Fixed non-zero synthetic ridge makes the C residual path observable.
    ridge = c.Ridge64(np.eye(64, dtype=np.float64) * 0.35)
    fa, aa = c.fused_tokens(can, "A")
    fb, ab = c.fused_tokens(can, "B")
    fc, ac = c.fused_tokens(can, "C", ridge)

    assert np.array_equal(aa, ab)
    assert np.array_equal(aa, ac)
    assert not np.allclose(fa[aa], fb[ab])
    assert not np.allclose(fa[aa], fc[ac])
    assert not np.allclose(fb[ab], fc[ac])


def test_loocv_leakage_guards():
    clusters = [f"C{i:02d}" for i in range(20)]
    folds = c.leave_one_cluster_out(clusters)
    assert len(folds) == 20
    for held, train in folds:
        assert held not in train
        assert len(train) == 19

    held, train = folds[0]
    records = []
    for x in train:
        records.append({"cohort": "SYNTH", "object_id": x})
    declared = tuple(c.cluster_id("SYNTH", x) for x in train)
    held_declared = c.cluster_id("SYNTH", held)
    c.assert_fold_excludes_heldout(held_declared, declared, records)

    leaked = list(records) + [{"cohort": "SYNTH", "object_id": held}]
    failed = False
    try:
        c.assert_fold_excludes_heldout(held_declared, declared, leaked)
    except ValueError:
        failed = True
    assert failed


def test_score_freeze_exact200_and_label_guard():
    rows = c.synthetic_score_rows()
    planes = {}
    for offset, key in enumerate(("A","B","C","CONTROL")):
        plane = [dict(r) for r in rows]
        for i, row in enumerate(plane):
            row["score"] = float(row["score"]) + offset * 1e-6 * (i + 1)
        planes[key] = plane
    digests = {
        f"SYNTH::O{i:02d}": {
            "pca_sha256": f"{i:064x}"[-64:],
            "ridge_sha256": f"{i+100:064x}"[-64:],
        }
        for i in range(20)
    }
    with tempfile.TemporaryDirectory() as td:
        out = c.freeze_score_planes(
            Path(td),
            planes,
            digests,
            {"mode": "SYNTHETIC_ONLY", "scientific_execution": False},
        )
        assert out["case_count"] == 200
        assert set(out["planes"]) == {"A","B","C","CONTROL"}
        assert len({meta["sha256"] for meta in out["planes"].values()}) == 4
        assert (Path(td) / "d3_b2_score_freeze.json").is_file()
        for meta in out["planes"].values():
            assert len(meta["sha256"]) == 64
            assert meta["rows"] == 200

    contaminated = [dict(r) for r in rows]
    contaminated[0]["review_label"] = "x"
    failed = False
    try:
        c.assert_score_plane_label_free(contaminated)
    except ValueError:
        failed = True
    assert failed


def test_adapter_source_is_corpus_agnostic_and_pre_scalar_only():
    src = (HERE / "d3_b2_adapters.py").read_text(encoding="utf-8")
    for forbidden in [
        "primary_review_labels",
        "assistant_review_diagnostic",
        "private_mapping.json",
        "holdout100/",
        "evidence/r2_10/d3",
        "m1_manifest",
        "render_root",
    ]:
        assert forbidden not in src
    assert "last_hidden_state[0, 1:]" in src
    assert 'out["keypoints"]' in src
    assert 'out["scores"]' in src
    assert 'out["descriptors"]' in src
    assert "candidate_view_score" not in src
    assert "mutual_nn_no_cutoff" not in src


def test_core_source_has_no_scientific_resolver_or_outcome_evaluator():
    src = (HERE / "d3_b2_core.py").read_text(encoding="utf-8")
    for forbidden in [
        "primary_review_labels",
        "assistant_review_diagnostic",
        "private_mapping.json",
        "holdout100/",
        "ordinal_pairwise_concordance",
        "bootstrap",
        "permutation",
        "AUC",
    ]:
        assert forbidden not in src
    assert "SCIENTIFIC_EXECUTION_AUTHORIZED = False" in src


def test_adapter_output_validators_synthetic_only():
    rng = np.random.default_rng(15)
    dt = rng.normal(size=(196,768))
    fg = np.zeros(196,dtype=bool); fg[:80]=True
    dt2, fg2 = a.validate_dino_representation(dt, fg)
    assert dt2.shape == (196,768)
    assert fg2.shape == (196,)

    kp = rng.uniform(0,256,size=(32,2))
    qs = rng.uniform(0.05,1.0,size=32)
    desc = rng.normal(size=(32,64))
    k2,q2,d2 = a.validate_xfeat_representation(kp,qs,desc)
    assert k2.shape == (32,2)
    assert q2.shape == (32,)
    assert d2.shape == (32,64)

    bad=False
    try:
        a.validate_xfeat_representation(kp, np.zeros(32), desc)
    except RuntimeError:
        bad=True
    assert bad

    bad=False
    try:
        a.validate_dino_representation(np.zeros((195,768)), fg)
    except RuntimeError:
        bad=True
    assert bad