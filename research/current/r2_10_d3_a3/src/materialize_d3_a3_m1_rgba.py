from __future__ import annotations
import argparse, hashlib, json, platform, sys
from pathlib import Path
import numpy as np
from PIL import Image, __version__ as PIL_VERSION

STAGE = "R2.10-D3-A3-M1"
PASS_VERDICT = "D3_A3_M1_RGBA_MATERIALIZATION_PASS"
EXPECTED_SOURCE_MANIFEST_SHA = "b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a"

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def canonical_manifest_digest(manifest: dict) -> str:
    core = {k: v for k, v in manifest.items() if k not in {'canonical_manifest_sha256','canonicalization','status','holdout100'}}
    payload = json.dumps(core, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def compose_rgba(rgb: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, float]:
    if rgb.dtype != np.uint8 or mask.dtype != np.uint8:
        raise RuntimeError("RGB and mask must be uint8")
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise RuntimeError("RGB must be HxWx3")
    if mask.ndim != 2 or rgb.shape[:2] != mask.shape:
        raise RuntimeError("RGB/mask dimension mismatch")
    fg = mask != 255
    fg_n = int(np.count_nonzero(fg))
    total = int(fg.size)
    if fg_n == 0 or fg_n == total:
        raise RuntimeError(f"degenerate mask foreground={fg_n} total={total}")
    alpha = np.where(fg, 255, 0).astype(np.uint8)
    rgba = np.dstack([rgb, alpha])
    return rgba, fg_n / total

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset-root", default=r"D:\I2A\r2-ycb")
    ap.add_argument("--source-manifest", default="evidence/r2_10/d3/a3/m0_source_hash_manifest.json")
    ap.add_argument("--out-root", default=r"D:\I2A\r2_10_d3_a3_m1")
    args = ap.parse_args()

    dataset_root = Path(args.dataset_root).resolve()
    source_manifest_path = Path(args.source_manifest).resolve()
    out_root = Path(args.out_root).resolve()
    images = out_root / "images"
    images.mkdir(parents=True, exist_ok=True)

    source = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    if source.get("canonical_manifest_sha256") != EXPECTED_SOURCE_MANIFEST_SHA:
        raise RuntimeError("frozen source-manifest digest field mismatch")
    if canonical_manifest_digest(source) != EXPECTED_SOURCE_MANIFEST_SHA:
        raise RuntimeError("frozen source-manifest canonical digest mismatch")
    if source.get("counts") != {"objects":10,"cases":100,"rgb":100,"mask":100,"files":200}:
        raise RuntimeError("source-manifest exact counts mismatch")

    idx = {(x["object_id"], x["view_id"], x["kind"]): x for x in source["files"]}
    if len(idx) != 200:
        raise RuntimeError("source-manifest key count is not 200")

    cases = []
    source_hash_mismatches = 0
    reopen_mismatch_pixels = 0
    degenerate_masks = []

    for obj in source["objects"]:
        for view in source["views"]:
            vid = view["view_id"]
            rgb_ev = idx[(obj, vid, "rgb")]
            mask_ev = idx[(obj, vid, "mask")]
            rgb_path = dataset_root / Path(rgb_ev["relative_path"])
            mask_path = dataset_root / Path(mask_ev["relative_path"])
            if not rgb_path.is_file() or not mask_path.is_file():
                raise RuntimeError(f"{obj} {vid}: source file missing")
            if rgb_path.stat().st_size != rgb_ev['bytes'] or mask_path.stat().st_size != mask_ev['bytes']:
                raise RuntimeError(f"{obj} {vid}: source size mismatch")
            rgb_sha = sha256_file(rgb_path)
            mask_sha = sha256_file(mask_path)
            if rgb_sha != rgb_ev["sha256"] or mask_sha != mask_ev["sha256"]:
                source_hash_mismatches += 1
                raise RuntimeError(f"{obj} {vid}: source SHA mismatch")

            rgb = np.asarray(Image.open(rgb_path).convert("RGB"), dtype=np.uint8)
            mask = np.asarray(Image.open(mask_path).convert("L"), dtype=np.uint8)
            try:
                rgba, foreground_fraction = compose_rgba(rgb, mask)
            except RuntimeError:
                degenerate_masks.append(f"{obj}__{vid}")
                raise

            case_id = f"{obj}__{vid}"
            output_path = images / f"{case_id}.png"
            Image.fromarray(rgba, mode="RGBA").save(output_path, format="PNG")
            reopened = np.asarray(Image.open(output_path).convert("RGBA"), dtype=np.uint8)
            bad = int(np.count_nonzero(np.any(reopened != rgba, axis=2)))
            reopen_mismatch_pixels += bad
            if bad:
                raise RuntimeError(f"{case_id}: reopen mismatch pixels={bad}")

            cases.append({
                "id": case_id, "object_id": obj, "view_id": vid, "camera": view["camera"], "angle": view["angle"],
                "source_rgb": str(rgb_path), "source_mask": str(mask_path),
                "source_rgb_sha256": rgb_sha, "source_mask_sha256": mask_sha,
                "foreground_fraction": foreground_fraction, "raw_rgba_sha256": sha256_bytes(rgba.tobytes(order="C")),
                "input_png": f"images/{case_id}.png", "png_sha256": sha256_file(output_path),
                "width": int(rgba.shape[1]), "height": int(rgba.shape[0])
            })

    case_ids = [x["id"] for x in cases]
    if len(cases) != 100 or len(set(case_ids)) != 100:
        raise RuntimeError("exact100 case identity invariant failed")
    disk_pngs = sorted(images.glob("*.png"))
    if len(disk_pngs) != 100:
        raise RuntimeError(f"output PNG count={len(disk_pngs)} expected=100")

    manifest = {
        "stage": STAGE, "status": "COMPLETE", "verdict": PASS_VERDICT,
        "dataset": "YCB-D3-A3-fresh100", "case_count": 100,
        "identities": source["objects"], "views": source["views"],
        "source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA,
        "input_contract": {"source":"M0 exact200 verified RGB + official YCB PBM","pbm_background_value":255,"foreground_rule":"pixel != 255","alpha_rule":"foreground=255, background=0","background_rgb_policy":"preserve_source_rgb"},
        "integrity": {"source_hash_mismatches":source_hash_mismatches,"degenerate_masks":degenerate_masks,"reopen_mismatch_pixels":reopen_mismatch_pixels,"png_count":100,"case_ids_unique":True},
        "environment": {"python":sys.version,"python_implementation":platform.python_implementation(),"pillow":PIL_VERSION,"numpy":np.__version__},
        "cases": cases,
        "governance": {"reconstruction_performed":False,"neutral_rendering_performed":False,"scoring_performed":False,"review_labels_accessed":False,"gt_utility_metrics_accessed":False,"holdout_accessed":False}
    }
    out_root.mkdir(parents=True, exist_ok=True)
    manifest_path = out_root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    result = {
        "stage":STAGE,"status":"COMPLETE","verdict":PASS_VERDICT,"case_count":100,"png_count":100,
        "manifest":str(manifest_path),"manifest_sha256":sha256_file(manifest_path),"source_manifest_sha256":EXPECTED_SOURCE_MANIFEST_SHA,
        "source_hash_mismatches":0,"degenerate_masks":[],"reopen_mismatch_pixels":0,
        "reconstruction_performed":False,"neutral_rendering_performed":False,"scoring_performed":False,"review_labels_accessed":False,"gt_utility_metrics_accessed":False,"holdout_accessed":False
    }
    (out_root / "materialization_result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
