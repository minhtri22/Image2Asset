from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import trimesh

from mvp_m2_lib import msp, relative_decision, repair_arrays, transaction_is_safe


def test_repair_removes_duplicate_degenerate_and_tiny_orphan():
    base = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
    v = np.asarray(base.vertices, dtype=np.float64)
    f = np.asarray(base.faces, dtype=np.int64)

    # duplicate + repeated-index face
    f2 = np.concatenate([f, f[[0]], np.asarray([[0, 0, 1]], dtype=np.int64)], axis=0)

    # tiny disconnected tetrahedron
    center = np.asarray([3.0, 3.0, 3.0])
    s = 1e-4
    tv = center + s * np.asarray([[1,1,1],[-1,-1,1],[-1,1,-1],[1,-1,-1]], dtype=np.float64)
    tf = np.asarray([[0,2,1],[0,1,3],[0,3,2],[1,2,3]], dtype=np.int64) + v.shape[0]
    vv = np.concatenate([v, tv], axis=0)
    ff = np.concatenate([f2, tf], axis=0)

    before = msp.measure_arrays(vv, ff)
    rv, rf, stats = repair_arrays(vv, ff)
    after = msp.measure_arrays(rv, rf)

    assert stats["changed"] is True
    assert stats["removed_duplicate_faces"] >= 1
    assert stats["removed_repeated_index_faces"] >= 1
    assert stats["removed_tiny_components"] >= 1
    assert after["measurements"]["duplicate_face_count"] < before["measurements"]["duplicate_face_count"]
    assert after["measurements"]["repeated_index_face_count"] < before["measurements"]["repeated_index_face_count"]
    assert after["measurements"]["tiny_component_count"] < before["measurements"]["tiny_component_count"]


def test_relative_keep_when_structure_improves_and_shape_is_preserved():
    repair = {
        "status": "REPAIR_CANDIDATE_READY",
        "repair_changed": True,
        "raw_msp": {
            "active_reasons": ["DUPLICATE_FACE"],
            "reason_count": 1,
            "measurements": {
                "duplicate_face_count": 3,
                "isolated_vertex_count": 0,
                "repeated_index_face_count": 0,
                "zero_area_face_count": 0,
                "tiny_component_count": 0,
                "boundary_edge_count": 0,
                "nonmanifold_edge_count": 0,
                "winding_conflict_edge_count": 0,
            },
        },
        "repaired_msp": {
            "active_reasons": [],
            "reason_count": 0,
            "measurements": {
                "duplicate_face_count": 0,
                "isolated_vertex_count": 0,
                "repeated_index_face_count": 0,
                "zero_area_face_count": 0,
                "tiny_component_count": 0,
                "boundary_edge_count": 0,
                "nonmanifold_edge_count": 0,
                "winding_conflict_edge_count": 0,
            },
        },
    }
    d = relative_decision(repair, {"G": 0.70}, {"G": 0.69})
    assert d["decision"] == "KEEP_REPAIRED"


def test_relative_reverts_on_visible_shape_drop():
    repair = {
        "status": "REPAIR_CANDIDATE_READY",
        "repair_changed": True,
        "raw_msp": {
            "active_reasons": ["ORPHAN_FRAGMENT"],
            "reason_count": 1,
            "measurements": {
                "tiny_component_count": 1,
                "duplicate_face_count": 0,
                "isolated_vertex_count": 0,
                "repeated_index_face_count": 0,
                "zero_area_face_count": 0,
                "boundary_edge_count": 0,
                "nonmanifold_edge_count": 0,
                "winding_conflict_edge_count": 0,
            },
        },
        "repaired_msp": {
            "active_reasons": [],
            "reason_count": 0,
            "measurements": {
                "tiny_component_count": 0,
                "duplicate_face_count": 0,
                "isolated_vertex_count": 0,
                "repeated_index_face_count": 0,
                "zero_area_face_count": 0,
                "boundary_edge_count": 0,
                "nonmanifold_edge_count": 0,
                "winding_conflict_edge_count": 0,
            },
        },
    }
    d = relative_decision(repair, {"G": 0.70}, {"G": 0.60})
    assert d["decision"] == "REVERT_RAW"


def test_relative_reverts_on_new_structural_problem():
    repair = {
        "status": "REPAIR_CANDIDATE_READY",
        "repair_changed": True,
        "raw_msp": {
            "active_reasons": ["DUPLICATE_FACE"],
            "reason_count": 1,
            "measurements": {
                "duplicate_face_count": 1,
                "isolated_vertex_count": 0,
                "repeated_index_face_count": 0,
                "zero_area_face_count": 0,
                "tiny_component_count": 0,
                "boundary_edge_count": 0,
                "nonmanifold_edge_count": 0,
                "winding_conflict_edge_count": 0,
            },
        },
        "repaired_msp": {
            "active_reasons": ["BOUNDARY_EDGE"],
            "reason_count": 1,
            "measurements": {
                "duplicate_face_count": 0,
                "isolated_vertex_count": 0,
                "repeated_index_face_count": 0,
                "zero_area_face_count": 0,
                "tiny_component_count": 0,
                "boundary_edge_count": 4,
                "nonmanifold_edge_count": 0,
                "winding_conflict_edge_count": 0,
            },
        },
    }
    d = relative_decision(repair, {"G": 0.70}, {"G": 0.70})
    assert d["decision"] == "REVERT_RAW"


def test_noop_keeps_raw():
    repair = {
        "status": "REPAIR_CANDIDATE_READY",
        "repair_changed": False,
        "raw_msp": {"active_reasons": [], "reason_count": 0, "measurements": {}},
        "repaired_msp": {"active_reasons": [], "reason_count": 0, "measurements": {}},
    }
    d = relative_decision(repair, {"G": 0.5}, {"G": 0.5})
    assert d["decision"] == "KEEP_RAW_NOOP"


def test_transaction_guard_rejects_new_boundary_even_when_target_improves():
    before = {
        "active_reasons": ["DEGENERATE_FACE"],
        "measurements": {
            "zero_area_face_count": 5,
            "repeated_index_face_count": 0,
            "boundary_edge_count": 0,
            "nonmanifold_edge_count": 0,
            "winding_conflict_edge_count": 0,
        },
    }
    after = {
        "active_reasons": ["BOUNDARY_EDGE"],
        "measurements": {
            "zero_area_face_count": 0,
            "repeated_index_face_count": 0,
            "boundary_edge_count": 13,
            "nonmanifold_edge_count": 0,
            "winding_conflict_edge_count": 0,
        },
    }
    safe, detail = transaction_is_safe(before, after, ("zero_area_face_count", "repeated_index_face_count"))
    assert safe is False
    assert "BOUNDARY_EDGE" in detail["new_active_reasons"]
    assert detail["worsened_protected_counts"]["boundary_edge_count"]["after"] == 13

TESTS = [
    test_repair_removes_duplicate_degenerate_and_tiny_orphan,
    test_relative_keep_when_structure_improves_and_shape_is_preserved,
    test_relative_reverts_on_visible_shape_drop,
    test_relative_reverts_on_new_structural_problem,
    test_noop_keeps_raw,
    test_transaction_guard_rejects_new_boundary_even_when_target_improves,
]


if __name__ == "__main__":
    failed = []
    for test in TESTS:
        try:
            test()
            print("PASS", test.__name__)
        except Exception as exc:
            failed.append((test.__name__, repr(exc)))
            print("FAIL", test.__name__, exc)
    print("SUMMARY", len(TESTS) - len(failed), "pass", len(failed), "fail")
    raise SystemExit(1 if failed else 0)

