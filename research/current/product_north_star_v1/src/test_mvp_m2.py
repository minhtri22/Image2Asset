from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import trimesh

from mvp_m2_lib import (
    msp,
    relative_decision,
    repair_arrays,
    replace_link_or_copy,
    reset_render_case,
    transaction_is_safe,
)


def test_transactional_repair_keeps_safe_progress_without_worsening_topology():
    base = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
    v = np.asarray(base.vertices, dtype=np.float64)
    f = np.asarray(base.faces, dtype=np.int64)

    # Deliberately combine several defects. Transactional v0.1 is allowed
    # to commit safe operations and roll back unsafe ones independently.
    f2 = np.concatenate([f, f[[0]], np.asarray([[0, 0, 1]], dtype=np.int64)], axis=0)

    # Tiny disconnected tetrahedron should be a safe removable orphan.
    center = np.asarray([3.0, 3.0, 3.0])
    scale = 1e-4
    tv = center + scale * np.asarray(
        [[1, 1, 1], [-1, -1, 1], [-1, 1, -1], [1, -1, -1]],
        dtype=np.float64,
    )
    tf = np.asarray([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]], dtype=np.int64) + v.shape[0]
    vv = np.concatenate([v, tv], axis=0)
    ff = np.concatenate([f2, tf], axis=0)

    before = msp.measure_arrays(vv, ff)
    rv, rf, stats = repair_arrays(vv, ff)
    after = msp.measure_arrays(rv, rf)

    assert stats["changed"] is True
    assert len(stats["transactions"]) == 3
    assert [row["operation"] for row in stats["transactions"]] == [
        "REMOVE_TINY_COMPONENTS",
        "REMOVE_DUPLICATE_FACES",
        "REMOVE_DEGENERATE_FACES",
    ]

    # At least the independent tiny-orphan cleanup must survive.
    assert stats["removed_tiny_components"] >= 1
    assert after["measurements"]["tiny_component_count"] < before["measurements"]["tiny_component_count"]

    # Core transactional invariant: final topology never worsens on protected counts.
    for key in ("boundary_edge_count", "nonmanifold_edge_count", "winding_conflict_edge_count"):
        assert after["measurements"][key] <= before["measurements"][key], (
            key,
            before["measurements"][key],
            after["measurements"][key],
            stats["transactions"],
        )

    # A rejected transaction is expected behavior, not a test failure.
    for row in stats["transactions"]:
        if row["accepted"]:
            assert row["reason"] == "accepted_safe_improvement"
        else:
            assert row["reason"] in {"no_target_present", "rejected_topology_guard", "operator_error"}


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


def test_replace_link_or_copy_replaces_stale_derived_output():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        first = root / "first.bin"
        second = root / "second.bin"
        dst = root / "final" / "asset.bin"
        first.write_bytes(b"old")
        second.write_bytes(b"new")
        assert replace_link_or_copy(first, dst) in {"HARDLINK", "COPY"}
        mode = replace_link_or_copy(second, dst)
        assert mode in {"REPLACED_HARDLINK", "REPLACED_COPY"}
        assert dst.read_bytes() == b"new"
        assert replace_link_or_copy(second, dst) == "REUSED_EXISTING"


def test_reset_render_case_invalidates_existence_only_cache():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "neutral_renders"
        case_id = "case_a"
        case_dir = root / case_id
        case_dir.mkdir(parents=True)
        (case_dir / "d+0+0+1.png").write_bytes(b"stale")
        manifest = root.parent / f"{case_id}_render_manifest.json"
        manifest.write_text("[]", encoding="utf-8")
        result = reset_render_case(root, case_id)
        assert result == {"case_dir_removed": True, "manifest_removed": True}
        assert not case_dir.exists()
        assert not manifest.exists()
        result2 = reset_render_case(root, case_id)
        assert result2 == {"case_dir_removed": False, "manifest_removed": False}


TESTS = [
    test_transactional_repair_keeps_safe_progress_without_worsening_topology,
    test_relative_keep_when_structure_improves_and_shape_is_preserved,
    test_relative_reverts_on_visible_shape_drop,
    test_relative_reverts_on_new_structural_problem,
    test_noop_keeps_raw,
    test_transaction_guard_rejects_new_boundary_even_when_target_improves,
    test_replace_link_or_copy_replaces_stale_derived_output,
    test_reset_render_case_invalidates_existence_only_cache,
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