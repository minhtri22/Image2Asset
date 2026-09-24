from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
PROGRAM = HERE.parent
REPO = PROGRAM.parents[2]
MANIFEST = PROGRAM / "PRODUCT_USABILITY_ENVELOPE_V0_1_MANIFEST.json"
ENTRYPOINT = HERE / "run_product_entrypoint.py"
DEFAULT_OUT = Path(r"D:\I2A\product_ns_v1\usability_envelope_v0_1")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def safe_slot(name: str) -> str:
    out = "".join(c if c.isalnum() or c in "._-" else "_" for c in name).strip("._-")
    return out or "character"



def inspect_alpha(path: Path) -> dict:
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        alpha = rgba.getchannel("A")
        lo, hi = alpha.getextrema()
        return {
            "alpha_min": int(lo),
            "alpha_max": int(hi),
            "has_transparency": bool(lo < 255),
            "mode": im.mode,
            "width": int(im.width),
            "height": int(im.height),
        }



def resolved_cases(manifest: dict) -> tuple[list[dict], list[str]]:
    cases = [dict(x) for x in manifest["fixed_cases"]]
    missing = []
    for row in cases:
        p = Path(row["source_path"])
        if not p.is_file():
            missing.append(f"{row['slot_id']}: missing {p}")
            row["available"] = False
            continue
        actual = sha256_file(p)
        if actual != row["source_sha256"]:
            raise RuntimeError(f"{row['slot_id']}: source SHA drift: {actual}")
        row["available"] = True

    dyn = manifest["dynamic_character_inputs"]
    char_dir = Path(dyn["directory"])
    char_dir.mkdir(parents=True, exist_ok=True)
    chars = sorted(char_dir.glob("*.png"))
    if len(chars) > dyn["required_total"]:
        raise RuntimeError(
            f"character input folder has {len(chars)} PNGs; expected at most {dyn['required_total']}: {char_dir}"
        )
    for idx in range(dyn["required_total"]):
        if idx >= len(chars):
            missing.append(f"E{9+idx:02d}_CHARACTER_{idx+2}: pending user character PNG in {char_dir}")
            continue
        p = chars[idx].resolve()
        alpha = inspect_alpha(p)
        ready = bool(alpha["has_transparency"])
        cases.append({
            "slot_id": f"E{9+idx:02d}_CHARACTER_{idx+2}_{safe_slot(p.stem)}",
            "mvp_role": dyn["mvp_role"],
            "category": dyn["category"],
            "source_kind": "USER_SUPPLIED_EXISTING_IMAGE",
            "case_id": None,
            "source_path": str(p),
            "source_sha256": sha256_file(p),
            "available": True,
            "input_ready": ready,
            "input_alpha": alpha,
        })
        if not ready:
            missing.append(
                f"E{9+idx:02d}_CHARACTER_{idx+2}_{safe_slot(p.stem)}: "
                f"INPUT_NOT_READY_OPAQUE_BACKGROUND {p}"
            )
    return cases, missing


def valid_completed_case(slot_root: Path, source_sha: str) -> dict | None:
    summary_path = slot_root / "product_entrypoint_summary.json"
    if not summary_path.is_file():
        return None
    try:
        summary = load_json(summary_path)
        if summary.get("status") != "COMPLETE" or summary.get("success_cases") != 1:
            return None
        rows = summary.get("cases", [])
        if len(rows) != 1:
            return None
        row = rows[0]
        if row.get("status") != "SUCCESS":
            return None
        if row.get("source", {}).get("source_sha256") != source_sha:
            return None
        final = Path(row.get("final_asset", {}).get("path", ""))
        if not final.is_file():
            return None
        if sha256_file(final) != row.get("final_asset", {}).get("sha256"):
            return None
        return summary
    except Exception:
        return None


def run_one(python: Path, source: Path, slot_root: Path) -> dict:
    slot_root.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(python),
        str(ENTRYPOINT),
        "--input", str(source),
        "--output-root", str(slot_root),
    ]
    started = time.time()
    proc = subprocess.run(cmd, cwd=str(REPO), text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"entrypoint failed rc={proc.returncode}: {source}")
    summary = load_json(slot_root / "product_entrypoint_summary.json")
    summary["_envelope_wall_seconds"] = time.time() - started
    return summary


def make_uat_csv(path: Path, rows: list[dict]) -> None:
    fields = [
        "slot_id","mvp_role","category","source_path","pipeline_status","decision",
        "generation_seconds","case_wall_seconds","final_glb",
        "preview_1","preview_2","preview_3",
        "uat_verdict","dominant_defect","smart_mesh_visual_effect","notes"
    ]
    existing = {}
    if path.is_file():
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            for old in csv.DictReader(f):
                existing[old.get("slot_id","")] = old
    out_rows = []
    for row in rows:
        old = existing.get(row["slot_id"], {})
        merged = {k: row.get(k, "") for k in fields}
        for k in ("uat_verdict","dominant_defect","smart_mesh_visual_effect","notes"):
            if old.get(k):
                merged[k] = old[k]
        out_rows.append(merged)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out_rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-root", default=str(DEFAULT_OUT))
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--preflight-only", action="store_true")
    args = ap.parse_args()

    manifest = load_json(MANIFEST)
    output_root = Path(args.output_root).resolve()
    run_root = output_root / "runs"
    run_root.mkdir(parents=True, exist_ok=True)

    cases, missing = resolved_cases(manifest)
    available = [x for x in cases if x.get("available") and x.get("input_ready", True)]
    print("=== PRODUCT_USABILITY_ENVELOPE_V0_1 ===")
    print("AVAILABLE :", len(available), "/", manifest["target_case_count"])
    print("CORE      :", sum(x["mvp_role"] == "CORE_ENVELOPE" for x in available), "/", manifest["core_envelope_count"])
    print("CHARACTER :", sum(x["mvp_role"] == "NON_BLOCKING_CHARACTER_CHALLENGE" for x in available), "/", manifest["non_blocking_character_challenge_count"])
    invalid_inputs = [x for x in cases if x.get("available") and not x.get("input_ready", True)]
    for row in invalid_inputs:
        print("INPUT BAD :", row["slot_id"], row["source_path"], row.get("input_alpha"))
    for msg in missing:
        print("PENDING   :", msg)

    preflight = {
        "stage": manifest["stage"],
        "status": "READY_PARTIAL" if missing else "READY_COMPLETE",
        "available_cases": len(available),
        "target_case_count": manifest["target_case_count"],
        "missing": missing,
        "invalid_inputs": invalid_inputs,
        "cases": available,
        "holdout100": manifest["holdout100"],
        "project_isolation": manifest["project_isolation"],
    }
    write_json(output_root / "PRECHECK.json", preflight)
    if args.preflight_only:
        return 0

    python = Path(args.python).resolve()
    if not python.is_file():
        raise RuntimeError(f"python missing: {python}")

    aggregate_rows = []
    for idx, case in enumerate(available, 1):
        slot_id = case["slot_id"]
        source = Path(case["source_path"]).resolve()
        slot_root = run_root / slot_id
        print(f"\n[{idx}/{len(available)}] {slot_id}")
        completed = valid_completed_case(slot_root, case["source_sha256"])
        if completed is not None:
            print("  REUSE COMPLETE CASE")
            case_summary = completed
            envelope_wall = 0.0
            reuse = True
        else:
            case_summary = run_one(python, source, slot_root)
            envelope_wall = float(case_summary.pop("_envelope_wall_seconds", 0.0))
            reuse = False

        result = case_summary["cases"][0]
        previews = list(result.get("preview_paths", []))
        aggregate_rows.append({
            "slot_id": slot_id,
            "mvp_role": case["mvp_role"],
            "category": case["category"],
            "source_path": case["source_path"],
            "source_sha256": case["source_sha256"],
            "pipeline_status": result.get("status"),
            "decision": result.get("decision", {}).get("decision"),
            "generation_seconds": result.get("raw_generation", {}).get("elapsed_seconds"),
            "case_wall_seconds": case_summary.get("elapsed_seconds"),
            "envelope_wall_seconds": envelope_wall,
            "reused_completed_case": reuse,
            "final_glb": result.get("final_asset", {}).get("path"),
            "final_sha256": result.get("final_asset", {}).get("sha256"),
            "preview_paths": previews,
            "smart_mesh_structural_changed": bool(result.get("repair", {}).get("repair_changed")),
            "smart_mesh_removed_tiny_components": result.get("repair", {}).get("repair_stats", {}).get("removed_tiny_components"),
        })

    summary = {
        "stage": manifest["stage"],
        "status": "COMPLETE_10" if len(aggregate_rows) == manifest["target_case_count"] else "PARTIAL_PENDING_OR_INVALID_CHARACTER_INPUTS",
        "target_case_count": manifest["target_case_count"],
        "executed_or_reused_case_count": len(aggregate_rows),
        "core_case_count": sum(x["mvp_role"] == "CORE_ENVELOPE" for x in aggregate_rows),
        "character_challenge_count": sum(x["mvp_role"] == "NON_BLOCKING_CHARACTER_CHALLENGE" for x in aggregate_rows),
        "pending": missing,
        "invalid_inputs": invalid_inputs,
        "pipeline_success_count": sum(x["pipeline_status"] == "SUCCESS" for x in aggregate_rows),
        "keep_repaired": sum(x["decision"] == "KEEP_REPAIRED" for x in aggregate_rows),
        "keep_raw_noop": sum(x["decision"] == "KEEP_RAW_NOOP" for x in aggregate_rows),
        "revert_raw": sum(x["decision"] == "REVERT_RAW" for x in aggregate_rows),
        "cases": aggregate_rows,
        "holdout100": manifest["holdout100"],
        "scientific_claim": False,
        "project_isolation": manifest["project_isolation"],
        "uat_status": "PENDING_MANUAL_VISUAL_REVIEW",
    }
    summary_path = output_root / "PRODUCT_USABILITY_ENVELOPE_V0_1_SUMMARY.json"
    write_json(summary_path, summary)

    csv_rows = []
    for x in aggregate_rows:
        previews = x.get("preview_paths", [])
        csv_rows.append({
            "slot_id": x["slot_id"],
            "mvp_role": x["mvp_role"],
            "category": x["category"],
            "source_path": x["source_path"],
            "pipeline_status": x["pipeline_status"],
            "decision": x["decision"],
            "generation_seconds": x["generation_seconds"],
            "case_wall_seconds": x["case_wall_seconds"],
            "final_glb": x["final_glb"],
            "preview_1": previews[0] if len(previews) > 0 else "",
            "preview_2": previews[1] if len(previews) > 1 else "",
            "preview_3": previews[2] if len(previews) > 2 else "",
        })
    uat_path = output_root / "PRODUCT_USABILITY_ENVELOPE_V0_1_UAT.csv"
    make_uat_csv(uat_path, csv_rows)

    print("\n=== ENVELOPE RETURN ===")
    print("STATUS           :", summary["status"])
    print("CASES            :", len(aggregate_rows), "/", manifest["target_case_count"])
    print("PIPELINE SUCCESS :", summary["pipeline_success_count"])
    print("SUMMARY          :", summary_path)
    print("UAT CSV          :", uat_path)
    if missing:
        print("NEXT             : add/fix remaining transparent character PNGs, then rerun; completed slots are reused")
    else:
        print("NEXT             : visual UAT only; do not change the pipeline before review")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())