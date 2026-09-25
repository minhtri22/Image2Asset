from __future__ import annotations

import argparse
import time
from pathlib import Path

from mvp_m2_lib import (
    relative_decision, repair_glb, replace_link_or_copy, reset_render_case,
    scpc_case, sha256_file, write_json,
)
from product_entrypoint_lib import (
    generate_raw_glb, prepare_rgba_input, qualify_local_triposr, safe_stem,
)
from product_smoke_lib import render_standard, validate_glb

DEFAULT_INPUT_DIR = r"D:\I2A\product_ns_v1\fresh_inputs"
DEFAULT_OUTPUT_ROOT = r"D:\I2A\product_ns_v1\fresh_runs"
DEFAULT_HISTORICAL = r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2"
DEFAULT_RUNTIME = r"D:\I2A\r1-xpu"
DEFAULT_MODELS = r"D:\I2A\r1\models"
DEFAULT_BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
DEFAULT_BACKGROUND_PYTHON = r"D:\I2A\product_ns_v1\bgremove\venv\Scripts\python.exe"
DEFAULT_BACKGROUND_MODEL_HOME = r"D:\I2A\product_ns_v1\bgremove\models"
DEFAULT_BACKGROUND_MODEL = "birefnet-general-lite"


def discover_inputs(input_dir: Path, explicit: list[str] | None) -> list[Path]:
    if explicit:
        paths = [Path(x).resolve() for x in explicit]
    else:
        root = Path(input_dir).resolve()
        root.mkdir(parents=True, exist_ok=True)
        paths = sorted(
            p for p in root.iterdir()
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}
        )
    if not (1 <= len(paths) <= 3):
        raise RuntimeError(
            f"fresh MVP smoke requires 1-3 image inputs, found {len(paths)}. "
            f"Put only 1-3 PNG/JPG/JPEG images in {Path(input_dir).resolve()} or pass --input."
        )
    for p in paths:
        if not p.is_file():
            raise RuntimeError(f"input missing: {p}")
    return paths


def main() -> int:
    here = Path(__file__).resolve().parent
    program = here.parent
    repo = program.parents[2]
    ap = argparse.ArgumentParser(description="Image2Asset local MVP product entrypoint")
    ap.add_argument("--input-dir", default=DEFAULT_INPUT_DIR)
    ap.add_argument("--input", action="append")
    ap.add_argument("--output-root", default=DEFAULT_OUTPUT_ROOT)
    ap.add_argument("--historical-root", default=DEFAULT_HISTORICAL)
    ap.add_argument("--runtime-root", default=DEFAULT_RUNTIME)
    ap.add_argument("--models-root", default=DEFAULT_MODELS)
    ap.add_argument("--blender", default=DEFAULT_BLENDER)
    ap.add_argument("--renderer", default=str(repo / "research/archive/r2_4_b/blender/render_neutral_multiview.py"))
    ap.add_argument("--background-python", default=DEFAULT_BACKGROUND_PYTHON)
    ap.add_argument("--background-model-home", default=DEFAULT_BACKGROUND_MODEL_HOME)
    ap.add_argument("--background-model", default=DEFAULT_BACKGROUND_MODEL)
    ap.add_argument(
        "--background-worker",
        default=str(repo / "research/current/product_north_star_v1/src/background_remove_worker.py"),
    )
    args = ap.parse_args()

    inputs = discover_inputs(Path(args.input_dir), args.input)
    out = Path(args.output_root).resolve()
    out.mkdir(parents=True, exist_ok=True)
    summary_path = out / "product_entrypoint_summary.json"
    qualification = qualify_local_triposr(Path(args.historical_root), Path(args.runtime_root), Path(args.models_root))
    print("TRIPOSR XPU QUALIFIED :", qualification["runtime_probe"], flush=True)

    summary = {
        "stage": "PRODUCT-NS-V1-FRESH-ENTRYPOINT",
        "status": "RUNNING",
        "architecture": "A_LITE_INPUT_PREP_TO_LOCAL_TRIPOSR_TO_TRANSACTIONAL_SMART_MESH_TO_E_LITE",
        "input_count": len(inputs),
        "started_unix": time.time(),
        "qualification": qualification,
        "cases": [],
        "holdout100": "SEALED",
        "scientific_claim": False,
    }
    write_json(summary_path, summary)

    for index, source in enumerate(inputs, 1):
        source_sha = sha256_file(source)
        case_id = f"{safe_stem(source)}__{source_sha[:10]}"
        case_root = out / case_id
        print(f"\n[{index}/{len(inputs)}] FRESH CASE {case_id}", flush=True)
        row = {"case_id": case_id, "source_path": str(source), "status": "RUNNING"}
        try:
            prepared = prepare_rgba_input(
                source,
                case_root / "prepared" / "source_rgba.png",
                background_python=Path(args.background_python),
                background_worker=Path(args.background_worker),
                background_model=args.background_model,
                background_model_home=Path(args.background_model_home),
            )
            prep_mode = "BACKGROUND_REMOVED" if prepared["background_removal_applied"] else "ALPHA_REUSED"
            print("  INPUT PREPARED    :", prepared["prepared_path"], flush=True)
            print("  INPUT PREP MODE   :", prep_mode, flush=True)
            raw_generation = generate_raw_glb(
                Path(prepared["prepared_path"]), prepared["prepared_sha256"], case_id, case_root,
                Path(args.historical_root), Path(args.runtime_root), Path(args.models_root),
            )
            raw_source_glb = Path(raw_generation["artifact_path"])
            validate_glb(raw_source_glb)
            raw_glb = case_root / "raw" / "asset.glb"
            replace_link_or_copy(raw_source_glb, raw_glb)
            raw_validation = validate_glb(raw_glb)
            print("  RAW GLB           :", raw_glb.resolve(), flush=True)
            print("  RAW GENERATION    :", "REUSED" if raw_generation.get("resume") else "FRESH", flush=True)

            raw_render_root = case_root / "raw" / "neutral_renders"
            reset_render_case(raw_render_root, case_id)
            raw_render_paths = render_standard(raw_glb, case_id, raw_render_root, Path(args.blender), Path(args.renderer))
            raw_render_dir = Path(raw_render_paths[0]).parent
            raw_scpc = scpc_case(Path(prepared["prepared_path"]), raw_render_dir)

            repaired_glb = case_root / "repaired" / "asset.glb"
            repair = repair_glb(raw_glb, repaired_glb)
            write_json(case_root / "repaired" / "repair_manifest.json", repair)

            if repair.get("status") != "REPAIR_CANDIDATE_READY":
                repaired_scpc = raw_scpc
                repaired_render_dir = raw_render_dir
                decision = {"decision": "REVERT_RAW", "reason": "repair_candidate_unavailable"}
            elif not repair.get("repair_changed"):
                repaired_scpc = raw_scpc
                repaired_render_dir = raw_render_dir
                decision = relative_decision(repair, raw_scpc, repaired_scpc)
            else:
                repaired_render_root = case_root / "repaired" / "neutral_renders"
                reset_render_case(repaired_render_root, case_id)
                repaired_render_paths = render_standard(
                    repaired_glb, case_id, repaired_render_root, Path(args.blender), Path(args.renderer)
                )
                repaired_render_dir = Path(repaired_render_paths[0]).parent
                repaired_scpc = scpc_case(Path(prepared["prepared_path"]), repaired_render_dir)
                decision = relative_decision(repair, raw_scpc, repaired_scpc)

            selected_repaired = decision["decision"] == "KEEP_REPAIRED"
            selected_glb = repaired_glb if selected_repaired else raw_glb
            selected_render_dir = repaired_render_dir if selected_repaired else raw_render_dir
            final_glb = case_root / "final" / "asset.glb"
            final_mode = replace_link_or_copy(selected_glb, final_glb)
            final_validation = validate_glb(final_glb)

            preview_views = ["d+0+0+1", "d+1+0+0", "d+1-1+1"]
            previews = []
            for view_id in preview_views:
                src = selected_render_dir / f"{view_id}.png"
                dst = case_root / "final" / "previews" / f"{view_id}.png"
                replace_link_or_copy(src, dst)
                previews.append(str(dst.resolve()))

            row = {
                "case_id": case_id,
                "status": "SUCCESS",
                "source": prepared,
                "raw_generation": raw_generation,
                "raw_asset": raw_validation,
                "raw_scpc": raw_scpc,
                "repair": repair,
                "repaired_scpc": repaired_scpc,
                "decision": decision,
                "selected": "REPAIRED" if selected_repaired else "RAW",
                "final_asset": final_validation,
                "final_materialization": final_mode,
                "preview_paths": previews,
            }
            write_json(case_root / "case_result.json", row)
            print("  DECISION          :", decision["decision"], flush=True)
            print("  FINAL GLB         :", final_glb.resolve(), flush=True)
            print("  FINAL SHA256      :", final_validation["sha256"], flush=True)
        except Exception as exc:
            row.update(status="FAILED", error_type=type(exc).__name__, error=str(exc))
            write_json(case_root / "case_result.json", row)
            summary["cases"].append(row)
            summary["status"] = "PARTIAL"
            summary["finished_unix"] = time.time()
            write_json(summary_path, summary)
            print("  FAIL              :", exc, flush=True)
            raise
        summary["cases"].append(row)
        write_json(summary_path, summary)

    summary["status"] = "COMPLETE"
    summary["finished_unix"] = time.time()
    summary["elapsed_seconds"] = summary["finished_unix"] - summary["started_unix"]
    summary["success_cases"] = sum(x.get("status") == "SUCCESS" for x in summary["cases"])
    summary["fresh_generations"] = sum(not x.get("raw_generation", {}).get("resume", False) for x in summary["cases"])
    summary["resumed_generations"] = sum(bool(x.get("raw_generation", {}).get("resume", False)) for x in summary["cases"])
    summary["keep_repaired"] = sum(x.get("decision", {}).get("decision") == "KEEP_REPAIRED" for x in summary["cases"])
    summary["revert_raw"] = sum(x.get("decision", {}).get("decision") == "REVERT_RAW" for x in summary["cases"])
    summary["noop_raw"] = sum(x.get("decision", {}).get("decision") == "KEEP_RAW_NOOP" for x in summary["cases"])
    summary["background_removed_cases"] = sum(
        bool(x.get("source", {}).get("background_removal_applied")) for x in summary["cases"]
    )
    summary["alpha_reused_cases"] = sum(
        x.get("status") == "SUCCESS"
        and not bool(x.get("source", {}).get("background_removal_applied"))
        for x in summary["cases"]
    )
    write_json(summary_path, summary)

    print("\n" + "=" * 78)
    print("IMAGE2ASSET FRESH PRODUCT ENTRYPOINT COMPLETE")
    print("OUTPUT ROOT       :", out)
    print("PRIMARY ARTIFACT  :", summary_path)
    print("SUCCESS CASES     :", f"{summary['success_cases']}/{len(inputs)}")
    print("FRESH GENERATIONS :", summary["fresh_generations"])
    print("RESUMED           :", summary["resumed_generations"])
    print("KEEP REPAIRED     :", summary["keep_repaired"])
    print("REVERT RAW        :", summary["revert_raw"])
    print("RAW NOOP          :", summary["noop_raw"])
    print("BG REMOVED        :", summary["background_removed_cases"])
    print("ALPHA REUSED      :", summary["alpha_reused_cases"])
    print("SHA256            :", sha256_file(summary_path))
    print("UPLOAD THIS FILE  :", summary_path)
    print("=" * 78)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())