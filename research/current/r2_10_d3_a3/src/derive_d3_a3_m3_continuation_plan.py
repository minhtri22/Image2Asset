from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

STAGE="R2.10-D3-A3-M3-F1"
PASS_VERDICT="D3_A3_M3_CONTINUATION_PLAN_DERIVATION_PASS"
EXPECTED_F0_AUDIT_SHA="43690c07ff18248886abd49182e206063a5413554a585f62d09386fb0d9a5fa2"
EXPECTED_PARTIAL_INVENTORY_SHA="af348857a1faa19d3e03d2c2e7df3628329b0325a0403265b9a9fb6d6b913b4c"
EXPECTED_FAILURE_RESULT_SHA="84e8fdfdce66ecde34e4a4377598453db6e6b4b2084647c79f001508166cb7d1"
EXPECTED_RENDER_MANIFEST_SHA="19738ea102a668ae6e8bf07fcfd0df6f8f276e117bf13bb0d39be3b3425e3444"
EXPECTED_RENDERER_BLOB="0fb056cd1982769720e7a8f085e19f424858d2f5"
EXPECTED_EXEC_TOKEN="R2.10-D3-A3-M3-E-c663aeb0"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
EXPECTED_EXISTING_PNGS=2420
EXPECTED_REMAINING_CANONICAL=180
EXPECTED_TEMP_RENDER_PNGS=182
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def read_json(p:Path):
    return json.loads(p.read_text(encoding="utf-8"))

def plan_digest(plan_core:dict)->str:
    payload=json.dumps(plan_core,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--f0-audit",default=r"D:\I2A\r2_10_d3_a3_m3\timeout_forensic_audit.json")
    ap.add_argument("--partial-inventory",default=r"D:\I2A\r2_10_d3_a3_m3\partial_render_inventory.json")
    ap.add_argument("--render-manifest",default=r"D:\I2A\r2_10_d3_a3_m3\render_manifest.json")
    ap.add_argument("--render-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--renderer",default=r"research\archive\r2_4_b\blender\render_neutral_multiview.py")
    ap.add_argument("--temp-root",default=r"D:\I2A\r2_10_d3_a3_m3_continuation_temp")
    ap.add_argument("--out",default=r"D:\I2A\r2_10_d3_a3_m3\continuation_plan.json")
    a=ap.parse_args()

    auth=read_json(Path(a.authorization))
    f0_path=Path(a.f0_audit)
    inv_path=Path(a.partial_inventory)
    manifest_path=Path(a.render_manifest)
    render_root=Path(a.render_root)
    renderer=Path(a.renderer)
    temp_root=Path(a.temp_root)
    out=Path(a.out)

    checks=[]
    def check(name,ok,detail):
        checks.append({"name":name,"pass":bool(ok),"detail":detail})

    check("f1_authorization_exact",
          auth.get("status")=="AUTHORIZED_CONTINUATION_PLAN_DERIVATION_ONLY"
          and auth.get("authorized") is True
          and auth.get("authorization_token")=="R2.10-D3-A3-M3-F1-af348857"
          and auth.get("rendering_authorized") is False
          and auth.get("holdout100")=="SEALED",
          {"status":auth.get("status"),"token":auth.get("authorization_token"),
           "rendering_authorized":auth.get("rendering_authorized"),"holdout100":auth.get("holdout100")})

    f0_sha=sha256_file(f0_path) if f0_path.is_file() else None
    inv_sha=sha256_file(inv_path) if inv_path.is_file() else None
    manifest_sha=sha256_file(manifest_path) if manifest_path.is_file() else None
    check("frozen_local_artifact_hashes_exact",
          f0_sha==EXPECTED_F0_AUDIT_SHA and inv_sha==EXPECTED_PARTIAL_INVENTORY_SHA and manifest_sha==EXPECTED_RENDER_MANIFEST_SHA,
          {"f0_audit_expected":EXPECTED_F0_AUDIT_SHA,"f0_audit_actual":f0_sha,
           "inventory_expected":EXPECTED_PARTIAL_INVENTORY_SHA,"inventory_actual":inv_sha,
           "manifest_expected":EXPECTED_RENDER_MANIFEST_SHA,"manifest_actual":manifest_sha})

    f0=read_json(f0_path) if f0_path.is_file() else {}
    check("f0_prefix_partial_pass_exact",
          f0.get("verdict")=="D3_A3_M3_TIMEOUT_FORENSIC_AUDIT_PASS"
          and f0.get("checks_passed")==9 and f0.get("checks_failed")==0
          and f0.get("materialization_state")=="PREFIX_PARTIAL"
          and f0.get("complete_case_count")==93
          and f0.get("partial_case_count")==1
          and f0.get("untouched_case_count")==6
          and f0.get("valid_png_count")==EXPECTED_EXISTING_PNGS
          and f0.get("partial_render_inventory_sha256")==EXPECTED_PARTIAL_INVENTORY_SHA
          and f0.get("holdout100")=="SEALED",
          {"verdict":f0.get("verdict"),"checks_passed":f0.get("checks_passed"),
           "checks_failed":f0.get("checks_failed"),"materialization_state":f0.get("materialization_state"),
           "complete_case_count":f0.get("complete_case_count"),"partial_case_count":f0.get("partial_case_count"),
           "untouched_case_count":f0.get("untouched_case_count"),"valid_png_count":f0.get("valid_png_count"),
           "inventory_sha256":f0.get("partial_render_inventory_sha256")})

    inv=read_json(inv_path) if inv_path.is_file() else {}
    manifest=read_json(manifest_path) if manifest_path.is_file() else []
    ids=[x.get("case_id") for x in manifest if isinstance(x,dict)]
    cases=inv.get("cases",[])
    case_by_id={x.get("case_id"):x for x in cases if isinstance(x,dict)}
    complete=inv.get("complete_cases",[])
    partial=inv.get("partial_cases",[])
    untouched=inv.get("untouched_cases",[])

    structure_ok=(
      inv.get("stage")=="R2.10-D3-A3-M3-F0-PARTIAL-RENDER-INVENTORY"
      and inv.get("source_failure_result_sha256")==EXPECTED_FAILURE_RESULT_SHA
      and inv.get("authorization_token")==EXPECTED_EXEC_TOKEN
      and inv.get("render_manifest_sha256")==EXPECTED_RENDER_MANIFEST_SHA
      and inv.get("materialization_state")=="PREFIX_PARTIAL"
      and inv.get("prefix_consistent") is True
      and inv.get("complete_case_count")==93
      and inv.get("partial_case_count")==1
      and inv.get("untouched_case_count")==6
      and inv.get("valid_png_count")==EXPECTED_EXISTING_PNGS
      and len(cases)==EXPECTED_CASES
      and len(ids)==EXPECTED_CASES
      and len(set(ids))==EXPECTED_CASES
      and len(complete)==93 and len(partial)==1 and len(untouched)==6
      and not inv.get("unexpected_dirs") and not inv.get("root_files")
      and not inv.get("unexpected_files") and not inv.get("malformed")
    )
    check("partial_inventory_structure_exact",structure_ok,{
      "stage":inv.get("stage"),"materialization_state":inv.get("materialization_state"),
      "prefix_consistent":inv.get("prefix_consistent"),"case_rows":len(cases),
      "complete":len(complete),"partial":len(partial),"untouched":len(untouched),
      "valid_png_count":inv.get("valid_png_count")
    })

    expected_complete=ids[:93]
    expected_boundary=ids[93] if len(ids)>=94 else None
    expected_untouched=ids[94:] if len(ids)>=94 else []
    order_ok=(complete==expected_complete and partial==[expected_boundary] and untouched==expected_untouched)
    check("exact_prefix_boundary_and_suffix_identity",order_ok,{
      "complete_prefix_count":len(expected_complete),
      "boundary_case":expected_boundary,
      "untouched_suffix":expected_untouched,
      "complete_matches":complete==expected_complete,
      "partial_matches":partial==[expected_boundary],
      "untouched_matches":untouched==expected_untouched
    })

    boundary=case_by_id.get(expected_boundary,{}) if expected_boundary else {}
    boundary_renders=boundary.get("renders",[])
    existing_views=[x.get("view_id") for x in boundary_renders if isinstance(x,dict)]
    missing_views=boundary.get("missing_views",[])
    boundary_ok=(
      boundary.get("state")=="partial"
      and boundary.get("valid_png_count")==2
      and len(existing_views)==2 and len(set(existing_views))==2
      and all(v in VIEW_IDS for v in existing_views)
      and len(missing_views)==24 and len(set(missing_views))==24
      and set(existing_views).isdisjoint(set(missing_views))
      and set(existing_views)|set(missing_views)==set(VIEW_IDS)
      and not boundary.get("extras") and not boundary.get("malformed")
    )
    check("boundary_exact_two_existing_twentyfour_missing",boundary_ok,{
      "case_id":expected_boundary,"state":boundary.get("state"),
      "valid_png_count":boundary.get("valid_png_count"),
      "existing_views":existing_views,"missing_views":missing_views,
      "extras":boundary.get("extras"),"malformed":boundary.get("malformed")
    })

    row_failures=[]
    rehashed=0
    for cid in ids:
        c=case_by_id.get(cid)
        if not c:
            row_failures.append({"case_id":cid,"reason":"missing_case_row"})
            continue
        expected_count=26 if cid in set(expected_complete) else (2 if cid==expected_boundary else 0)
        if c.get("valid_png_count")!=expected_count:
            row_failures.append({"case_id":cid,"reason":"valid_png_count","expected":expected_count,"actual":c.get("valid_png_count")})
        for r in c.get("renders",[]):
            rel=r.get("relative_path")
            p=(render_root/rel) if rel else None
            if p is None or not p.is_file():
                row_failures.append({"case_id":cid,"reason":"missing_png","relative_path":rel})
                continue
            got=sha256_file(p)
            if got!=r.get("sha256") or p.stat().st_size!=r.get("bytes"):
                row_failures.append({"case_id":cid,"reason":"png_drift","relative_path":rel,
                                     "expected_sha":r.get("sha256"),"actual_sha":got,
                                     "expected_bytes":r.get("bytes"),"actual_bytes":p.stat().st_size})
            else:
                rehashed+=1
    check("all_2420_existing_pngs_rehashed_exact",
          rehashed==EXPECTED_EXISTING_PNGS and not row_failures,
          {"rehashed":rehashed,"expected":EXPECTED_EXISTING_PNGS,
           "failure_count":len(row_failures),"failures":row_failures[:20]})

    renderer_blob=None
    try:
        renderer_blob=subprocess.run(["git","hash-object",str(renderer)],capture_output=True,text=True,check=True,timeout=30).stdout.strip()
    except Exception as e:
        renderer_blob=f"ERROR:{type(e).__name__}:{e}"
    check("historical_renderer_blob_exact",renderer_blob==EXPECTED_RENDERER_BLOB,{
      "expected":EXPECTED_RENDERER_BLOB,"actual":renderer_blob
    })

    active=[]
    try:
        q=subprocess.run(["tasklist","/FI","IMAGENAME eq blender.exe","/FO","CSV","/NH"],
                         capture_output=True,text=True,timeout=20)
        for line in q.stdout.splitlines():
            if line and "INFO:" not in line.upper():
                active.append(line.strip())
    except Exception as e:
        active=[f"PROBE_ERROR:{type(e).__name__}:{e}"]
    check("no_active_blender_process",len(active)==0,{"active_entries":active})

    temp_existing=[]
    if temp_root.exists():
        temp_existing=[str(p) for p in temp_root.rglob("*") if p.is_file() or p.is_dir()][:20]
    check("planned_continuation_temp_root_empty",not temp_existing,{
      "path":str(temp_root),"existing":temp_existing
    })

    continuation_case_ids=[expected_boundary]+expected_untouched if expected_boundary else []
    new_canonical=24+len(expected_untouched)*26
    temp_renders=len(continuation_case_ids)*26
    arithmetic_ok=(
      len(continuation_case_ids)==7
      and new_canonical==EXPECTED_REMAINING_CANONICAL
      and temp_renders==EXPECTED_TEMP_RENDER_PNGS
      and EXPECTED_EXISTING_PNGS+new_canonical==2600
    )
    check("continuation_arithmetic_exact",arithmetic_ok,{
      "continuation_case_count":len(continuation_case_ids),
      "temporary_render_png_count":temp_renders,
      "overlap_validation_png_count":2,
      "new_canonical_png_count":new_canonical,
      "final_canonical_png_count":EXPECTED_EXISTING_PNGS+new_canonical
    })

    plan_core={
      "schema":"IMAGE2ASSET-D3-A3-M3-CONTINUATION-PLAN-v1",
      "source_f0_audit_sha256":EXPECTED_F0_AUDIT_SHA,
      "source_partial_inventory_sha256":EXPECTED_PARTIAL_INVENTORY_SHA,
      "source_failure_result_sha256":EXPECTED_FAILURE_RESULT_SHA,
      "source_render_manifest_sha256":EXPECTED_RENDER_MANIFEST_SHA,
      "source_execution_token":EXPECTED_EXEC_TOKEN,
      "historical_renderer_git_blob_sha":EXPECTED_RENDERER_BLOB,
      "canonical_render_root":str(render_root),
      "continuation_temp_root":str(temp_root),
      "preserve_existing_png_count":EXPECTED_EXISTING_PNGS,
      "complete_prefix_case_ids":expected_complete,
      "boundary_case_id":expected_boundary,
      "boundary_existing_views":[
        {"view_id":r.get("view_id"),"sha256":r.get("sha256"),"bytes":r.get("bytes")}
        for r in boundary_renders
      ],
      "boundary_missing_views":missing_views,
      "untouched_case_ids":expected_untouched,
      "continuation_case_ids":continuation_case_ids,
      "strategy":"render_full_26_views_for_exact7_cases_to_separate_temp_root_then_validate_overlap_and_admit_missing_only",
      "temporary_render_case_count":7,
      "temporary_render_png_count":EXPECTED_TEMP_RENDER_PNGS,
      "boundary_overlap_validation_count":2,
      "new_canonical_png_count":EXPECTED_REMAINING_CANONICAL,
      "expected_final_canonical_png_count":2600,
      "overwrite_existing_canonical_files":False,
      "delete_existing_canonical_files":False,
      "renderer_semantics_changed":False,
      "case_specific_adaptation":False
    }
    pd=plan_digest(plan_core)
    plan_doc={**plan_core,"canonical_plan_sha256":pd,
              "rendering_authorized":False,
              "scoring_authorized":False,
              "review_authorized":False,
              "holdout100":"SEALED"}

    failed=[x for x in checks if not x["pass"]]
    if not failed:
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(plan_doc,indent=2)+"\n",encoding="utf-8")

    result={
      "stage":STAGE,
      "status":"COMPLETE",
      "verdict":PASS_VERDICT if not failed else "D3_A3_M3_CONTINUATION_PLAN_DERIVATION_FAIL",
      "checks_passed":len(checks)-len(failed),
      "checks_failed":len(failed),
      "check_count":len(checks),
      "checks":checks,
      "continuation_plan":str(out) if not failed else None,
      "continuation_plan_sha256":sha256_file(out) if not failed else None,
      "canonical_plan_sha256":pd if not failed else None,
      "boundary_case_id":expected_boundary,
      "boundary_existing_view_count":len(existing_views),
      "boundary_missing_view_count":len(missing_views),
      "untouched_case_count":len(expected_untouched),
      "temporary_render_png_count":temp_renders,
      "new_canonical_png_count":new_canonical,
      "rendering_performed":False,
      "files_mutated":False,
      "scoring_performed":False,
      "review_performed":False,
      "holdout_accessed":False,
      "holdout100":"SEALED"
    }
    print(json.dumps(result,indent=2))
    return 0 if not failed else 2

if __name__=="__main__":
    raise SystemExit(main())
