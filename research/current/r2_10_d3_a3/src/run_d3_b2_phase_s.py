from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence

import numpy as np

STAGE = "R2.10-D3-B2-PHASE-S"
PRELOCK_BLOB = "1165fe3c740fed3f802532f4992e326c838d6943"
PRELOCK_PATH = "governance/contracts/r2_10_d3_b2_spent_development_pre_execution_lock.json"
RESERVED_TOKEN = "R2.10-D3-B2-S-85246348"
EXPECTED_PYTHON = "3.12.10"
EXPECTED_NUMPY = "1.26.4"
EXPECTED_TORCH_PREFIX = "2.13.0"
EXPECTED_DEVICE = "Intel(R) Arc(TM) 140V GPU (16GB)"
VIEWS = tuple(
    f"d{x:+d}{y:+d}{z:+d}"
    for x in (-1, 0, 1)
    for y in (-1, 0, 1)
    for z in (-1, 0, 1)
    if not (x == 0 and y == 0 and z == 0)
)
ABC_COLUMNS = ("case_id", "cohort", "object_id", "score", "best_view")
CONTROL_COLUMNS = (
    "case_id", "cohort", "object_id", "score", "control_source", "source_plane_sha256"
)
FORBIDDEN_OUTPUT_KEYS = frozenset({
    "review_label", "label", "utility", "decision", "threshold", "product_risk",
    "private_mapping", "accept", "borderline", "reject",
})

D3A2_OBJECTS = (
    "022_windex_bottle", "030_fork", "031_spoon", "032_knife", "033_spatula",
    "038_padlock", "040_large_marker", "042_adjustable_wrench",
    "043_phillips_screwdriver", "044_flat_screwdriver",
)
D3A3_OBJECTS = (
    "051_large_clamp", "052_extra_large_clamp", "054_softball", "055_baseball",
    "056_tennis_ball", "057_racquetball", "058_golf_ball", "059_chain",
    "061_foam_brick", "062_dice",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def git_blob(repo_root: Path, path: Path | str) -> str:
    p = Path(path)
    if not p.is_absolute():
        p = Path(repo_root) / p
    cp = subprocess.run(
        ["git", "-C", str(repo_root), "hash-object", str(p)],
        capture_output=True, text=True, timeout=30, check=True,
    )
    return cp.stdout.strip()


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: Sequence[Mapping[str, object]], columns: Sequence[str]) -> bytes:
    lines = [",".join(columns)]
    for row in rows:
        if set(row) != set(columns):
            raise ValueError(f"schema mismatch: expected {columns}, got {tuple(row)}")
        vals = [repr(float(row[c])) if c == "score" else str(row[c]) for c in columns]
        if any("," in x or "\n" in x or "\r" in x for x in vals):
            raise ValueError("commas/newlines forbidden in canonical score-plane fields")
        lines.append(",".join(vals))
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(payload)
    return payload


@dataclass(frozen=True)
class CohortProfile:
    name: str
    source_manifest_sha256: str
    render_inventory_sha256: str
    render_set_sha256: str
    objects: tuple[str, ...]


@dataclass(frozen=True)
class CaseRecord:
    cohort: str
    case_id: str
    object_id: str
    source_path: str
    source_sha256: str
    renders: tuple[tuple[str, str, str], ...]  # (view_id, path, sha256)

    @property
    def cluster_id(self) -> str:
        return f"{self.cohort}::{self.object_id}"


D3A2_PROFILE = CohortProfile(
    name="D3-A2",
    source_manifest_sha256="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7",
    render_inventory_sha256="02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62",
    render_set_sha256="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e",
    objects=D3A2_OBJECTS,
)
D3A3_PROFILE = CohortProfile(
    name="D3-A3",
    source_manifest_sha256="78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a",
    render_inventory_sha256="8c1b446956a25f84ef6025136915b0ca9189024c29b0af9becb257daeae1f33f",
    render_set_sha256="e55dc72dd3ced67580bc363df18cd13bdc772b4008a6fd2a39f70dd1ff14aa4d",
    objects=D3A3_OBJECTS,
)


def _render_digest(rows: Sequence[Mapping[str, object]]) -> str:
    payload = "".join(
        f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows
    ).encode("utf-8")
    return sha256_bytes(payload)


def resolve_cohort(
    *,
    profile: CohortProfile,
    source_manifest: Path,
    source_root: Path,
    render_inventory: Path,
    render_root: Path,
    verify_bytes: bool,
) -> list[CaseRecord]:
    if sha256_file(source_manifest) != profile.source_manifest_sha256:
        raise RuntimeError(f"{profile.name}: source manifest SHA mismatch")
    if sha256_file(render_inventory) != profile.render_inventory_sha256:
        raise RuntimeError(f"{profile.name}: render inventory/result SHA mismatch")

    m = read_json(source_manifest)
    r = read_json(render_inventory)
    cases = m.get("cases", [])
    renders = r.get("renders", [])
    if len(cases) != 100 or len({str(x.get('id')) for x in cases}) != 100:
        raise RuntimeError(f"{profile.name}: exact100 source identity mismatch")
    if len(renders) != 2600:
        raise RuntimeError(f"{profile.name}: expected exactly 2600 render rows")
    if _render_digest(renders) != profile.render_set_sha256:
        raise RuntimeError(f"{profile.name}: render-set digest mismatch")

    object_counts: dict[str, int] = {}
    for c in cases:
        obj = str(c.get("object_id", ""))
        object_counts[obj] = object_counts.get(obj, 0) + 1
    if tuple(object_counts) != profile.objects:
        raise RuntimeError(f"{profile.name}: object order/identity mismatch")
    if any(object_counts[o] != 10 for o in profile.objects):
        raise RuntimeError(f"{profile.name}: each object must have 10 cases")

    by_render = {(str(x["case_id"]), str(x["view_id"])): x for x in renders}
    if len(by_render) != 2600:
        raise RuntimeError(f"{profile.name}: duplicate render key")

    out: list[CaseRecord] = []
    for c in cases:
        cid = str(c["id"]); obj = str(c["object_id"])
        source_rel = str(c["input_png"])
        src = (source_root / source_rel).resolve()
        src_sha = str(c["png_sha256"])
        if verify_bytes:
            if not src.is_file() or sha256_file(src) != src_sha:
                raise RuntimeError(f"{profile.name}: source byte mismatch: {cid}")
        rr = []
        for vid in VIEWS:
            key = (cid, vid)
            if key not in by_render:
                raise RuntimeError(f"{profile.name}: missing render: {cid}/{vid}")
            row = by_render[key]
            rp = (render_root / cid / f"{vid}.png").resolve()
            rsha = str(row["png_sha256"])
            if verify_bytes:
                if not rp.is_file() or sha256_file(rp) != rsha:
                    raise RuntimeError(f"{profile.name}: render byte mismatch: {cid}/{vid}")
                if "bytes" in row and int(row["bytes"]) != rp.stat().st_size:
                    raise RuntimeError(f"{profile.name}: render size mismatch: {cid}/{vid}")
            rr.append((vid, str(rp), rsha))
        out.append(CaseRecord(profile.name, cid, obj, str(src), src_sha, tuple(rr)))
    return out


def combined_records(d3a2: Sequence[CaseRecord], d3a3: Sequence[CaseRecord]) -> list[CaseRecord]:
    rows = list(d3a2) + list(d3a3)
    if len(rows) != 200 or len({r.case_id for r in rows}) != 200:
        raise RuntimeError("combined exact200 case identity mismatch")
    clusters = []
    for r in rows:
        if r.cluster_id not in clusters:
            clusters.append(r.cluster_id)
    if len(clusters) != 20:
        raise RuntimeError("combined object cluster count must be 20")
    if any(sum(x.cluster_id == c for x in rows) != 10 for c in clusters):
        raise RuntimeError("each combined object cluster must contain 10 cases")
    return rows


def make_loocv(records: Sequence[CaseRecord]):
    rows = list(records)
    cluster_order: list[str] = []
    for r in rows:
        if r.cluster_id not in cluster_order:
            cluster_order.append(r.cluster_id)
    if len(cluster_order) != 20:
        raise RuntimeError("exact 20 clusters required")
    folds = []
    for held in cluster_order:
        held_rows = [r for r in rows if r.cluster_id == held]
        train_rows = [r for r in rows if r.cluster_id != held]
        train_clusters = {r.cluster_id for r in train_rows}
        if len(held_rows) != 10 or len(train_rows) != 190 or len(train_clusters) != 19:
            raise RuntimeError("LOOCV fold cardinality mismatch")
        folds.append((held, tuple(train_rows), tuple(held_rows)))
    return tuple(folds)


def validate_runtime_facts(*, python_version: str, numpy_version: str, torch_version: str, device_name: str):
    if python_version != EXPECTED_PYTHON:
        raise RuntimeError("Python drift")
    if numpy_version != EXPECTED_NUMPY:
        raise RuntimeError("NumPy drift")
    if not torch_version.startswith(EXPECTED_TORCH_PREFIX):
        raise RuntimeError("Torch drift")
    if device_name != EXPECTED_DEVICE:
        raise RuntimeError("XPU device identity drift")
    return True


def validate_active_authorization(auth: Mapping[str, object], *, executor_blob: str, launcher_blob: str):
    if auth.get("stage") != "R2.10-D3-B2-PHASE-S-AUTHORIZATION":
        raise RuntimeError("Phase-S authorization stage mismatch")
    if auth.get("authorized") is not True:
        raise RuntimeError("Phase-S authorization inactive")
    if auth.get("authorization_token") != RESERVED_TOKEN:
        raise RuntimeError("Phase-S token mismatch")
    if auth.get("pre_execution_lock_blob") != PRELOCK_BLOB:
        raise RuntimeError("pre-execution-lock binding mismatch")
    if auth.get("executor_blob") != executor_blob or auth.get("launcher_blob") != launcher_blob:
        raise RuntimeError("executor/launcher binding mismatch")
    if auth.get("spent_labels_authorized") is not False or auth.get("private_mapping_authorized") is not False:
        raise RuntimeError("label/mapping boundary opened")
    if auth.get("holdout100") != "SEALED":
        raise RuntimeError("holdout boundary drift")
    return True


def recover_control_rows(
    *,
    path: Path,
    cohort: str,
    expected_sha256: str,
    required_records: Sequence[CaseRecord],
    source_name: str,
) -> list[dict[str, object]]:
    if sha256_file(path) != expected_sha256:
        raise RuntimeError(f"{cohort}: CONTROL source SHA mismatch")
    src = read_csv(path)
    by_id = {str(r["case_id"]): r for r in src}
    if len(by_id) != 100:
        raise RuntimeError(f"{cohort}: CONTROL must contain exactly 100 unique cases")
    required_ids = [r.case_id for r in required_records]
    if set(by_id) != set(required_ids):
        raise RuntimeError(f"{cohort}: CONTROL case identity mismatch")
    out = []
    for rec in required_records:
        row = by_id[rec.case_id]
        if "joint_score" not in row:
            raise RuntimeError(f"{cohort}: CONTROL source lacks joint_score")
        score = float(row["joint_score"])
        if not math.isfinite(score):
            raise RuntimeError(f"{cohort}: non-finite CONTROL score")
        if "object_id" in row and str(row["object_id"]) != rec.object_id:
            raise RuntimeError(f"{cohort}: CONTROL object identity mismatch: {rec.case_id}")
        out.append({
            "case_id": rec.case_id,
            "cohort": cohort,
            "object_id": rec.object_id,
            "score": score,
            "control_source": source_name,
            "source_plane_sha256": expected_sha256,
        })
    return out


def _assert_no_downstream_fields(rows: Sequence[Mapping[str, object]], columns: Sequence[str]):
    for row in rows:
        bad = FORBIDDEN_OUTPUT_KEYS.intersection(row)
        if bad:
            raise RuntimeError("downstream field present in Phase-S output: " + ",".join(sorted(bad)))
        if set(row) != set(columns):
            raise RuntimeError("Phase-S output schema mismatch")
        score = float(row["score"])
        if not math.isfinite(score):
            raise RuntimeError("non-finite Phase-S score")


def freeze_phase_s_outputs(
    *,
    out_root: Path,
    records: Sequence[CaseRecord],
    planes: Mapping[str, Sequence[Mapping[str, object]]],
    fold_digests: Mapping[str, Mapping[str, str]],
    provenance: Mapping[str, object],
):
    expected = ("A", "B", "C", "CONTROL")
    if set(planes) != set(expected):
        raise RuntimeError("exact A/B/C/CONTROL planes required")
    if len(records) != 200 or len(fold_digests) != 20:
        raise RuntimeError("exact 200 cases and 20 fold digests required")
    order = [r.case_id for r in records]
    paths = {
        "A": "d3_b2_a_oof_scores.csv",
        "B": "d3_b2_b_oof_scores.csv",
        "C": "d3_b2_c_oof_scores.csv",
        "CONTROL": "d3_b2_control_scores.csv",
    }
    out_root = Path(out_root); out_root.mkdir(parents=True, exist_ok=True)
    artifacts = {}
    for arm in expected:
        rows = list(planes[arm])
        if len(rows) != 200 or [str(x["case_id"]) for x in rows] != order:
            raise RuntimeError(f"{arm}: exact case order mismatch")
        cols = ABC_COLUMNS if arm != "CONTROL" else CONTROL_COLUMNS
        _assert_no_downstream_fields(rows, cols)
        if arm != "CONTROL":
            if any(str(r["best_view"]) not in VIEWS for r in rows):
                raise RuntimeError(f"{arm}: best_view outside frozen 26-view set")
        payload = write_csv(out_root / paths[arm], rows, cols)
        artifacts[arm] = {"path": paths[arm], "rows": 200, "sha256": sha256_bytes(payload)}

    if FORBIDDEN_OUTPUT_KEYS.intersection(provenance):
        raise RuntimeError("downstream field in Phase-S provenance")
    fd = {k: dict(v) for k, v in sorted(fold_digests.items())}
    if any(set(v) != {"pca_sha256", "ridge_sha256"} for v in fd.values()):
        raise RuntimeError("fold digest schema mismatch")
    fold_payload = json.dumps(fd, indent=2, sort_keys=True) + "\n"
    (out_root / "d3_b2_fold_model_digests.json").write_text(fold_payload, encoding="utf-8")
    prov = dict(provenance)
    prov.update({
        "labels_read_before_freeze": False,
        "private_mapping_read_before_freeze": False,
        "holdout100": "SEALED",
    })
    prov_payload = json.dumps(prov, indent=2, sort_keys=True) + "\n"
    (out_root / "d3_b2_phase_s_provenance.json").write_text(prov_payload, encoding="utf-8")
    freeze = {
        "stage": STAGE + "-SCORE-FREEZE",
        "case_count": 200,
        "object_clusters": 20,
        "planes": artifacts,
        "fold_model_digests_sha256": sha256_bytes(fold_payload.encode("utf-8")),
        "provenance_sha256": sha256_bytes(prov_payload.encode("utf-8")),
        "labels_read_before_freeze": False,
        "private_mapping_read_before_freeze": False,
        "holdout100": "SEALED",
    }
    freeze_payload = json.dumps(freeze, indent=2, sort_keys=True) + "\n"
    (out_root / "d3_b2_score_freeze.json").write_text(freeze_payload, encoding="utf-8")
    freeze["score_freeze_sha256"] = sha256_bytes(freeze_payload.encode("utf-8"))
    return freeze


def _save_raw_rep(path: Path, raw) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        dino_tokens=np.asarray(raw.dino_tokens),
        dino_foreground=np.asarray(raw.dino_foreground),
        xfeat_keypoints=np.asarray(raw.xfeat_keypoints),
        xfeat_scores=np.asarray(raw.xfeat_scores),
        xfeat_descriptors=np.asarray(raw.xfeat_descriptors),
    )


def _load_raw_rep(path: Path, core):
    z = np.load(path, allow_pickle=False)
    return core.RawImageRepresentation(
        z["dino_tokens"], z["dino_foreground"], z["xfeat_keypoints"],
        z["xfeat_scores"], z["xfeat_descriptors"],
    )


def cluster_cache_identity(cluster_records: Sequence[CaseRecord], provenance: Mapping[str, object]) -> dict[str, object]:
    if len(cluster_records) != 10:
        raise RuntimeError("cluster cache identity requires exactly 10 cases")
    cluster = cluster_records[0].cluster_id
    if any(r.cluster_id != cluster for r in cluster_records):
        raise RuntimeError("mixed clusters in cache identity")
    inputs=[]
    for rec in cluster_records:
        inputs.append({"case_id":rec.case_id,"kind":"source","sha256":rec.source_sha256})
        for vid, _, sha in rec.renders:
            inputs.append({"case_id":rec.case_id,"kind":vid,"sha256":sha})
    payload={"cluster_id":cluster,"case_count":10,"inputs":inputs,"provenance":dict(provenance)}
    payload["identity_sha256"] = sha256_bytes(json.dumps(payload,sort_keys=True,separators=(",",":")).encode("utf-8"))
    return payload


def extract_cluster_cache(*, cluster_records: Sequence[CaseRecord], cache_root: Path, adapters, provenance: Mapping[str, object]):
    if len(cluster_records) != 10:
        raise RuntimeError("cluster extraction requires exactly 10 cases")
    cluster = cluster_records[0].cluster_id
    if any(r.cluster_id != cluster for r in cluster_records):
        raise RuntimeError("mixed clusters in extraction unit")
    safe = cluster.replace("::", "__")
    final = Path(cache_root) / safe
    expected_identity = cluster_cache_identity(cluster_records, provenance)
    complete = final / "cluster_complete.json"
    if complete.is_file():
        meta = read_json(complete)
        if meta.get("cluster_id") != cluster or meta.get("case_count") != 10:
            raise RuntimeError("completed cluster cache identity drift")
        if meta.get("identity_sha256") != expected_identity["identity_sha256"]:
            raise RuntimeError("completed cluster cache provenance/input drift")
        for item in meta.get("files", []):
            fp = final / str(item["path"])
            if not fp.is_file() or sha256_file(fp) != item.get("sha256"):
                raise RuntimeError("completed cluster cache artifact drift")
        return meta
    if final.exists():
        raise RuntimeError("partial cluster cache exists; automatic retry forbidden")
    tmp = Path(cache_root) / (safe + ".partial")
    if tmp.exists():
        raise RuntimeError("partial cluster temp exists; automatic retry forbidden")
    tmp.mkdir(parents=True)
    files = []
    for rec in cluster_records:
        entries = [("source", rec.source_path)] + [(vid, p) for vid, p, _ in rec.renders]
        for tag, img_path in entries:
            from PIL import Image
            with Image.open(img_path) as im:
                raw = adapters.extract(im.copy())
            rel = f"{rec.case_id}/{tag}.npz"
            p = tmp / rel
            _save_raw_rep(p, raw)
            files.append({"case_id": rec.case_id, "tag": tag, "path": rel, "sha256": sha256_file(p)})
    meta = {**expected_identity, "files": files}
    payload = json.dumps(meta, indent=2, sort_keys=True) + "\n"
    (tmp / "cluster_complete.json").write_text(payload, encoding="utf-8")
    os.replace(tmp, final)
    return meta


def execute_phase_s(args) -> int:
    repo = Path(args.repo_root).resolve()
    auth = read_json(Path(args.authorization))
    executor_blob = git_blob(repo, Path(__file__).resolve())
    launcher_path = Path(args.launcher_path)
    if not launcher_path.is_absolute():
        launcher_path = repo / launcher_path
    launcher_blob = git_blob(repo, launcher_path)
    validate_active_authorization(auth, executor_blob=executor_blob, launcher_blob=launcher_blob)
    if git_blob(repo, PRELOCK_PATH) != PRELOCK_BLOB:
        raise RuntimeError("pre-execution lock blob drift")

    import torch
    validate_runtime_facts(
        python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        numpy_version=np.__version__, torch_version=str(torch.__version__),
        device_name=torch.xpu.get_device_name(0) if hasattr(torch, "xpu") and torch.xpu.is_available() else "",
    )

    # Scientific corpus access begins only after active authorization + runtime/prelock validation.
    d3a2 = resolve_cohort(
        profile=D3A2_PROFILE, source_manifest=Path(args.d3a2_manifest),
        source_root=Path(args.d3a2_source_root), render_inventory=Path(args.d3a2_render_result),
        render_root=Path(args.d3a2_render_root), verify_bytes=True,
    )
    d3a3 = resolve_cohort(
        profile=D3A3_PROFILE, source_manifest=Path(args.d3a3_manifest),
        source_root=Path(args.d3a3_source_root), render_inventory=Path(args.d3a3_render_inventory),
        render_root=Path(args.d3a3_render_root), verify_bytes=True,
    )
    records = combined_records(d3a2, d3a3)
    folds = make_loocv(records)

    srcdir = repo / "research/current/r2_10_d3_a3/src"
    sys.path.insert(0, str(srcdir))
    import d3_b2_core as core
    from d3_b2_adapters import FrozenDINOAdapter, FrozenXFeatAdapter, FrozenRepresentationAdapters, verify_local_source_bindings
    verify_local_source_bindings(repo, Path(args.xfeat_root))
    dino = FrozenDINOAdapter.load(repo, Path(args.dino_model_dir), device="xpu")
    xfeat = FrozenXFeatAdapter.load(repo, Path(args.xfeat_root))
    adapters = FrozenRepresentationAdapters(dino=dino, xfeat=xfeat)

    cache_root = Path(args.out_root) / "feature_cache"
    cache_provenance = {
        "pre_execution_lock_blob": PRELOCK_BLOB,
        "executor_blob": executor_blob,
        "launcher_blob": launcher_blob,
        "dino_model_id": "facebook/dino-vitb16",
        "dino_revision": "f010b0593df30cda23c40c5fb62811f21e53f5ec",
        "dino_weight_sha256": "a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e",
        "xfeat_commit": "e92685f57f8318b18725c5c8c0bd28c7fe188d9a",
        "xfeat_weight_blob": "9da942e9c7406b8add3746bf98d4b1840233cd92",
        "python": EXPECTED_PYTHON, "numpy": EXPECTED_NUMPY,
        "torch_prefix": EXPECTED_TORCH_PREFIX, "device": EXPECTED_DEVICE,
    }
    for held, _, held_rows in folds:
        # extraction is cluster-granular; make each cluster exactly once
        if not (cache_root / held.replace("::", "__") / "cluster_complete.json").is_file():
            extract_cluster_cache(cluster_records=held_rows, cache_root=cache_root, adapters=adapters, provenance=cache_provenance)

    def cache_path(rec: CaseRecord, tag: str) -> Path:
        return cache_root / rec.cluster_id.replace("::", "__") / rec.case_id / f"{tag}.npz"

    planes = {"A": [], "B": [], "C": []}
    fold_digests = {}
    for held, train_rows, held_rows in folds:
        raw_train = []
        for rec in train_rows:
            raw_train.append(_load_raw_rep(cache_path(rec, "source"), core))
            for vid, _, _ in rec.renders:
                raw_train.append(_load_raw_rep(cache_path(rec, vid), core))
        pca = core.fit_fold_pca(raw_train)
        ridge = core.fit_fold_ridge(raw_train, pca)
        fold_digests[held] = {"pca_sha256": pca.digest(), "ridge_sha256": ridge.digest()}
        for rec in held_rows:
            src = core.canonicalize_image(_load_raw_rep(cache_path(rec, "source"), core), pca)
            renders = {
                vid: core.canonicalize_image(_load_raw_rep(cache_path(rec, vid), core), pca)
                for vid, _, _ in rec.renders
            }
            for arm in ("A", "B", "C"):
                score, best, _ = core.score_case_views(src, renders, arm, ridge if arm == "C" else None)
                planes[arm].append({
                    "case_id": rec.case_id, "cohort": rec.cohort, "object_id": rec.object_id,
                    "score": score, "best_view": best,
                })

    a2ctrl = recover_control_rows(
        path=Path(args.d3a2_control), cohort="D3-A2",
        expected_sha256="4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66",
        required_records=d3a2, source_name="D2-E formally closed immutable joint plane",
    )
    a3ctrl = recover_control_rows(
        path=Path(args.d3a3_control), cohort="D3-A3",
        expected_sha256="0dd7921e81b3a93e0e1da622814f5061850a1a696855405c0824f2c07b20f265",
        required_records=d3a3, source_name="D3-B frozen historical joint plane",
    )
    planes["CONTROL"] = a2ctrl + a3ctrl
    freeze = freeze_phase_s_outputs(
        out_root=Path(args.out_root), records=records, planes=planes,
        fold_digests=fold_digests,
        provenance={
            "authorization_token": RESERVED_TOKEN,
            "pre_execution_lock_blob": PRELOCK_BLOB,
            "executor_blob": executor_blob,
            "runtime_python": EXPECTED_PYTHON,
            "runtime_numpy": EXPECTED_NUMPY,
            "runtime_torch_prefix": EXPECTED_TORCH_PREFIX,
            "xpu_device": EXPECTED_DEVICE,
            "scientific_feature_extraction_performed": True,
            "score_production_performed": True,
            "evaluation_performed": False,
        },
    )
    print(json.dumps({"verdict": "D3_B2_PHASE_S_SCORE_FREEZE_COMPLETE", **freeze}, indent=2))
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description="D3-B2 Phase-S label-free spent-development executor")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--authorization", required=True)
    ap.add_argument("--launcher-path", default="ops/windows/r2_10_d3_a3/d3_b2_phase_s.ps1")
    ap.add_argument("--d3a2-manifest", default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--d3a2-source-root", default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10")
    ap.add_argument("--d3a2-render-result", required=True)
    ap.add_argument("--d3a2-render-root", default=r"D:\I2A\r2_10_d2_neutral_renders")
    ap.add_argument("--d3a3-manifest", default=r"D:\I2A\r2_10_d3_a3_m1\manifest.json")
    ap.add_argument("--d3a3-source-root", default=r"D:\I2A\r2_10_d3_a3_m1")
    ap.add_argument("--d3a3-render-inventory", default=r"D:\I2A\r2_10_d3_a3_m3_final\m3_canonical_render_inventory.json")
    ap.add_argument("--d3a3-render-root", default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--d3a2-control", required=True)
    ap.add_argument("--d3a3-control", default=r"D:\I2A\r2_10_d3_a3_d3b\d3_a3_candidate_joint_scores.csv")
    ap.add_argument("--dino-model-dir", default=r"D:\I2A\models\dino-vitb16-f010b059")
    ap.add_argument("--xfeat-root", default=r"D:\I2A\models\xfeat-e92685f")
    ap.add_argument("--out-root", default=r"D:\I2A\r2_10_d3_b2_spent")
    return ap


def main() -> int:
    return execute_phase_s(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
