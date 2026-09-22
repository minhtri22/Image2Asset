from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
TARGET = HERE / "d3_n2_p1_msp.py"
spec = importlib.util.spec_from_file_location("msp", TARGET)
m = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)


def test_exact_lock_constants_and_risk_categories():
    assert m.SPEC_DOC_BLOB == "da4f1131df91d99195390ae71a69a6f72bee0182"
    assert m.SPEC_LOCK_BLOB == "d9141be23d850a705b1fdfbbbcbd3987ec85aa37"
    assert m.SPEC_QA_BLOB == "744a14be5e3e3ca7b78ab258fcc6a5e091029b8b"
    assert m.REQUIRED_TRIMESH_VERSION == "4.0.5"
    assert m.RISK_REASONS == (
        "LOAD_OR_EMPTY", "NONFINITE_VERTEX", "ZERO_SCALE", "ISOLATED_VERTEX",
        "DEGENERATE_FACE", "DUPLICATE_FACE", "BOUNDARY_EDGE", "NONMANIFOLD_EDGE",
        "WINDING_CONFLICT", "ORPHAN_FRAGMENT",
    )
    assert m.SELF_INTERSECTION_STATUS == "NOT_MEASURED_V0"


def test_frozen_synthetic_suite_passes_and_repeats():
    a = m.run_synthetic_suite()
    b = m.run_synthetic_suite()
    assert a["checks_failed"] == 0
    assert a["verdict"] == "D3_N2_P1_SYNTHETIC_SUITE_PASS"
    assert m.canonical_json_bytes(a) == m.canonical_json_bytes(b)


def test_scene_traversal_is_lexicographic_and_transform_is_direct():
    s = trimesh.Scene()
    tri = trimesh.Trimesh(
        vertices=np.asarray([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]),
        faces=np.asarray([[0,1,2]]),
        process=False,
    )
    reflect_x = np.eye(4)
    reflect_x[0,0] = -1.0
    reflect_x[0,3] = 10.0
    translate_y = np.eye(4)
    translate_y[1,3] = 5.0
    s.add_geometry(tri.copy(), geom_name="geom_b", node_name="node_b", transform=reflect_x)
    s.add_geometry(tri.copy(), geom_name="geom_a", node_name="node_a", transform=translate_y)
    v, f, nodes = m.scene_to_arrays(s)
    assert [x["node_name"] for x in nodes] == ["node_a", "node_b"]
    assert np.array_equal(f, np.asarray([[0,1,2],[3,4,5]]))
    assert np.allclose(v[:3], np.asarray([[0.,5.,0.],[1.,5.,0.],[0.,6.,0.]]))
    assert np.allclose(v[3:], np.asarray([[10.,0.,0.],[9.,0.,0.],[10.,1.,0.]]))
    # Reflection must not silently reverse face indices.
    assert np.array_equal(f[1], np.asarray([3,4,5]))


def test_orientation_insensitive_duplicate_and_winding_conflict():
    v = np.asarray([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])
    dup = m.measure_arrays(v, np.asarray([[0,1,2],[2,1,0]]))
    assert dup["measurements"]["duplicate_face_count"] == 1
    assert dup["reasons"]["DUPLICATE_FACE"] is True

    winding = m.measure_arrays(v, np.asarray([[0,1,2],[0,1,3]]))
    assert winding["measurements"]["winding_conflict_edge_count"] == 1
    assert winding["reasons"]["WINDING_CONFLICT"] is True


def test_nonfinite_and_zero_scale_fail_closed():
    v = np.asarray([[0.,0.,0.],[1.,0.,0.],[np.nan,1.,0.]])
    f = np.asarray([[0,1,2]])
    r = m.measure_arrays(v, f)
    assert r["reasons"]["NONFINITE_VERTEX"] is True
    assert r["measurements"]["bbox_diagonal"] is None
    assert r["MSP_HARD_RISK"] == 1

    vz = np.zeros((3,3), dtype=np.float64)
    rz = m.measure_arrays(vz, f)
    assert rz["reasons"]["ZERO_SCALE"] is True
    assert rz["reasons"]["DEGENERATE_FACE"] is True


def test_empty_or_invalid_face_index_is_load_or_empty():
    r = m.measure_arrays(np.empty((0,3)), np.empty((0,3), dtype=np.int64))
    assert r["reasons"]["LOAD_OR_EMPTY"] is True
    assert r["MSP_HARD_RISK"] == 1
    r2 = m.measure_arrays(np.asarray([[0.,0.,0.]]), np.asarray([[0,1,2]], dtype=np.int64))
    assert r2["reasons"]["LOAD_OR_EMPTY"] is True
    assert r2["load_error"] is not None


def test_source_has_no_repair_or_scientific_execution_surface():
    src = TARGET.read_text(encoding="utf-8")
    assert 'force="scene", process=False' in src
    forbidden = ["process=True", "merge_vertices(", "fill_holes(", "fix_normals(", "remesh", "trimesh.repair"]
    for token in forbidden:
        assert token not in src
    # Current bounded implementation contains no spent-corpus resolver or label reader.
    for token in ["D3-A2", "D3-A3", "primary_review_labels", "assistant_review_diagnostic", "holdout100/"]:
        assert token not in src
