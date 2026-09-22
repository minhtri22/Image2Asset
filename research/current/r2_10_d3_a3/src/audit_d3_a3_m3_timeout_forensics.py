from __future__ import annotations
import argparse, hashlib, json, re, struct, subprocess
from pathlib import Path

STAGE="R2.10-D3-A3-M3-F0"
PASS_VERDICT="D3_A3_M3_TIMEOUT_FORENSIC_AUDIT_PASS"
EXPECTED_RESULT_SHA="84e8fdfdce66ecde34e4a4377598453db6e6b4b2084647c79f001508166cb7d1"
EXPECTED_EXEC_TOKEN="R2.10-D3-A3-M3-E-c663aeb0"
EXPECTED_PREFLIGHT_SHA="c663aeb061e7f0d28eee96023afd710e637865bcb6bb3140fc2f261072929c3f"
EXPECTED_M2_INVENTORY_SHA="e1d94fd896dabf7cfbd0701d644af955d0bc88a5a2971d559262cbc6c3ecf684"
EXPECTED_RENDERER_BLOB="0fb056cd1982769720e7a8f085e19f424858d2f5"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
EXPECTED_PNGS=2600
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def png_ihdr(p:Path):
    with p.open("rb") as f:
        sig=f.read(8)
        if sig!=b"\x89PNG\r\n\x1a\n":
            raise ValueError("bad_png_signature")
        n=struct.unpack(">I",f.read(4))[0]
        typ=f.read(4)
        if n!=13 or typ!=b"IHDR":
            raise ValueError("missing_ihdr")
        data=f.read(13)
        if len(data)!=13:
            raise ValueError("truncated_ihdr")
        w,h,depth,color,comp,flt,interlace=struct.unpack(">IIBBBBB",data)
        return {"width":w,"height":h,"bit_depth":depth,"color_type":color,
                "compression":comp,"filter":flt,"interlace":interlace}

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--result",default=r"D:\I2A\r2_10_d3_a3_m3\render_result.json")
    ap.add_argument("--marker",default=r"D:\I2A\r2_10_d3_a3_m3\attempt_started.json")
    ap.add_argument("--manifest",default=r"D:\I2A\r2_10_d3_a3_m3\render_manifest.json")
    ap.add_argument("--render-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--out",default=r"D:\I2A\r2_10_d3_a3_m3\timeout_forensic_audit.json")
    ap.add_argument("--inventory-out",default=r"D:\I2A\r2_10_d3_a3_m3\partial_render_inventory.json")
    a=ap.parse_args()

    auth=read_json(Path(a.authorization))
    result_path=Path(a.result)
    marker_path=Path(a.marker)
    manifest_path=Path(a.manifest)
    render_root=Path(a.render_root)
    out=Path(a.out)
    inv_out=Path(a.inventory_out)

    checks=[]
    def check(name,ok,detail):
        checks.append({"name":name,"pass":bool(ok),"detail":detail})

    result_sha=sha256_file(result_path) if result_path.is_file() else None
    check("failure_result_sha256_exact",result_sha==EXPECTED_RESULT_SHA,{
      "expected":EXPECTED_RESULT_SHA,"actual":result_sha
    })
    result=read_json(result_path) if result_path.is_file() else {}
    check("failure_result_identity_exact",
          result.get("stage")=="R2.10-D3-A3-M3-EXECUTION"
          and result.get("status")=="FAILED"
          and result.get("verdict")=="D3_A3_M3_RENDER_MATERIALIZATION_STOPPED"
          and result.get("authorization_token")==EXPECTED_EXEC_TOKEN
          and result.get("preflight_sha256")==EXPECTED_PREFLIGHT_SHA
          and result.get("m2_artifact_inventory_sha256")==EXPECTED_M2_INVENTORY_SHA
          and result.get("error_type")=="TimeoutExpired"
          and result.get("retry_authorized") is False
          and result.get("holdout100")=="SEALED",
          {"stage":result.get("stage"),"status":result.get("status"),"verdict":result.get("verdict"),
           "authorization_token":result.get("authorization_token"),"preflight_sha256":result.get("preflight_sha256"),
           "m2_artifact_inventory_sha256":result.get("m2_artifact_inventory_sha256"),
           "error_type":result.get("error_type"),"retry_authorized":result.get("retry_authorized"),
           "holdout100":result.get("holdout100")})

    check("forensic_authorization_exact",
          auth.get("status")=="AUTHORIZED_PARTIAL_OUTPUT_FORENSIC_ONLY"
          and auth.get("authorized") is True
          and auth.get("authorization_token")=="R2.10-D3-A3-M3-F0-84e8fdfd"
          and auth.get("rendering_authorized") is False
          and auth.get("holdout100")=="SEALED",
          {"status":auth.get("status"),"token":auth.get("authorization_token"),
           "rendering_authorized":auth.get("rendering_authorized"),"holdout100":auth.get("holdout100")})

    marker=read_json(marker_path) if marker_path.is_file() else {}
    manifest_sha=sha256_file(manifest_path) if manifest_path.is_file() else None
    marker_ok=(
      marker.get("stage")=="R2.10-D3-A3-M3-EXECUTION"
      and marker.get("authorization_token")==EXPECTED_EXEC_TOKEN
      and marker.get("preflight_sha256")==EXPECTED_PREFLIGHT_SHA
      and marker.get("m2_artifact_inventory_sha256")==EXPECTED_M2_INVENTORY_SHA
      and marker.get("renderer_git_blob_sha")==EXPECTED_RENDERER_BLOB
      and marker.get("render_manifest_sha256")==manifest_sha
      and marker.get("case_count")==EXPECTED_CASES
      and marker.get("views_per_case")==EXPECTED_VIEWS
      and marker.get("expected_png_count")==EXPECTED_PNGS
      and marker.get("one_shot") is True
      and marker.get("automatic_retry") is False
    )
    check("start_marker_and_manifest_binding_exact",marker_ok,{
      "marker_sha256":sha256_file(marker_path) if marker_path.is_file() else None,
      "manifest_sha256":manifest_sha,
      "marker_render_manifest_sha256":marker.get("render_manifest_sha256"),
      "case_count":marker.get("case_count"),"views_per_case":marker.get("views_per_case"),
      "expected_png_count":marker.get("expected_png_count")
    })

    manifest=read_json(manifest_path) if manifest_path.is_file() else []
    ids=[x.get("case_id") for x in manifest if isinstance(x,dict)]
    manifest_ok=(len(manifest)==EXPECTED_CASES and len(ids)==EXPECTED_CASES
                 and len(set(ids))==EXPECTED_CASES and all(isinstance(x,str) and x for x in ids)
                 and all(x.get("review_id")==x.get("case_id") for x in manifest))
    check("render_manifest_exact100_unique_identity",manifest_ok,{
      "row_count":len(manifest),"unique_case_ids":len(set(ids)) if ids else 0,
      "review_id_matches_case_id":all(x.get("review_id")==x.get("case_id") for x in manifest if isinstance(x,dict))
    })

    active_blender=[]
    try:
        q=subprocess.run(["tasklist","/FI","IMAGENAME eq blender.exe","/FO","CSV","/NH"],
                         capture_output=True,text=True,timeout=20)
        for line in q.stdout.splitlines():
            if line and "INFO:" not in line.upper():
                active_blender.append(line.strip())
    except Exception as e:
        active_blender=[f"PROBE_ERROR:{type(e).__name__}:{e}"]
    check("blender_process_probe_recorded",True,{"active_entries":active_blender})

    expected_set=set(ids)
    actual_dirs=[p for p in render_root.iterdir() if p.is_dir()] if render_root.is_dir() else []
    actual_dir_names={p.name for p in actual_dirs}
    unexpected_dirs=sorted(actual_dir_names-expected_set)
    root_files=sorted(str(p.name) for p in render_root.iterdir() if p.is_file()) if render_root.is_dir() else []

    cases=[]
    complete=[]
    partial=[]
    untouched=[]
    malformed=[]
    unexpected_files=[]
    total_png=0
    total_bytes=0

    for cid in ids:
        cdir=render_root/cid
        present={}
        extras=[]
        if cdir.is_dir():
            for p in cdir.iterdir():
                if p.is_file():
                    if p.suffix.lower()==".png" and p.stem in set(VIEW_IDS):
                        present[p.stem]=p
                    else:
                        extras.append(p.name)
                elif p.is_dir():
                    extras.append(p.name+"/")
        valid_rows=[]
        case_bad=[]
        for vid in VIEW_IDS:
            p=present.get(vid)
            if p is None:
                continue
            try:
                ihdr=png_ihdr(p)
                if (ihdr["width"],ihdr["height"],ihdr["bit_depth"],ihdr["color_type"])!=(224,224,8,6):
                    case_bad.append({"view_id":vid,"reason":"ihdr_mismatch","ihdr":ihdr})
                    continue
                h=sha256_file(p)
                n=p.stat().st_size
                total_png+=1
                total_bytes+=n
                valid_rows.append({"case_id":cid,"view_id":vid,"relative_path":str(p.relative_to(render_root)).replace("\\","/"),
                                   "sha256":h,"bytes":n,"ihdr":ihdr})
            except Exception as e:
                case_bad.append({"view_id":vid,"reason":f"{type(e).__name__}:{e}"})
        missing=[v for v in VIEW_IDS if v not in present]
        if extras:
            unexpected_files.extend([f"{cid}/{x}" for x in extras])
        if case_bad:
            malformed.extend([{"case_id":cid,**x} for x in case_bad])

        valid_count=len(valid_rows)
        if valid_count==EXPECTED_VIEWS and not missing and not extras and not case_bad:
            state="complete"; complete.append(cid)
        elif valid_count==0 and not present and not extras and not case_bad:
            state="untouched"; untouched.append(cid)
        else:
            state="partial"; partial.append(cid)
        cases.append({"case_id":cid,"state":state,"valid_png_count":valid_count,
                      "missing_views":missing,"extras":extras,"malformed":case_bad,
                      "renders":valid_rows})

    index={cid:i for i,cid in enumerate(ids)}
    first_noncomplete=next((i for i,cid in enumerate(ids) if cid not in set(complete)),len(ids))
    complete_after_boundary=[cid for cid in complete if index[cid]>first_noncomplete]
    touched_after_partial=[]
    if partial:
        pidx=min(index[c] for c in partial)
        touched_after_partial=[cid for cid in ids[pidx+1:] if cid not in set(untouched)]

    prefix_consistent=(
      not unexpected_dirs
      and not root_files
      and not unexpected_files
      and not malformed
      and len(partial)<=1
      and not complete_after_boundary
      and not touched_after_partial
      and all(ids[i] in set(complete) for i in range(first_noncomplete))
    )

    if len(complete)==EXPECTED_CASES and not partial and not untouched and total_png==EXPECTED_PNGS and prefix_consistent:
        materialization_state="COMPLETE_ON_DISK"
    elif prefix_consistent and (partial or untouched) and total_png<EXPECTED_PNGS:
        materialization_state="PREFIX_PARTIAL"
    else:
        materialization_state="INCONSISTENT"

    check("render_root_has_only_expected_case_directories",not unexpected_dirs and not root_files,{
      "expected_case_count":len(expected_set),"actual_case_dir_count":len(actual_dir_names),
      "unexpected_dirs":unexpected_dirs,"root_files":root_files
    })
    check("existing_pngs_structurally_valid",not malformed and not unexpected_files,{
      "valid_png_count":total_png,"malformed_count":len(malformed),
      "malformed":malformed[:20],"unexpected_files":unexpected_files[:20]
    })
    check("sequential_prefix_consistency",prefix_consistent,{
      "complete_case_count":len(complete),"partial_case_count":len(partial),
      "untouched_case_count":len(untouched),"complete_after_boundary":complete_after_boundary[:20],
      "touched_after_partial":touched_after_partial[:20],"materialization_state":materialization_state
    })

    inventory={
      "stage":"R2.10-D3-A3-M3-F0-PARTIAL-RENDER-INVENTORY",
      "status":"FORENSIC_SNAPSHOT",
      "source_failure_result_sha256":EXPECTED_RESULT_SHA,
      "authorization_token":EXPECTED_EXEC_TOKEN,
      "forensic_authorization_token":"R2.10-D3-A3-M3-F0-84e8fdfd",
      "render_manifest_sha256":manifest_sha,
      "render_root":str(render_root),
      "case_count_expected":EXPECTED_CASES,
      "views_per_case_expected":EXPECTED_VIEWS,
      "png_count_expected":EXPECTED_PNGS,
      "complete_cases":complete,
      "partial_cases":partial,
      "untouched_cases":untouched,
      "complete_case_count":len(complete),
      "partial_case_count":len(partial),
      "untouched_case_count":len(untouched),
      "valid_png_count":total_png,
      "valid_png_bytes":total_bytes,
      "materialization_state":materialization_state,
      "prefix_consistent":prefix_consistent,
      "cases":cases,
      "unexpected_dirs":unexpected_dirs,
      "root_files":root_files,
      "unexpected_files":unexpected_files,
      "malformed":malformed,
      "blender_process_probe":active_blender,
      "rendering_performed_by_forensic":False,
      "files_mutated_by_forensic":False,
      "visual_inspection_performed":False,
      "scoring_performed":False,
      "review_performed":False,
      "holdout_accessed":False,
      "holdout100":"SEALED"
    }
    inv_out.parent.mkdir(parents=True,exist_ok=True)
    inv_out.write_text(json.dumps(inventory,indent=2)+"\n",encoding="utf-8")
    inv_sha=sha256_file(inv_out)

    failed=[x for x in checks if not x["pass"]]
    report={
      "stage":STAGE,
      "status":"COMPLETE",
      "verdict":PASS_VERDICT if not failed else "D3_A3_M3_TIMEOUT_FORENSIC_AUDIT_FAIL",
      "checks_passed":len(checks)-len(failed),
      "checks_failed":len(failed),
      "check_count":len(checks),
      "checks":checks,
      "materialization_state":materialization_state,
      "complete_case_count":len(complete),
      "partial_case_count":len(partial),
      "untouched_case_count":len(untouched),
      "valid_png_count":total_png,
      "expected_png_count":EXPECTED_PNGS,
      "partial_render_inventory":str(inv_out),
      "partial_render_inventory_sha256":inv_sha,
      "rendering_performed":False,
      "files_mutated":False,
      "visual_inspection_performed":False,
      "scoring_performed":False,
      "review_performed":False,
      "holdout_accessed":False,
      "holdout100":"SEALED"
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0 if not failed else 2

if __name__=="__main__":
    raise SystemExit(main())
