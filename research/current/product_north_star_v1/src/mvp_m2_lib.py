from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import shutil
from pathlib import Path
from typing import Any

import numpy as np
import trimesh
from PIL import Image

HERE = Path(__file__).resolve().parent
PROGRAM = HERE.parent
REPO = PROGRAM.parents[2]
MSP_PATH = REPO / "research/current/r2_10_d3_a3/src/d3_n2_p1_msp.py"

_spec = importlib.util.spec_from_file_location("product_ns_msp", MSP_PATH)
msp = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(msp)

TINY_COMPONENT_AREA_FRACTION_LT = float(msp.TINY_COMPONENT_AREA_FRACTION_LT)
TINY_COMPONENT_FACE_FRACTION_LT = float(msp.TINY_COMPONENT_FACE_FRACTION_LT)
SCPC_MAX_DROP = 0.03

VIEW_IDS = [
    f"d{x:+d}{y:+d}{z:+d}"
    for x in (-1, 0, 1)
    for y in (-1, 0, 1)
    for z in (-1, 0, 1)
    if (x, y, z) != (0, 0, 0)
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def link_or_copy(src: Path, dst: Path) -> str:
    src, dst = Path(src), Path(dst)
    if not src.is_file():
        raise RuntimeError(f"source missing: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        if sha256_file(src) != sha256_file(dst):
            raise RuntimeError(f"destination differs: {dst}")
        return "REUSED_EXISTING"
    try:
        os.link(src, dst)
        return "HARDLINK"
    except OSError:
        shutil.copy2(src, dst)
        return "COPY"



def replace_link_or_copy(src: Path, dst: Path) -> str:
    """Materialize a derived output idempotently, replacing stale prior-run content."""
    src, dst = Path(src), Path(dst)
    if not src.is_file():
        raise RuntimeError(f"source missing: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    src_sha = sha256_file(src)
    replaced = False
    if dst.exists():
        if not dst.is_file():
            raise RuntimeError(f"destination is not a file: {dst}")
        if sha256_file(dst) == src_sha:
            return "REUSED_EXISTING"
        dst.unlink()
        replaced = True
    try:
        os.link(src, dst)
        return "REPLACED_HARDLINK" if replaced else "HARDLINK"
    except OSError:
        shutil.copy2(src, dst)
        return "REPLACED_COPY" if replaced else "COPY"


def reset_render_case(render_root: Path, case_id: str) -> dict[str, bool]:
    """Invalidate render_standard's existence-only cache for a changed repaired asset."""
    root = Path(render_root)
    case_dir = root / case_id
    manifest = root.parent / f"{case_id}_render_manifest.json"
    case_removed = False
    manifest_removed = False
    if case_dir.exists():
        if not case_dir.is_dir():
            raise RuntimeError(f"render case path is not a directory: {case_dir}")
        shutil.rmtree(case_dir)
        case_removed = True
    if manifest.exists():
        if not manifest.is_file():
            raise RuntimeError(f"render manifest path is not a file: {manifest}")
        manifest.unlink()
        manifest_removed = True
    return {"case_dir_removed": case_removed, "manifest_removed": manifest_removed}


def _face_components(faces: np.ndarray) -> list[list[int]]:
    faces = np.asarray(faces, dtype=np.int64)
    n = int(faces.shape[0])
    parent = list(range(n))
    rank = [0] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra == rb:
            return
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1

    edge_owner: dict[tuple[int, int], int] = {}
    for fi, (a0, b0, c0) in enumerate(faces.tolist()):
        a, b, c = int(a0), int(b0), int(c0)
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u <= v else (v, u)
            if key in edge_owner:
                union(fi, edge_owner[key])
            else:
                edge_owner[key] = fi

    groups: dict[int, list[int]] = {}
    for fi in range(n):
        groups.setdefault(find(fi), []).append(fi)
    return sorted(groups.values(), key=lambda g: min(g))


def _compact_vertices(vertices: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
    used = np.unique(faces.reshape(-1))
    removed = int(vertices.shape[0] - used.shape[0])
    remap = np.full(vertices.shape[0], -1, dtype=np.int64)
    remap[used] = np.arange(used.shape[0], dtype=np.int64)
    return vertices[used].copy(), remap[faces], removed


def _measure_arrays(vertices: np.ndarray, faces: np.ndarray) -> dict[str, Any]:
    return msp.measure_arrays(np.asarray(vertices, dtype=np.float64), np.asarray(faces, dtype=np.int64))


def _metric(measure: dict[str, Any], key: str) -> int:
    value = measure.get("measurements", {}).get(key)
    return int(value or 0)


def transaction_is_safe(before: dict[str, Any], after: dict[str, Any], target_keys: tuple[str, ...]) -> tuple[bool, dict[str, Any]]:
    protected_counts = (
        "boundary_edge_count",
        "nonmanifold_edge_count",
        "winding_conflict_edge_count",
    )
    worsened = {
        key: {"before": _metric(before, key), "after": _metric(after, key)}
        for key in protected_counts
        if _metric(after, key) > _metric(before, key)
    }
    new_reasons = sorted(set(after.get("active_reasons", [])) - set(before.get("active_reasons", [])))
    improved = {
        key: {"before": _metric(before, key), "after": _metric(after, key)}
        for key in target_keys
        if _metric(after, key) < _metric(before, key)
    }
    safe = bool(improved) and not worsened and not new_reasons
    return safe, {
        "target_improvements": improved,
        "new_active_reasons": new_reasons,
        "worsened_protected_counts": worsened,
    }


def _op_remove_tiny_components(vertices: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    v, f = vertices.copy(), faces.copy()
    tri = v[f]
    areas = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    comps = _face_components(f)
    total_area = float(np.maximum(areas, 0.0).sum())
    total_faces = int(f.shape[0])
    tiny: list[list[int]] = []
    for group in comps:
        idx = np.asarray(group, dtype=np.int64)
        area = float(np.maximum(areas[idx], 0.0).sum())
        area_fraction = 0.0 if total_area <= 0.0 else area / total_area
        face_fraction = len(group) / total_faces
        if area_fraction < TINY_COMPONENT_AREA_FRACTION_LT and face_fraction < TINY_COMPONENT_FACE_FRACTION_LT:
            tiny.append(group)
    if not tiny or len(tiny) == len(comps):
        return v, f, {"removed_tiny_components": 0, "removed_tiny_component_faces": 0, "removed_unreferenced_vertices": 0}
    drop = {fi for group in tiny for fi in group}
    keep = np.asarray([i not in drop for i in range(total_faces)], dtype=bool)
    nf = f[keep]
    nv, nf, removed_vertices = _compact_vertices(v, nf)
    return nv, nf, {
        "removed_tiny_components": len(tiny),
        "removed_tiny_component_faces": len(drop),
        "removed_unreferenced_vertices": int(removed_vertices),
    }


def _op_remove_duplicate_faces(vertices: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    v, f = vertices.copy(), faces.copy()
    seen: set[tuple[int, int, int]] = set()
    keep = np.ones(f.shape[0], dtype=bool)
    for i, row in enumerate(f.tolist()):
        key = tuple(sorted(map(int, row)))
        if key in seen:
            keep[i] = False
        else:
            seen.add(key)
    removed = int((~keep).sum())
    if removed == 0:
        return v, f, {"removed_duplicate_faces": 0, "removed_unreferenced_vertices": 0}
    nf = f[keep]
    nv, nf, removed_vertices = _compact_vertices(v, nf)
    return nv, nf, {"removed_duplicate_faces": removed, "removed_unreferenced_vertices": int(removed_vertices)}


def _op_remove_degenerate_faces(vertices: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    v, f = vertices.copy(), faces.copy()
    repeated = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 2] == f[:, 0])
    bbox_diag = float(np.linalg.norm(np.max(v, axis=0) - np.min(v, axis=0)))
    eps_area = max(bbox_diag * bbox_diag * 1e-12, 1e-18)
    tri = v[f]
    areas = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    zero = areas <= eps_area
    drop = repeated | zero
    removed_repeated = int(repeated.sum())
    removed_zero = int(zero.sum())
    if not drop.any():
        return v, f, {
            "removed_repeated_index_faces": 0,
            "removed_zero_area_faces": 0,
            "removed_unreferenced_vertices": 0,
        }
    nf = f[~drop]
    if nf.shape[0] == 0:
        raise ValueError("degenerate-face repair would remove all faces")
    nv, nf, removed_vertices = _compact_vertices(v, nf)
    return nv, nf, {
        "removed_repeated_index_faces": removed_repeated,
        "removed_zero_area_faces": removed_zero,
        "removed_unreferenced_vertices": int(removed_vertices),
    }


def repair_arrays(vertices: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    v = np.asarray(vertices, dtype=np.float64).copy()
    f = np.asarray(faces, dtype=np.int64).copy()
    if v.ndim != 2 or v.shape[1:] != (3,) or f.ndim != 2 or f.shape[1:] != (3,):
        raise ValueError("expected vertices Nx3 and faces Mx3")
    if v.shape[0] == 0 or f.shape[0] == 0:
        raise ValueError("empty mesh")
    if not np.isfinite(v).all():
        raise ValueError("non-finite vertices are not repaired automatically")
    if int(f.min()) < 0 or int(f.max()) >= v.shape[0]:
        raise ValueError("face index outside vertex array")

    original_vertices = int(v.shape[0])
    original_faces = int(f.shape[0])
    transactions: list[dict[str, Any]] = []

    operations = (
        ("REMOVE_TINY_COMPONENTS", _op_remove_tiny_components, ("tiny_component_count",)),
        ("REMOVE_DUPLICATE_FACES", _op_remove_duplicate_faces, ("duplicate_face_count",)),
        ("REMOVE_DEGENERATE_FACES", _op_remove_degenerate_faces, ("repeated_index_face_count", "zero_area_face_count")),
    )

    aggregate = {
        "removed_repeated_index_faces": 0,
        "removed_zero_area_faces": 0,
        "removed_duplicate_faces": 0,
        "removed_tiny_components": 0,
        "removed_tiny_component_faces": 0,
        "removed_unreferenced_vertices": 0,
    }

    for name, op, target_keys in operations:
        before = _measure_arrays(v, f)
        try:
            cv, cf, op_stats = op(v, f)
        except Exception as exc:
            transactions.append({
                "operation": name,
                "attempted": True,
                "accepted": False,
                "reason": "operator_error",
                "error_type": type(exc).__name__,
                "error": str(exc),
            })
            continue

        changed = cv.shape != v.shape or cf.shape != f.shape or any(int(x or 0) > 0 for x in op_stats.values())
        if not changed:
            transactions.append({
                "operation": name,
                "attempted": True,
                "accepted": False,
                "reason": "no_target_present",
                "operator_stats": op_stats,
            })
            continue

        after = _measure_arrays(cv, cf)
        safe, guard = transaction_is_safe(before, after, target_keys)
        transactions.append({
            "operation": name,
            "attempted": True,
            "accepted": bool(safe),
            "reason": "accepted_safe_improvement" if safe else "rejected_topology_guard",
            "operator_stats": op_stats,
            "guard": guard,
            "before_active_reasons": before.get("active_reasons", []),
            "after_active_reasons": after.get("active_reasons", []),
        })
        if safe:
            v, f = cv, cf
            for key, value in op_stats.items():
                if key in aggregate:
                    aggregate[key] += int(value or 0)

    aggregate["input_vertices"] = original_vertices
    aggregate["input_faces"] = original_faces
    aggregate["output_vertices"] = int(v.shape[0])
    aggregate["output_faces"] = int(f.shape[0])
    aggregate["changed"] = any(t.get("accepted") for t in transactions)
    aggregate["transactions"] = transactions
    return v, f, aggregate


def repair_glb(raw_glb: Path, repaired_glb: Path) -> dict[str, Any]:
    raw_glb = Path(raw_glb)
    repaired_glb = Path(repaired_glb)
    before = msp.measure_glb(raw_glb)
    vertices, faces, nodes = msp.load_glb_unprocessed(raw_glb)

    try:
        rv, rf, stats = repair_arrays(vertices, faces)
    except Exception as exc:
        return {
            "status": "REPAIR_SKIPPED_UNSAFE",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "raw_msp": before,
            "repair_changed": False,
            "geometry_only_candidate": True,
        }

    repaired_glb.parent.mkdir(parents=True, exist_ok=True)
    if not stats["changed"]:
        if repaired_glb.exists() and sha256_file(repaired_glb) != sha256_file(raw_glb):
            repaired_glb.unlink()
        mode = link_or_copy(raw_glb, repaired_glb)
    else:
        tmp = repaired_glb.with_suffix(".tmp.glb")
        if tmp.exists():
            tmp.unlink()
        mesh = trimesh.Trimesh(vertices=rv, faces=rf, process=False)
        data = mesh.export(file_type="glb")
        tmp.write_bytes(data)
        os.replace(tmp, repaired_glb)
        mode = "REPAIRED_GEOMETRY_EXPORT"

    after = msp.measure_glb(repaired_glb)
    return {
        "status": "REPAIR_CANDIDATE_READY",
        "repair_changed": bool(stats["changed"]),
        "materialization": mode,
        "geometry_only_candidate": bool(stats["changed"]),
        "source_scene_nodes": nodes,
        "repair_stats": stats,
        "raw_msp": before,
        "repaired_msp": after,
        "raw_sha256": sha256_file(raw_glb),
        "repaired_sha256": sha256_file(repaired_glb),
    }


def canonical_mask_from_rgba(path: Path) -> np.ndarray:
    rgba = Image.open(path).convert("RGBA")
    alpha = np.asarray(rgba.getchannel("A"), dtype=np.uint8) > 0
    if not alpha.any():
        raise ValueError(f"empty alpha foreground: {path}")
    if alpha.all():
        raise ValueError(f"source/render alpha has no background: {path}")
    ys, xs = np.nonzero(alpha)
    x0, x1 = int(xs.min()), int(xs.max() + 1)
    y0, y1 = int(ys.min()), int(ys.max() + 1)
    span = max(x1 - x0, y1 - y0)
    margin = int(math.ceil(span * 0.10))
    x0, x1 = max(0, x0 - margin), min(alpha.shape[1], x1 + margin)
    y0, y1 = max(0, y0 - margin), min(alpha.shape[0], y1 + margin)
    crop = alpha[y0:y1, x0:x1]
    h, w = crop.shape
    side = max(h, w)
    sq = np.zeros((side, side), dtype=np.uint8)
    yy, xx = (side - h) // 2, (side - w) // 2
    sq[yy:yy + h, xx:xx + w] = crop.astype(np.uint8) * 255
    image = Image.fromarray(sq, "L").resize((224, 224), Image.Resampling.NEAREST)
    return np.asarray(image, dtype=np.uint8) > 0


def _boundary8(mask: np.ndarray) -> np.ndarray:
    mask = np.asarray(mask, bool)
    pad = np.pad(mask, 1, constant_values=False)
    all_fg = np.ones_like(mask, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            all_fg &= pad[1 + dy:1 + dy + mask.shape[0], 1 + dx:1 + dx + mask.shape[1]]
    return mask & (~all_fg)


def _dilate_cheb(mask: np.ndarray, radius: int = 2) -> np.ndarray:
    mask = np.asarray(mask, bool)
    pad = np.pad(mask, radius, constant_values=False)
    out = np.zeros_like(mask, bool)
    h, w = mask.shape
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            out |= pad[radius + dy:radius + dy + h, radius + dx:radius + dx + w]
    return out


def scpc_pair(src: np.ndarray, render: np.ndarray) -> tuple[float, float, float]:
    inter = int(np.logical_and(src, render).sum())
    union = int(np.logical_or(src, render).sum())
    if union <= 0:
        raise ValueError("empty SCPC union")
    iou = inter / union
    bs, br = _boundary8(src), _boundary8(render)
    if not bs.any() or not br.any():
        raise ValueError("empty SCPC boundary")
    ds, dr = _dilate_cheb(bs, 2), _dilate_cheb(br, 2)
    precision = float(ds[br].mean())
    recall = float(dr[bs].mean())
    bf1 = 0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall)
    return math.sqrt(iou * bf1), iou, bf1


def scpc_case(source: Path, render_case_dir: Path) -> dict[str, Any]:
    src = canonical_mask_from_rgba(source)
    rows = []
    for view_id in VIEW_IDS:
        p = Path(render_case_dir) / f"{view_id}.png"
        if not p.is_file():
            raise RuntimeError(f"missing render: {p}")
        ren = canonical_mask_from_rgba(p)
        g, iou, bf1 = scpc_pair(src, ren)
        rows.append({"view_id": view_id, "G": g, "IoU": iou, "BF1": bf1})
    best = max(rows, key=lambda r: (r["G"], r["BF1"], r["IoU"], r["view_id"]))
    return {"G": float(best["G"]), "best_view": best["view_id"], "IoU": float(best["IoU"]), "BF1": float(best["BF1"]), "per_view": rows}


def _count(measure: dict[str, Any], key: str) -> int:
    value = measure.get("measurements", {}).get(key)
    return int(value or 0)


def relative_decision(repair: dict[str, Any], raw_scpc: dict[str, Any], repaired_scpc: dict[str, Any]) -> dict[str, Any]:
    if repair.get("status") != "REPAIR_CANDIDATE_READY":
        return {"decision": "REVERT_RAW", "reason": "repair_candidate_unavailable"}
    if not repair.get("repair_changed"):
        return {"decision": "KEEP_RAW_NOOP", "reason": "repair_made_no_change", "scpc_drop": 0.0}

    raw = repair["raw_msp"]
    rep = repair["repaired_msp"]
    raw_active, rep_active = set(raw.get("active_reasons", [])), set(rep.get("active_reasons", []))
    new_reasons = sorted(rep_active - raw_active)

    protected_counts = (
        "boundary_edge_count",
        "nonmanifold_edge_count",
        "winding_conflict_edge_count",
    )
    worsened_counts = {
        key: {"raw": _count(raw, key), "repaired": _count(rep, key)}
        for key in protected_counts
        if _count(rep, key) > _count(raw, key)
    }

    targeted_counts = (
        "isolated_vertex_count",
        "repeated_index_face_count",
        "zero_area_face_count",
        "duplicate_face_count",
        "tiny_component_count",
    )
    improved_counts = {
        key: {"raw": _count(raw, key), "repaired": _count(rep, key)}
        for key in targeted_counts
        if _count(rep, key) < _count(raw, key)
    }

    structural_improved = bool(improved_counts) or int(rep.get("reason_count", 0)) < int(raw.get("reason_count", 0))
    scpc_drop = float(raw_scpc["G"]) - float(repaired_scpc["G"])
    visible_ok = scpc_drop <= SCPC_MAX_DROP

    keep = structural_improved and not new_reasons and not worsened_counts and visible_ok
    return {
        "decision": "KEEP_REPAIRED" if keep else "REVERT_RAW",
        "reason": "conservative_relative_accept" if keep else "conservative_relative_reject",
        "structural_improved": structural_improved,
        "new_active_reasons": new_reasons,
        "worsened_protected_counts": worsened_counts,
        "improved_targeted_counts": improved_counts,
        "raw_scpc_G": float(raw_scpc["G"]),
        "repaired_scpc_G": float(repaired_scpc["G"]),
        "scpc_drop": scpc_drop,
        "max_allowed_scpc_drop": SCPC_MAX_DROP,
        "source_visible_ok": visible_ok,
    }


def resolve_historical_render_dir(case: dict[str, Any]) -> Path:
    for root in case.get("baseline_render_roots", []):
        p = Path(root) / case["case_id"]
        if p.is_dir() and all((p / f"{view_id}.png").is_file() for view_id in VIEW_IDS):
            return p
    raise RuntimeError(f"full historical 26-view render set missing for {case['case_id']}")