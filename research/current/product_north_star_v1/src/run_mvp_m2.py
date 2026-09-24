from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from mvp_m2_lib import (
    VIEW_IDS,
    link_or_copy,
    replace_link_or_copy,
    reset_render_case,
    relative_decision,
    repair_glb,
    resolve_historical_render_dir,
    scpc_case,
    sha256_file,
    write_json,
)
from product_smoke_lib import pick_previews, render_standard, resolve_baseline, validate_glb

DEFAULT_OUT = r"D:\I2A\product_ns_v1\mvp_m2"
DEFAULT_BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"


def main() -> int:
    here = Path(__file__).resolve().parent
    program = here.parent
    repo = program.parents[2]

    ap = argparse.ArgumentParser(description="Image2Asset Product NS v1 M2 MVP smoke")
    ap.add_argument("--config", default=str(program / "smoke_cases.json"))
    ap.add_argument("--cases", default="all")
    ap.add_argument("--output-root", default=DEFAULT_OUT)
    ap.add_argument("--blender", default=DEFAULT_BLENDER)
    ap.add_argument("--renderer", default=str(repo / "research/archive/r2_4_b/blender/render_neutral_multiview.py"))
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    wanted = None if args.cases == "all" else {x.strip() for x in args.cases.split(",") if x.strip()}
    cases = [c for c in cfg["cases"] if wanted is None or c["case_id"] in wanted]
    if not cases:
        raise RuntimeError("no M2 smoke cases selected")
    if wanted is not None and wanted != {c["case_id"] for c in cases}:
        raise RuntimeError("unknown M2 smoke case(s)")

    out = Path(args.output_root).resolve()
    out.mkdir(parents=True, exist_ok=True)
    summary_path = out / "mvp_m2_summary.json"
    summary = {
        "stage": "PRODUCT-NS-V1-MVP-M2-SMOKE",
        "status": "RUNNING",
        "mode": "SMALL_SAMPLE_PRODUCT_SMOKE",
        "architecture": "C_PLUS_D_PLUS_E_LITE",
        "started_unix": time.time(),
        "case_count": len(cases),
        "cases": [],
        "holdout100": "SEALED",
    }
    write_json(summary_path, summary)

    preview_views = cfg["preview_view_ids"]

    for index, case in enumerate(cases, 1):
        cid = case["case_id"]
        print(f"\n[{index}/{len(cases)}] M2 CASE {cid}", flush=True)
        case_root = out / cid
        row = {"case_id": cid, "cohort": case["cohort"], "status": "RUNNING"}
        try:
            raw_manifest = resolve_baseline(case, case_root / "raw", preview_views)
            raw_glb = Path(raw_manifest["asset_path"])
            validate_glb(raw_glb)
            raw_render_dir = resolve_historical_render_dir(case)
            print("  RAW REUSED        :", raw_glb, flush=True)
            print("  RAW RENDERS REUSED:", raw_render_dir, flush=True)

            repaired_glb = case_root / "repaired" / "asset.glb"
            repair = repair_glb(raw_glb, repaired_glb)
            write_json(case_root / "repaired" / "repair_manifest.json", repair)
            print("  REPAIR STATUS     :", repair["status"], flush=True)

            if repair.get("status") == "REPAIR_CANDIDATE_READY":
                validate_glb(repaired_glb)

            raw_scpc = scpc_case(Path(case["source_path"]), raw_render_dir)

            if repair.get("status") != "REPAIR_CANDIDATE_READY":
                repaired_scpc = raw_scpc
                decision = {"decision": "REVERT_RAW", "reason": "repair_candidate_unavailable"}
                repaired_render_dir = None
            elif not repair.get("repair_changed"):
                repaired_scpc = raw_scpc
                decision = relative_decision(repair, raw_scpc, repaired_scpc)
                repaired_render_dir = raw_render_dir
            else:
                repaired_render_root = case_root / "repaired" / "neutral_renders"
                render_cache_reset = reset_render_case(repaired_render_root, cid)
                print("  RENDER CACHE RESET:", render_cache_reset, flush=True)
                repaired_render_paths = render_standard(
                    repaired_glb,
                    cid,
                    repaired_render_root,
                    Path(args.blender),
                    Path(args.renderer),
                )
                repaired_render_dir = Path(repaired_render_paths[0]).parent
                repaired_scpc = scpc_case(Path(case["source_path"]), repaired_render_dir)
                decision = relative_decision(repair, raw_scpc, repaired_scpc)

            selected_repaired = decision["decision"] == "KEEP_REPAIRED"
            selected_glb = repaired_glb if selected_repaired else raw_glb
            final_glb = case_root / "final" / "asset.glb"
            materialization = replace_link_or_copy(selected_glb, final_glb)
            final_validation = validate_glb(final_glb)

            selected_render_dir = repaired_render_dir if selected_repaired else raw_render_dir
            preview_paths = []
            for view_id in preview_views:
                src = Path(selected_render_dir) / f"{view_id}.png"
                dst = case_root / "final" / "previews" / f"{view_id}.png"
                replace_link_or_copy(src, dst)
                preview_paths.append(str(dst.resolve()))

            row = {
                "case_id": cid,
                "cohort": case["cohort"],
                "status": "SUCCESS",
                "source_path": str(Path(case["source_path"]).resolve()),
                "raw_asset": str(raw_glb.resolve()),
                "raw_asset_sha256": sha256_file(raw_glb),
                "repair": repair,
                "raw_scpc": raw_scpc,
                "repaired_scpc": repaired_scpc,
                "decision": decision,
                "selected": "REPAIRED" if selected_repaired else "RAW",
                "final_asset": final_validation,
                "final_materialization": materialization,
                "preview_paths": preview_paths,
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
    summary["success_cases"] = sum(row["status"] == "SUCCESS" for row in summary["cases"])
    summary["keep_repaired"] = sum(row.get("decision", {}).get("decision") == "KEEP_REPAIRED" for row in summary["cases"])
    summary["revert_raw"] = sum(row.get("decision", {}).get("decision") == "REVERT_RAW" for row in summary["cases"])
    summary["noop_raw"] = sum(row.get("decision", {}).get("decision") == "KEEP_RAW_NOOP" for row in summary["cases"])
    write_json(summary_path, summary)

    print("\n" + "=" * 76)
    print("PRODUCT NS V1 MVP M2 SMOKE COMPLETE")
    print("OUTPUT ROOT       :", out)
    print("PRIMARY ARTIFACT  :", summary_path.resolve())
    print("SUCCESS CASES     :", f"{summary['success_cases']}/{len(cases)}")
    print("KEEP REPAIRED     :", summary["keep_repaired"])
    print("REVERT RAW        :", summary["revert_raw"])
    print("RAW NOOP          :", summary["noop_raw"])
    print("SHA256            :", sha256_file(summary_path))
    print("UPLOAD THIS FILE  :", summary_path.resolve())
    print("=" * 76)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())