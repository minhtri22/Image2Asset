from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path

FORBIDDEN_FALSE = [
    "rgba_generation_performed",
    "reconstruction_performed",
    "neutral_rendering_performed",
    "scoring_performed",
    "review_labels_accessed",
    "private_mapping_accessed",
    "gt_utility_metrics_accessed",
    "holdout_accessed",
]

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def canonical_manifest_digest(manifest: dict) -> str:
    core = {
        k: v for k, v in manifest.items()
        if k not in {"canonical_manifest_sha256", "canonicalization", "status", "holdout100"}
    }
    payload = json.dumps(
        core, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def result_file_map(result: dict) -> dict:
    out = {}
    for obj in result["object_evidence"]:
        oid = obj["object_id"]
        for f in obj["files"]:
            out[(oid, f["view_id"], f["kind"])] = f
    return out

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--result", required=True)
    ap.add_argument("--marker", required=True)
    ap.add_argument("--dataset-root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    manifest_path = Path(args.manifest)
    result_path = Path(args.result)
    marker_path = Path(args.marker)
    dataset_root = Path(args.dataset_root)
    out_path = Path(args.out)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    result = json.loads(result_path.read_text(encoding="utf-8"))
    marker = json.loads(marker_path.read_text(encoding="utf-8"))

    checks = []
    def check(name: str, ok: bool, detail):
        checks.append({"name": name, "pass": bool(ok), "detail": detail})

    computed_manifest = canonical_manifest_digest(manifest)
    check(
        "manifest_canonical_digest_exact",
        computed_manifest == manifest["canonical_manifest_sha256"],
        {"expected": manifest["canonical_manifest_sha256"], "actual": computed_manifest},
    )

    result_sha = sha256_file(result_path)
    marker_sha = sha256_file(marker_path)
    check(
        "acquisition_result_sha256_exact",
        result_sha == manifest["source_acquisition_result_sha256"],
        {"expected": manifest["source_acquisition_result_sha256"], "actual": result_sha},
    )
    check(
        "attempt_marker_sha256_exact",
        marker_sha == manifest["attempt_marker_sha256"],
        {"expected": manifest["attempt_marker_sha256"], "actual": marker_sha},
    )
    check(
        "marker_binding_exact",
        marker.get("stage") == "R2.10-D3-A3-M0"
        and marker.get("ordered_case_id_sha256") == manifest["ordered_case_id_sha256"]
        and marker.get("authorization_token") == "R2.10-D3-A3-M0-6e830b21",
        {
            "stage": marker.get("stage"),
            "ordered_case_id_sha256": marker.get("ordered_case_id_sha256"),
            "authorization_token": marker.get("authorization_token"),
        },
    )

    check(
        "result_verdict_and_counts_exact",
        result.get("stage") == "R2.10-D3-A3-M0"
        and result.get("status") == "COMPLETE"
        and result.get("verdict") == "D3_A3_SELECTIVE_SOURCE_ACQUISITION_PASS"
        and result.get("objects") == manifest["objects"]
        and result.get("completed_objects") == manifest["objects"]
        and result.get("frozen_views") == manifest["views"]
        and result.get("rgb_count") == 100
        and result.get("mask_count") == 100
        and result.get("temporary_archives_remaining") == [],
        {
            "verdict": result.get("verdict"),
            "rgb_count": result.get("rgb_count"),
            "mask_count": result.get("mask_count"),
            "temporary_archives_remaining": result.get("temporary_archives_remaining"),
        },
    )

    boundary_ok = all(result.get(k) is False for k in FORBIDDEN_FALSE)
    check(
        "scientific_boundary_unchanged",
        boundary_ok,
        {k: result.get(k) for k in FORBIDDEN_FALSE},
    )

    rmap = result_file_map(result)
    archive_map = {x["object_id"]: x for x in manifest["archives"]}
    archive_ok = True
    for obj in result["object_evidence"]:
        a = archive_map.get(obj["object_id"])
        if not a or obj["archive"]["bytes"] != a["bytes"] or obj["archive"]["sha256"] != a["sha256"]:
            archive_ok = False
            break
    check("archive_evidence_matches_frozen_manifest", archive_ok, {"archive_count": len(archive_map)})

    file_failures = []
    expected_keys = set()
    actual_hashes = []
    rgb = 0
    mask = 0
    for entry in manifest["files"]:
        key = (entry["object_id"], entry["view_id"], entry["kind"])
        expected_keys.add(key)
        rf = rmap.get(key)
        if rf is None:
            file_failures.append({"key": key, "reason": "missing_from_result"})
            continue
        if (
            rf.get("camera") != entry["camera"]
            or rf.get("angle") != entry["angle"]
            or rf.get("archive_member") != entry["archive_member"]
            or rf.get("archive_member_size") != entry["bytes"]
            or rf.get("sha256") != entry["sha256"]
        ):
            file_failures.append({"key": key, "reason": "result_manifest_mismatch"})
            continue

        p = dataset_root / Path(entry["relative_path"])
        if not p.is_file():
            file_failures.append({"key": key, "reason": "missing_local_file", "path": str(p)})
            continue
        size = p.stat().st_size
        if size != entry["bytes"]:
            file_failures.append({
                "key": key, "reason": "size_mismatch", "path": str(p),
                "expected": entry["bytes"], "actual": size
            })
            continue
        actual = sha256_file(p)
        if actual != entry["sha256"]:
            file_failures.append({
                "key": key, "reason": "sha256_mismatch", "path": str(p),
                "expected": entry["sha256"], "actual": actual
            })
            continue
        actual_hashes.append(actual)
        if entry["kind"] == "rgb":
            rgb += 1
        elif entry["kind"] == "mask":
            mask += 1

    check(
        "exact200_source_files_rehashed",
        not file_failures
        and len(expected_keys) == 200
        and len(rmap) == 200
        and len(actual_hashes) == 200
        and len(set(actual_hashes)) == 200
        and rgb == 100
        and mask == 100,
        {
            "manifest_files": len(manifest["files"]),
            "result_files": len(rmap),
            "rehash_passed": len(actual_hashes),
            "rgb": rgb,
            "mask": mask,
            "failure_count": len(file_failures),
            "failures": file_failures[:20],
        },
    )

    check(
        "holdout_sealed",
        manifest.get("holdout100") == "SEALED",
        {"holdout100": manifest.get("holdout100")},
    )

    failed = [x for x in checks if not x["pass"]]
    verdict = (
        "D3_A3_M0_SOURCE_INTEGRITY_AUDIT_PASS"
        if not failed
        else "D3_A3_M0_SOURCE_INTEGRITY_AUDIT_FAIL"
    )
    out = {
        "stage": "R2.10-D3-A3-M0-INTEGRITY",
        "status": "COMPLETE",
        "verdict": verdict,
        "checks_passed": len(checks) - len(failed),
        "checks_failed": len(failed),
        "check_count": len(checks),
        "source_manifest_sha256": manifest["canonical_manifest_sha256"],
        "source_acquisition_result_sha256": result_sha,
        "attempt_marker_sha256": marker_sha,
        "source_files_rehashed": len(actual_hashes),
        "rgb_count": rgb,
        "mask_count": mask,
        "checks": checks,
        "image_decode_performed": False,
        "network_access_performed": False,
        "rgba_generation_performed": False,
        "reconstruction_performed": False,
        "neutral_rendering_performed": False,
        "scoring_performed": False,
        "review_performed": False,
        "holdout_accessed": False,
        "holdout100": "SEALED",
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0 if not failed else 2

if __name__ == "__main__":
    raise SystemExit(main())
