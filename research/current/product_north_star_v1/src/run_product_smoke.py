from __future__ import annotations
import argparse,os,time
from pathlib import Path
from product_smoke_lib import Tripo,generate_tripo,pick_previews,read_json,render_standard,resolve_baseline,write_json
DEFAULT_OUT=r"D:\I2A\product_ns_v1\smoke_p0";DEFAULT_BLENDER=r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
def main():
    here=Path(__file__).resolve().parent;program=here.parent;repo=program.parents[2]
    ap=argparse.ArgumentParser();ap.add_argument("--config",default=str(program/"smoke_cases.json"));ap.add_argument("--cases",default="all")
    ap.add_argument("--lane",choices=["baseline","tripo","both"],default="both");ap.add_argument("--output-root",default=DEFAULT_OUT)
    ap.add_argument("--blender",default=DEFAULT_BLENDER);ap.add_argument("--renderer",default=str(repo/"research/archive/r2_4_b/blender/render_neutral_multiview.py"))
    ap.add_argument("--tripo-model",default=os.environ.get("TRIPO_MODEL","v3.1-20260211"));ap.add_argument("--tripo-base-url",default=os.environ.get("TRIPO_BASE_URL","https://openapi.tripo3d.ai/v3"))
    ap.add_argument("--poll-seconds",type=float,default=5);ap.add_argument("--timeout-seconds",type=float,default=1800);ap.add_argument("--skip-standardized-render",action="store_true");ap.add_argument("--with-texture",action="store_true");a=ap.parse_args()
    cfg=read_json(Path(a.config));wanted=None if a.cases=="all" else {x.strip() for x in a.cases.split(",") if x.strip()}
    cases=[c for c in cfg["cases"] if wanted is None or c["case_id"] in wanted]
    if not cases:raise RuntimeError("no smoke cases selected")
    if wanted is not None and wanted!={c["case_id"] for c in cases}:raise RuntimeError("unknown smoke case(s)")
    out=Path(a.output_root).resolve();out.mkdir(parents=True,exist_ok=True);views=cfg["preview_view_ids"];key=os.environ.get("TRIPO_API_KEY","")
    if a.lane in {"tripo","both"} and not key:raise RuntimeError("TRIPO_API_KEY required for tripo lane; environment only, never written")
    balance=None
    required_credits=30.0 if a.with_texture else 20.0
    if a.lane in {"tripo","both"}:
        balance=Tripo(key,a.tripo_base_url).balance();print("TRIPO BALANCE      : available={} frozen={}".format(balance.get("balance"),balance.get("frozen")),flush=True)
        print("TRIPO P0 MODE      : {} (requires >= {} credits/case)".format("TEXTURED_PBR" if a.with_texture else "GEOMETRY_ONLY",required_credits),flush=True)
        available=float(balance.get("balance",0.0))
        if available < required_credits:
            blocked={"stage":"PRODUCT-NS-V1-P0-SMOKE","status":"BLOCKED_INSUFFICIENT_CREDIT","lane":a.lane,"tripo_model":a.tripo_model,"with_texture":a.with_texture,"required_credits_per_case":required_credits,"tripo_balance_preflight":balance,"cases":[],"holdout100":"SEALED"}
            sp=out/"smoke_summary.json";write_json(sp,blocked)
            print("P0 BLOCKED         : insufficient Tripo API credit; no generation task created",flush=True)
            print("PRIMARY ARTIFACT   :",sp.resolve(),flush=True)
            return 4
    summary={"stage":"PRODUCT-NS-V1-P0-SMOKE","status":"RUNNING","started_unix":time.time(),"lane":a.lane,"tripo_model":a.tripo_model if a.lane!="baseline" else None,"with_texture":a.with_texture,"required_credits_per_case":required_credits if a.lane!="baseline" else 0.0,"tripo_balance_preflight":balance,"cases":[],"holdout100":"SEALED"}
    sp=out/"smoke_summary.json";write_json(sp,summary)
    for i,c in enumerate(cases,1):
        cid=c["case_id"];print(f"\n[{i}/{len(cases)}] CASE {cid}",flush=True);row={"case_id":cid,"cohort":c["cohort"],"lanes":{}}
        try:
            if a.lane in {"baseline","both"}:
                m=resolve_baseline(c,out/cid/"historical_triposr",views);row["lanes"]["historical_triposr"]=m;print("  baseline REUSED:",m["asset_path"],flush=True)
            if a.lane in {"tripo","both"}:
                lane=out/cid/"tripo";m=generate_tripo(c,lane,key,a.tripo_model,a.poll_seconds,a.timeout_seconds,a.tripo_base_url,with_texture=a.with_texture)
                if not a.skip_standardized_render:
                    rr=render_standard(Path(m["asset_path"]),cid,lane/"standardized_renders",Path(a.blender),Path(a.renderer));m["standardized_render_paths"]=rr;m["preview_paths"]=pick_previews(rr,views);m["standardized_render_success"]=True;write_json(lane/"manifest.json",m)
                row["lanes"]["tripo"]=m;print("  tripo SUCCESS:",m["asset_path"],flush=True)
            row["status"]="SUCCESS";summary["cases"].append(row);write_json(sp,summary)
        except Exception as e:
            row.update(status="FAILED",error_type=type(e).__name__,error=str(e));summary["cases"].append(row);summary["status"]="PARTIAL";summary["finished_unix"]=time.time();write_json(sp,summary);print("  FAIL:",e,flush=True);raise
    summary["status"]="COMPLETE";summary["finished_unix"]=time.time();summary["elapsed_seconds"]=summary["finished_unix"]-summary["started_unix"];summary["success_cases"]=sum(x["status"]=="SUCCESS" for x in summary["cases"]);summary["failed_cases"]=len(cases)-summary["success_cases"];write_json(sp,summary)
    print("\n"+"="*72);print("PRODUCT P0 SMOKE COMPLETE");print("OUTPUT ROOT       :",out);print("PRIMARY ARTIFACT  :",sp.resolve());print(f"SUCCESS CASES     : {summary['success_cases']}/{len(cases)}");print("FAILED CASES      :",summary["failed_cases"]);print("UPLOAD THIS FILE  :",sp.resolve());print("="*72);return 0
if __name__=="__main__":raise SystemExit(main())