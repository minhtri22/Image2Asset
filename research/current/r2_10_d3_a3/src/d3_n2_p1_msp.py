from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

STAGE = "R2.10-D3-N2-P1-IMPLEMENTATION"
RESERVED_NAME = "MSP-HARD-RISK-v0"
SPEC_DOC_BLOB = "da4f1131df91d99195390ae71a69a6f72bee0182"
SPEC_LOCK_BLOB = "d9141be23d850a705b1fdfbbbcbd3987ec85aa37"
SPEC_QA_BLOB = "744a14be5e3e3ca7b78ab258fcc6a5e091029b8b"
REQUIRED_TRIMESH_VERSION = "4.0.5"
ZERO_SCALE_DIAG_MAX = 1e-12
TINY_COMPONENT_AREA_FRACTION_LT = 0.001
TINY_COMPONENT_FACE_FRACTION_LT = 0.01
SELF_INTERSECTION_STATUS = "NOT_MEASURED_V0"

RISK_REASONS = (
    "LOAD_OR_EMPTY",
    "NONFINITE_VERTEX",
    "ZERO_SCALE",
    "ISOLATED_VERTEX",
    "DEGENERATE_FACE",
    "DUPLICATE_FACE",
    "BOUNDARY_EDGE",
    "NONMANIFOLD_EDGE",
    "WINDING_CONFLICT",
    "ORPHAN_FRAGMENT",
)


def _empty_measurements() -> dict[str, Any]:
    return {
        "vertex_count": 0,
        "face_count": 0,
        "finite_vertex_count": 0,
        "isolated_vertex_count": 0,
        "bbox_diagonal": None,
        "repeated_index_face_count": 0,
        "zero_area_face_count": None,
        "duplicate_face_count": 0,
        "unique_edge_count": 0,
        "boundary_edge_count": 0,
        "manifold_edge_count": 0,
        "nonmanifold_edge_count": 0,
        "winding_conflict_edge_count": 0,
        "component_count": 0,
        "largest_component_area_fraction": None,
        "tiny_component_count": None,
        "tiny_component_total_area_fraction": None,
        "self_intersection_status": SELF_INTERSECTION_STATUS,
    }


def _reason_map() -> dict[str, bool]:
    return {name: False for name in RISK_REASONS}


def _finalize(measurements: dict[str, Any], reasons: dict[str, bool], *, load_error: str | None = None) -> dict[str, Any]:
    active = [name for name in RISK_REASONS if reasons[name]]
    return {
        "stage": STAGE,
        "family": RESERVED_NAME,
        "measurements": measurements,
        "reasons": reasons,
        "active_reasons": active,
        "reason_count": len(active),
        "MSP_HARD_RISK": 1 if active else 0,
        "load_error": load_error,
    }


def scene_to_arrays(scene: trimesh.Scene) -> tuple[np.ndarray, np.ndarray, list[dict[str, Any]]]:
    """Deterministically flatten geometry-bearing scene nodes without mesh repair/processing."""
    vertices_parts: list[np.ndarray] = []
    faces_parts: list[np.ndarray] = []
    nodes: list[dict[str, Any]] = []
    vertex_offset = 0

    node_names = sorted(str(n) for n in scene.graph.nodes_geometry)
    for node_name in node_names:
        transform, geometry_name = scene.graph[node_name]
        if geometry_name is None or geometry_name not in scene.geometry:
            continue
        geom = scene.geometry[geometry_name]
        if not isinstance(geom, trimesh.Trimesh):
            continue
        raw_v = np.asarray(geom.vertices, dtype=np.float64)
        raw_f = np.asarray(geom.faces, dtype=np.int64)
        if raw_v.ndim != 2 or raw_v.shape[1] != 3 or raw_f.ndim != 2 or raw_f.shape[1] != 3:
            continue
        if raw_v.shape[0] == 0 or raw_f.shape[0] == 0:
            continue

        # Apply the scene graph matrix directly to coordinates. Avoid Trimesh.apply_transform,
        # which may perform convenience behavior such as winding correction for reflections.
        matrix = np.asarray(transform, dtype=np.float64)
        if matrix.shape != (4, 4):
            raise ValueError(f"invalid scene transform for node {node_name}: {matrix.shape}")
        hv = np.concatenate([raw_v, np.ones((raw_v.shape[0], 1), dtype=np.float64)], axis=1)
        tv = (hv @ matrix.T)[:, :3]
        tf = raw_f.copy() + vertex_offset

        vertices_parts.append(tv)
        faces_parts.append(tf)
        nodes.append(
            {
                "node_name": node_name,
                "geometry_name": str(geometry_name),
                "vertex_count": int(raw_v.shape[0]),
                "face_count": int(raw_f.shape[0]),
            }
        )
        vertex_offset += int(raw_v.shape[0])

    if not vertices_parts or not faces_parts:
        return (
            np.empty((0, 3), dtype=np.float64),
            np.empty((0, 3), dtype=np.int64),
            nodes,
        )
    return np.concatenate(vertices_parts, axis=0), np.concatenate(faces_parts, axis=0), nodes


def load_glb_unprocessed(path: Path) -> tuple[np.ndarray, np.ndarray, list[dict[str, Any]]]:
    loaded = trimesh.load(path, force="scene", process=False)
    if isinstance(loaded, trimesh.Trimesh):
        scene = trimesh.Scene(loaded)
    elif isinstance(loaded, trimesh.Scene):
        scene = loaded
    else:
        raise TypeError(f"unsupported trimesh load type: {type(loaded)!r}")
    return scene_to_arrays(scene)


def _edge_tables(faces: np.ndarray) -> tuple[dict[tuple[int, int], list[tuple[int, int, int]]], int, int, int, int]:
    edge_incidents: dict[tuple[int, int], list[tuple[int, int, int]]] = defaultdict(list)
    for fi, (a0, b0, c0) in enumerate(faces.tolist()):
        a, b, c = int(a0), int(b0), int(c0)
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u <= v else (v, u)
            sign = 1 if u <= v else -1
            edge_incidents[key].append((fi, sign, u))

    boundary = manifold = nonmanifold = winding_conflict = 0
    for incidents in edge_incidents.values():
        n = len(incidents)
        if n == 1:
            boundary += 1
        elif n == 2:
            manifold += 1
            if incidents[0][1] == incidents[1][1]:
                winding_conflict += 1
        elif n > 2:
            nonmanifold += 1
    return edge_incidents, boundary, manifold, nonmanifold, winding_conflict


class _DisjointSet:
    def __init__(self, n: int):
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1


def _component_records(
    faces: np.ndarray,
    areas: np.ndarray,
    edge_incidents: dict[tuple[int, int], list[tuple[int, int, int]]],
) -> list[dict[str, Any]]:
    n_faces = int(faces.shape[0])
    if n_faces == 0:
        return []
    dsu = _DisjointSet(n_faces)
    for incidents in edge_incidents.values():
        face_ids = sorted({int(x[0]) for x in incidents})
        if len(face_ids) > 1:
            anchor = face_ids[0]
            for fi in face_ids[1:]:
                dsu.union(anchor, fi)

    groups: dict[int, list[int]] = defaultdict(list)
    for fi in range(n_faces):
        groups[dsu.find(fi)].append(fi)

    total_area = float(np.sum(np.maximum(areas, 0.0)))
    rows: list[dict[str, Any]] = []
    for fis in groups.values():
        idx = np.asarray(fis, dtype=np.int64)
        area = float(np.sum(np.maximum(areas[idx], 0.0)))
        face_count = len(fis)
        unique_vertices = int(np.unique(faces[idx].reshape(-1)).size)
        area_fraction = 0.0 if total_area <= 0.0 else area / total_area
        face_fraction = face_count / n_faces
        rows.append(
            {
                "min_face_index": int(min(fis)),
                "face_count": int(face_count),
                "unique_vertex_count": unique_vertices,
                "surface_area": area,
                "area_fraction": float(area_fraction),
                "face_fraction": float(face_fraction),
            }
        )
    rows.sort(key=lambda r: (-r["surface_area"], -r["face_count"], r["min_face_index"]))
    return rows


def measure_arrays(vertices: np.ndarray, faces: np.ndarray) -> dict[str, Any]:
    v = np.asarray(vertices, dtype=np.float64)
    f = np.asarray(faces, dtype=np.int64)
    if v.ndim != 2 or v.shape[1:] != (3,) or f.ndim != 2 or f.shape[1:] != (3,):
        raise ValueError("expected vertices Nx3 and faces Mx3")

    measurements = _empty_measurements()
    reasons = _reason_map()
    measurements["vertex_count"] = int(v.shape[0])
    measurements["face_count"] = int(f.shape[0])

    if v.shape[0] == 0 or f.shape[0] == 0:
        reasons["LOAD_OR_EMPTY"] = True
        return _finalize(measurements, reasons)

    if int(f.min()) < 0 or int(f.max()) >= v.shape[0]:
        reasons["LOAD_OR_EMPTY"] = True
        return _finalize(measurements, reasons, load_error="face index outside vertex array")

    finite_vertex_mask = np.isfinite(v).all(axis=1)
    finite_vertex_count = int(finite_vertex_mask.sum())
    measurements["finite_vertex_count"] = finite_vertex_count
    nonfinite = finite_vertex_count != int(v.shape[0])
    reasons["NONFINITE_VERTEX"] = nonfinite

    referenced = np.zeros(v.shape[0], dtype=bool)
    referenced[np.unique(f.reshape(-1))] = True
    isolated_count = int((~referenced).sum())
    measurements["isolated_vertex_count"] = isolated_count
    reasons["ISOLATED_VERTEX"] = isolated_count > 0

    repeated_mask = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 2] == f[:, 0])
    repeated_count = int(repeated_mask.sum())
    measurements["repeated_index_face_count"] = repeated_count

    face_keys = [tuple(sorted(map(int, row))) for row in f.tolist()]
    seen: Counter[tuple[int, int, int]] = Counter()
    duplicate_count = 0
    for key in face_keys:
        if seen[key] > 0:
            duplicate_count += 1
        seen[key] += 1
    measurements["duplicate_face_count"] = int(duplicate_count)
    reasons["DUPLICATE_FACE"] = duplicate_count > 0

    edge_incidents, boundary, manifold, nonmanifold, winding_conflict = _edge_tables(f)
    measurements["unique_edge_count"] = len(edge_incidents)
    measurements["boundary_edge_count"] = int(boundary)
    measurements["manifold_edge_count"] = int(manifold)
    measurements["nonmanifold_edge_count"] = int(nonmanifold)
    measurements["winding_conflict_edge_count"] = int(winding_conflict)
    reasons["BOUNDARY_EDGE"] = boundary > 0
    reasons["NONMANIFOLD_EDGE"] = nonmanifold > 0
    reasons["WINDING_CONFLICT"] = winding_conflict > 0

    if nonfinite:
        reasons["DEGENERATE_FACE"] = repeated_count > 0
        return _finalize(measurements, reasons)

    bbox_min = np.min(v, axis=0)
    bbox_max = np.max(v, axis=0)
    D = float(np.linalg.norm(bbox_max - bbox_min))
    measurements["bbox_diagonal"] = D
    reasons["ZERO_SCALE"] = D <= ZERO_SCALE_DIAG_MAX
    eps_area = max(D * D * 1e-12, 1e-18)

    tri = v[f]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    zero_area_count = int((areas <= eps_area).sum())
    measurements["zero_area_face_count"] = zero_area_count
    reasons["DEGENERATE_FACE"] = repeated_count > 0 or zero_area_count > 0

    components = _component_records(f, areas, edge_incidents)
    measurements["component_count"] = len(components)
    measurements["largest_component_area_fraction"] = float(components[0]["area_fraction"]) if components else None
    tiny = [
        c
        for c in components
        if c["area_fraction"] < TINY_COMPONENT_AREA_FRACTION_LT
        and c["face_fraction"] < TINY_COMPONENT_FACE_FRACTION_LT
    ]
    measurements["tiny_component_count"] = len(tiny)
    measurements["tiny_component_total_area_fraction"] = float(sum(c["area_fraction"] for c in tiny))
    reasons["ORPHAN_FRAGMENT"] = len(tiny) > 0

    return _finalize(measurements, reasons)


def measure_glb(path: Path) -> dict[str, Any]:
    try:
        vertices, faces, nodes = load_glb_unprocessed(Path(path))
    except Exception as exc:
        measurements = _empty_measurements()
        reasons = _reason_map()
        reasons["LOAD_OR_EMPTY"] = True
        result = _finalize(measurements, reasons, load_error=f"{type(exc).__name__}: {exc}")
        result["scene_nodes"] = []
        return result
    result = measure_arrays(vertices, faces)
    result["scene_nodes"] = nodes
    return result


def _fresh_base() -> trimesh.Trimesh:
    return trimesh.creation.icosphere(subdivisions=3, radius=1.0)


def _arrays(mesh: trimesh.Trimesh) -> tuple[np.ndarray, np.ndarray]:
    return np.asarray(mesh.vertices, dtype=np.float64).copy(), np.asarray(mesh.faces, dtype=np.int64).copy()


def _append(vertices: np.ndarray, faces: np.ndarray, new_vertices: np.ndarray, new_faces: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    offset = int(vertices.shape[0])
    return (
        np.concatenate([vertices, np.asarray(new_vertices, dtype=np.float64)], axis=0),
        np.concatenate([faces, np.asarray(new_faces, dtype=np.int64) + offset], axis=0),
    )


def synthetic_mutation(case_id: str) -> tuple[np.ndarray, np.ndarray]:
    mesh = _fresh_base()
    v, f = _arrays(mesh)
    if case_id == "BASELINE":
        return v, f
    if case_id == "I1_ISOLATED_VERTEX":
        return np.concatenate([v, np.asarray([[3.0, 3.0, 3.0]])], axis=0), f
    if case_id == "I2_REPEATED_INDEX_DEGENERATE_FACE":
        return v, np.concatenate([f, np.asarray([[0, 0, 1]], dtype=np.int64)], axis=0)
    if case_id == "I3_DUPLICATE_FACE":
        return v, np.concatenate([f, f[[0]].copy()], axis=0)
    if case_id == "I4_BOUNDARY_HOLE":
        return v, np.delete(f, 0, axis=0)
    if case_id == "I5_NONMANIFOLD_EDGE":
        edge_incidents, *_ = _edge_tables(f)
        eligible = sorted(key for key, inc in edge_incidents.items() if len(inc) == 2)
        if not eligible:
            raise RuntimeError("synthetic base has no incidence-2 edge")
        edge = eligible[0]
        incidents = edge_incidents[edge]
        first_face_index = min(int(x[0]) for x in incidents)
        tri_face = f[first_face_index].tolist()
        directed = [(tri_face[0], tri_face[1]), (tri_face[1], tri_face[2]), (tri_face[2], tri_face[0])]
        chosen_directed = next((e for e in directed if tuple(sorted(e)) == edge), None)
        if chosen_directed is None:
            raise RuntimeError("chosen synthetic edge absent from incident face")
        u, w = map(int, chosen_directed)
        bbox_min, bbox_max = np.min(v, axis=0), np.max(v, axis=0)
        D = float(np.linalg.norm(bbox_max - bbox_min))
        center = (bbox_min + bbox_max) / 2.0
        midpoint = (v[edge[0]] + v[edge[1]]) / 2.0
        direction = midpoint - center
        norm = float(np.linalg.norm(direction))
        if norm <= 1e-12:
            unit = np.asarray([0.0, 0.0, 1.0])
        else:
            unit = direction / norm
        new_vertex = midpoint + 0.05 * D * unit
        nv = np.concatenate([v, new_vertex.reshape(1, 3)], axis=0)
        nf = np.concatenate([f, np.asarray([[u, w, v.shape[0]]], dtype=np.int64)], axis=0)
        return nv, nf
    if case_id == "I6_WINDING_CONFLICT":
        out = f.copy()
        out[0] = out[0][::-1]
        return v, out
    if case_id == "I7_TINY_ORPHAN_COMPONENT":
        bbox_min, bbox_max = np.min(v, axis=0), np.max(v, axis=0)
        D = float(np.linalg.norm(bbox_max - bbox_min))
        center = bbox_max + np.asarray([0.10 * D, 0.10 * D, 0.10 * D])
        edge_length = 1e-3 * D
        s = edge_length / (2.0 * math.sqrt(2.0))
        local = s * np.asarray(
            [[1.0, 1.0, 1.0], [-1.0, -1.0, 1.0], [-1.0, 1.0, -1.0], [1.0, -1.0, -1.0]],
            dtype=np.float64,
        )
        tv = local + center
        tf = np.asarray([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]], dtype=np.int64)
        # Ensure deterministic outward winding for the synthetic closed tetrahedron.
        for i in range(tf.shape[0]):
            pts = tv[tf[i]]
            normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            face_center = pts.mean(axis=0)
            if float(np.dot(normal, face_center - center)) < 0.0:
                tf[i] = tf[i][[0, 2, 1]]
        return _append(v, f, tv, tf)
    raise ValueError(f"unknown synthetic case: {case_id}")


SYNTHETIC_CASES = (
    "BASELINE",
    "I1_ISOLATED_VERTEX",
    "I2_REPEATED_INDEX_DEGENERATE_FACE",
    "I3_DUPLICATE_FACE",
    "I4_BOUNDARY_HOLE",
    "I5_NONMANIFOLD_EDGE",
    "I6_WINDING_CONFLICT",
    "I7_TINY_ORPHAN_COMPONENT",
)


def run_synthetic_suite() -> dict[str, Any]:
    cases: dict[str, Any] = {}
    for case_id in SYNTHETIC_CASES:
        v, f = synthetic_mutation(case_id)
        cases[case_id] = measure_arrays(v, f)

    base = cases["BASELINE"]
    checks: list[dict[str, Any]] = []

    def check(name: str, ok: bool) -> None:
        checks.append({"check": name, "result": "PASS" if ok else "FAIL"})

    check("baseline_no_active_reason", base["reason_count"] == 0)
    check("baseline_hard_risk_zero", base["MSP_HARD_RISK"] == 0)

    i1 = cases["I1_ISOLATED_VERTEX"]
    check("I1_isolated_count_increases", i1["measurements"]["isolated_vertex_count"] > base["measurements"]["isolated_vertex_count"])
    check("I1_reason", i1["reasons"]["ISOLATED_VERTEX"] and i1["MSP_HARD_RISK"] == 1)

    i2 = cases["I2_REPEATED_INDEX_DEGENERATE_FACE"]
    check("I2_repeated_increases", i2["measurements"]["repeated_index_face_count"] > base["measurements"]["repeated_index_face_count"])
    check("I2_zero_area_nondecreasing", i2["measurements"]["zero_area_face_count"] >= base["measurements"]["zero_area_face_count"])
    check("I2_reason", i2["reasons"]["DEGENERATE_FACE"] and i2["MSP_HARD_RISK"] == 1)

    i3 = cases["I3_DUPLICATE_FACE"]
    check("I3_duplicate_increases", i3["measurements"]["duplicate_face_count"] > base["measurements"]["duplicate_face_count"])
    check("I3_reason", i3["reasons"]["DUPLICATE_FACE"] and i3["MSP_HARD_RISK"] == 1)

    i4 = cases["I4_BOUNDARY_HOLE"]
    check("I4_boundary_increases", i4["measurements"]["boundary_edge_count"] > base["measurements"]["boundary_edge_count"])
    check("I4_reason", i4["reasons"]["BOUNDARY_EDGE"] and i4["MSP_HARD_RISK"] == 1)

    i5 = cases["I5_NONMANIFOLD_EDGE"]
    check("I5_nonmanifold_increases", i5["measurements"]["nonmanifold_edge_count"] > base["measurements"]["nonmanifold_edge_count"])
    check("I5_reason", i5["reasons"]["NONMANIFOLD_EDGE"] and i5["MSP_HARD_RISK"] == 1)

    i6 = cases["I6_WINDING_CONFLICT"]
    check("I6_winding_increases", i6["measurements"]["winding_conflict_edge_count"] > base["measurements"]["winding_conflict_edge_count"])
    check("I6_reason", i6["reasons"]["WINDING_CONFLICT"] and i6["MSP_HARD_RISK"] == 1)

    i7 = cases["I7_TINY_ORPHAN_COMPONENT"]
    check("I7_component_plus_one", i7["measurements"]["component_count"] == base["measurements"]["component_count"] + 1)
    check("I7_tiny_increases", i7["measurements"]["tiny_component_count"] > base["measurements"]["tiny_component_count"])
    check("I7_reason", i7["reasons"]["ORPHAN_FRAGMENT"] and i7["MSP_HARD_RISK"] == 1)

    failed = [c for c in checks if c["result"] != "PASS"]
    return {
        "stage": STAGE,
        "runtime": {"trimesh": trimesh.__version__, "numpy": np.__version__},
        "cases": cases,
        "checks": checks,
        "checks_passed": len(checks) - len(failed),
        "checks_failed": len(failed),
        "verdict": "D3_N2_P1_SYNTHETIC_SUITE_PASS" if not failed else "D3_N2_P1_SYNTHETIC_SUITE_FAIL",
        "scientific_mesh_execution_performed": False,
        "spent_labels_read": False,
        "holdout_accessed": False,
    }


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="D3-N2-P1 MSP bounded implementation utility")
    ap.add_argument("--synthetic-only", action="store_true", help="run only the frozen label-free I1..I7 suite")
    ap.add_argument("--output", type=Path, default=None)
    args = ap.parse_args()
    if not args.synthetic_only:
        raise SystemExit("Only --synthetic-only is authorized at the current governance boundary")
    first = run_synthetic_suite()
    second = run_synthetic_suite()
    deterministic = canonical_json_bytes(first) == canonical_json_bytes(second)
    report = {
        "stage": STAGE,
        "synthetic_first": first,
        "synthetic_repeat_identical": deterministic,
        "verdict": "D3_N2_P1_ZERO_SCIENCE_IMPLEMENTATION_QA_PASS"
        if first["checks_failed"] == 0 and deterministic
        else "D3_N2_P1_ZERO_SCIENCE_IMPLEMENTATION_QA_FAIL",
        "scientific_mesh_execution_performed": False,
        "spent_labels_read": False,
        "holdout100": "SEALED",
    }
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    if report["verdict"].endswith("FAIL"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
