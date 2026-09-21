from __future__ import annotations
import argparse, hashlib, json, os, platform, subprocess, sys
from pathlib import Path

EXPECTED_MANIFEST_SHA256 = "706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
STAGE = "R2.10-D0"
TEXT_SUFFIXES = {".py", ".ps1", ".toml", ".yaml", ".yml", ".txt", ".md"}
MODEL_SUFFIXES = {".ckpt", ".pth", ".pt", ".safetensors", ".bin"}
ARCHIVE_SUFFIXES = {".zip", ".tgz", ".tar", ".gz"}
SOURCE_HINTS = ("triposr", "image2asset_implementation", "reconstruct", "inference", "r1-xpu", "r1_cpu", "r2")
MODEL_HINTS = ("triposr", "model", "checkpoint", "tsr")
ARCHIVE_HINTS = ("image2asset", "r1", "r2", "calibration", "replay", "triposr")
TEXT_KEYWORDS = (
    "TripoSR", "triposr", "TSR", "checkpoint", "model.ckpt", "from_pretrained",
    "device", "xpu", "cuda", "cpu", "mc_resolution", "chunk_size", "remove_bg",
    "foreground_ratio", "render", "final.glb", "seed"
)
SKIP_DIR_NAMES = {
    ".git", ".venv", "venv", "__pycache__", "node_modules", "images", "renders",
    "raw", "fresh_dev100_r2_10", "holdout", "holdout100", "labels", "review"
}
NO_CONTENT_SCAN_DIRS = {"evidence", "inputs", "results", "r2-results", "artifacts"}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def rel_or_abs(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except Exception:
        return str(path.resolve())

def git_head(repo: Path) -> str | None:
    try:
        p = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True, timeout=10
        )
        return p.stdout.strip()
    except Exception:
        return None

def content_scan_allowed(path: Path) -> bool:
    lower_parts = {x.lower() for x in path.parts}
    return not any(x in lower_parts for x in NO_CONTENT_SCAN_DIRS)

def path_has_hint(path: Path, hints: tuple[str, ...]) -> bool:
    s = str(path).lower()
    return any(h.lower() in s for h in hints)

def inventory_root(root: Path, *, max_files: int, text_max_bytes: int, hash_model_max_bytes: int,
                   hash_archive_max_bytes: int) -> dict:
    out = {
        "root": str(root),
        "exists": root.exists(),
        "source_candidates": [],
        "model_candidates": [],
        "archive_candidates": [],
        "text_hits": [],
        "files_examined": 0,
        "truncated": False,
    }
    if not root.exists():
        return out

    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIR_NAMES]
        basep = Path(base)
        for name in files:
            out["files_examined"] += 1
            if out["files_examined"] > max_files:
                out["truncated"] = True
                return out
            p = basep / name
            try:
                st = p.stat()
            except OSError:
                continue
            suffix = p.suffix.lower()
            low = name.lower()

            if suffix in TEXT_SUFFIXES and path_has_hint(p, SOURCE_HINTS):
                rec = {"path": rel_or_abs(p, root), "size_bytes": st.st_size}
                if st.st_size <= text_max_bytes:
                    try:
                        rec["sha256"] = sha256_file(p)
                    except OSError:
                        pass
                out["source_candidates"].append(rec)

                if st.st_size <= text_max_bytes and content_scan_allowed(p):
                    try:
                        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
                        matches = []
                        for i, line in enumerate(lines, 1):
                            if any(k.lower() in line.lower() for k in TEXT_KEYWORDS):
                                matches.append({"line": i, "text": line[:500]})
                                if len(matches) >= 20:
                                    break
                        if matches:
                            out["text_hits"].append({"path": rel_or_abs(p, root), "matches": matches})
                    except OSError:
                        pass

            if suffix in MODEL_SUFFIXES and path_has_hint(p, MODEL_HINTS):
                rec = {"path": rel_or_abs(p, root), "size_bytes": st.st_size}
                if st.st_size <= hash_model_max_bytes:
                    try:
                        rec["sha256"] = sha256_file(p)
                    except OSError:
                        pass
                else:
                    rec["sha256"] = None
                    rec["hash_skipped_reason"] = "size_above_limit"
                out["model_candidates"].append(rec)

            archive_like = suffix in ARCHIVE_SUFFIXES or low.endswith(".tar.gz")
            if archive_like and path_has_hint(p, ARCHIVE_HINTS):
                rec = {"path": rel_or_abs(p, root), "size_bytes": st.st_size}
                if st.st_size <= hash_archive_max_bytes:
                    try:
                        rec["sha256"] = sha256_file(p)
                    except OSError:
                        pass
                else:
                    rec["sha256"] = None
                    rec["hash_skipped_reason"] = "size_above_limit"
                out["archive_candidates"].append(rec)
    return out

def main() -> int:
    ap = argparse.ArgumentParser(description="R2.10-D0 zero-reconstruction historical pipeline provenance inventory")
    ap.add_argument("--repo-root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--dataset-root", default=r"D:\I2A\r2-ycb")
    ap.add_argument("--workspace-root", default=r"D:\WORK\RESEARCH\7.Image2Asset")
    ap.add_argument("--model-root", default=r"D:\I2A\models")
    ap.add_argument("--python-root", default=r"D:\I2A\r1-xpu")
    ap.add_argument("--max-files-per-root", type=int, default=50000)
    ap.add_argument("--text-max-bytes", type=int, default=2_000_000)
    ap.add_argument("--hash-model-max-bytes", type=int, default=4_000_000_000)
    ap.add_argument("--hash-archive-max-bytes", type=int, default=5_000_000_000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    repo = Path(a.repo_root).resolve()
    dataset = Path(a.dataset_root).resolve()
    fresh_manifest = dataset / "fresh_dev100_r2_10" / "manifest.json"
    out_path = Path(a.out).resolve() if a.out else repo / "r2_10_d0_historical_pipeline_provenance.json"

    manifest_exists = fresh_manifest.exists()
    manifest_sha = sha256_file(fresh_manifest) if manifest_exists else None
    manifest_ok = manifest_sha == EXPECTED_MANIFEST_SHA256

    roots = []
    seen = set()
    for kind, raw in [
        ("workspace", a.workspace_root),
        ("model", a.model_root),
        ("python_runtime", a.python_root),
    ]:
        p = Path(raw).resolve()
        key = str(p).lower()
        if key in seen:
            continue
        seen.add(key)
        inv = inventory_root(
            p,
            max_files=a.max_files_per_root,
            text_max_bytes=a.text_max_bytes,
            hash_model_max_bytes=a.hash_model_max_bytes,
            hash_archive_max_bytes=a.hash_archive_max_bytes,
        )
        inv["kind"] = kind
        roots.append(inv)

    source_count = sum(len(x["source_candidates"]) for x in roots)
    model_count = sum(len(x["model_candidates"]) for x in roots)
    archive_count = sum(len(x["archive_candidates"]) for x in roots)
    text_hit_files = sum(len(x["text_hits"]) for x in roots)
    any_truncated = any(x["truncated"] for x in roots)

    report = {
        "stage": STAGE,
        "status": "COMPLETE" if manifest_ok else "BLOCKED_INPUT_MANIFEST_INTEGRITY",
        "inventory_verdict": "D0_PROVENANCE_INVENTORY_COLLECTED" if manifest_ok else "D0_PROVENANCE_INVENTORY_NOT_VALID",
        "scientific_verdict": "NONE",
        "expected_fresh_manifest_sha256": EXPECTED_MANIFEST_SHA256,
        "fresh_manifest": str(fresh_manifest),
        "fresh_manifest_exists": manifest_exists,
        "fresh_manifest_sha256": manifest_sha,
        "fresh_manifest_integrity_pass": manifest_ok,
        "repo_head": git_head(repo),
        "environment": {
            "python": sys.version,
            "python_implementation": platform.python_implementation(),
            "platform": platform.platform(),
        },
        "inventory_summary": {
            "source_candidate_count": source_count,
            "model_candidate_count": model_count,
            "archive_candidate_count": archive_count,
            "text_hit_file_count": text_hit_files,
            "any_root_truncated": any_truncated,
        },
        "roots": roots,
        "adjudication": {
            "status": "REQUIRES_INDEPENDENT_REVIEW",
            "allowed_final_verdicts": [
                "HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE",
                "HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE",
                "HISTORICAL_PIPELINE_CHANGED_REQUIRES_QUALIFICATION",
            ],
            "note": "Inventory collection does not itself claim exact pipeline identity.",
        },
        "governance": {
            "reconstruction_performed": False,
            "scoring_performed": False,
            "review_labels_accessed": False,
            "gt_utility_metrics_accessed": False,
            "holdout_accessed": False,
            "threshold_selection_performed": False,
            "archives_extracted": False,
            "model_loaded": False,
        },
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "stage": STAGE,
        "status": report["status"],
        "inventory_verdict": report["inventory_verdict"],
        "fresh_manifest_integrity_pass": manifest_ok,
        "source_candidate_count": source_count,
        "model_candidate_count": model_count,
        "archive_candidate_count": archive_count,
        "text_hit_file_count": text_hit_files,
        "any_root_truncated": any_truncated,
        "report": str(out_path),
    }, indent=2))
    return 0 if manifest_ok else 2

if __name__ == "__main__":
    raise SystemExit(main())
