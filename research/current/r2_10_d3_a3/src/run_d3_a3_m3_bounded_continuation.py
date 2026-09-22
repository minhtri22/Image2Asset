from __future__ import annotations
import argparse, hashlib, json, struct, subprocess, time, traceback
from pathlib import Path

STAGE="R2.10-D3-A3-M3-F2"
PASS_VERDICT="D3_A3_M3_BOUNDED_CONTINUATION_RENDER_PASS"
AUTH_TOKEN="R2.10-D3-A3-M3-F2-9a7b18fb"
EXPECTED_PLAN_SHA="9a7b18fb15edd0a271876c14146d4beeff202d647781f7cc2a02767fd1049d66"
EXPECTED_CANONICAL_PLAN_SHA="55a3fcee089799731fc0c68be88949480ba810e51947457e24efdc4955f1e71b"
EXPECTED_PARTIAL_INVENTORY_SHA="af348857a1faa19d3e03d2c2e7df3628329b0325a0403265b9a9fb6d6b913b4c"
EXPECTED_RENDER_MANIFEST_SHA="19738ea102a668ae6e8bf07fcfd0df6f8f276e117bf13bb0d39be3b3425e3444"
EXPECTED_RENDERER_BLOB="0fb056cd1982769720e7a8f085e19f424858d2f5"
EXPECTED_EXISTING_PNGS=2420
EXPECTED_TEMP_CASES=7
EXPECTED_TEMP_PNGS=182
EXPECTED_NEW_CANONICAL=180
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def read_json(p:Path):
    return json.loads(p.read_text(encoding="utf-8"))

def require(cond:bool,msg:str):
    if not cond:
        raise RuntimeError(msg)

def png_ihdr(p:Path)->tuple[int,int,int,int]:
    with p.open("rb") as f:
        require(f.read(8)==b"\x89PNG\r\n\x1a\n",f"bad PNG signature: {p}")
        n=struct.unpack(">I",f.read(4))[0]
        typ=f.read(4)
        require(n==13 and typ==b"IHDR",f"missing PNG IHDR: {p}")
        data=f.read(13)
        require(len(data)==13,f"truncated PNG IHDR: {p}")
        w,h,depth,color,comp,flt,interlace=struct.unpack(">IIBBBBB",data)
        require(comp==0 and flt==0,f"PNG compression/filter mismatch: {p}")
        return w,h,depth,color

def canonical_plan_digest(plan:dict)->str:
    core={k:v for k,v in plan.items() if k not in {
      "canonical_plan_sha256","rendering_authorized","scoring_authorized","review_authorized","holdout100"
    }}
    payload=json.dumps(core,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def render_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--plan",default=r"D:\I2A\r2_10_d3_a3_m3\continuation_plan.json")
    ap.add_argument("--partial-inventory",default=r"D:\I2A\r2_10_d3_a3_m3\partial_render_inventory.json")
    ap.add_argument("--source-manifest",default=r"D:\I2A\r2_10_d3_a3_m3\render_manifest.json")
    ap.add_argument("--canonical-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--renderer",default=r"research\archive\r2_4_b\blender\render_neutral_multiview.py")
    ap.add_argument("--blender",default=r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
    ap.add_argument("--temp-root",default=r"D:\I2A\r2_10_d3_a3_m3_continuation_temp")
    ap.add_argument("--meta-root",default=r"D:\I2A\r2_10_d3_a3_m3_continuation")
    a=ap.parse_args()

    auth=read_json(Path(a.authorization))
    plan_path=Path(a.plan)
    inv_path=Path(a.partial_inventory)
    source_manifest_path=Path(a.source_manifest)
    canonical_root=Path(a.canonical_root)
    renderer=Path(a.renderer)
    blender=Path(a.blender)
    temp_root=Path(a.temp_root)
    meta_root=Path(a.meta_root)
    subset_manifest_path=meta_root/"continuation_render_manifest.json"
    marker_path=meta_root/"attempt_started.json"
    result_path=meta_root/"continuation_render_result.json"

    require(auth.get("status")=="AUTHORIZED_BOUNDED_CONTINUATION_RENDER_ONLY","F2 authorization inactive")
    require(auth.get("authorized") is True and auth.get("rendering_authorized") is True,"F2 rendering not authorized")
    require(auth.get("authorization_token")==AUTH_TOKEN,"F2 token mismatch")
    require(auth.get("canonical_admission_authorized") is False,"canonical admission must remain closed")
    require(auth.get("scoring_authorized") is False and auth.get("review_authorized") is False,"downstream scope open")
    require(auth.get("holdout100")=="SEALED","holdout state mismatch")

    require(plan_path.is_file() and sha256_file(plan_path)==EXPECTED_PLAN_SHA,"continuation plan SHA mismatch")
    plan=read_json(plan_path)
    require(plan.get("canonical_plan_sha256")==EXPECTED_CANONICAL_PLAN_SHA,"canonical plan field mismatch")
    require(canonical_plan_digest(plan)==EXPECTED_CANONICAL_PLAN_SHA,"canonical plan digest mismatch")
    require(plan.get("preserve_existing_png_count")==EXPECTED_EXISTING_PNGS,"preserve count mismatch")
    require(plan.get("temporary_render_case_count")==EXPECTED_TEMP_CASES,"temp case count mismatch")
    require(plan.get("temporary_render_png_count")==EXPECTED_TEMP_PNGS,"temp PNG count mismatch")
    require(plan.get("new_canonical_png_count")==EXPECTED_NEW_CANONICAL,"new canonical count mismatch")
    require(plan.get("overwrite_existing_canonical_files") is False and plan.get("delete_existing_canonical_files") is False,"canonical mutation plan mismatch")
    require(plan.get("renderer_semantics_changed") is False and plan.get("case_specific_adaptation") is False,"renderer semantics changed")

    require(inv_path.is_file() and sha256_file(inv_path)==EXPECTED_PARTIAL_INVENTORY_SHA,"partial inventory SHA mismatch")
    inv=read_json(inv_path)
    require(inv.get("materialization_state")=="PREFIX_PARTIAL" and inv.get("prefix_consistent") is True,"partial inventory state mismatch")
    require(inv.get("valid_png_count")==EXPECTED_EXISTING_PNGS,"partial inventory PNG count mismatch")
    require(source_manifest_path.is_file() and sha256_file(source_manifest_path)==EXPECTED_RENDER_MANIFEST_SHA,"source manifest SHA mismatch")
    source_manifest=read_json(source_manifest_path)
    by_id={x["case_id"]:x for x in source_manifest}
    cont_ids=plan.get("continuation_case_ids",[])
    require(len(cont_ids)==EXPECTED_TEMP_CASES and len(set(cont_ids))==EXPECTED_TEMP_CASES,"continuation case identity mismatch")
    require(all(cid in by_id for cid in cont_ids),"continuation case missing from source manifest")

    expected_existing={}
    for c in inv.get("cases",[]):
        for r in c.get("renders",[]):
            rel=r.get("relative_path")
            require(isinstance(rel,str) and rel,"existing render relative path missing")
            expected_existing[rel]={"sha256":r.get("sha256"),"bytes":r.get("bytes")}
    require(len(expected_existing)==EXPECTED_EXISTING_PNGS,"existing canonical inventory count mismatch")

    actual_files=[p for p in canonical_root.rglob("*") if p.is_file()] if canonical_root.is_dir() else []
    actual_rel={str(p.relative_to(canonical_root)).replace("\\","/") for p in actual_files}
    require(actual_rel==set(expected_existing),f"canonical root file set drift: expected={len(expected_existing)} actual={len(actual_rel)}")
    for rel,meta in expected_existing.items():
        p=canonical_root/Path(rel)
        require(p.stat().st_size==meta["bytes"],f"canonical byte drift: {rel}")
        require(sha256_file(p)==meta["sha256"],f"canonical SHA drift: {rel}")

    renderer_blob=subprocess.run(["git","hash-object",str(renderer)],capture_output=True,text=True,check=True,timeout=30).stdout.strip()
    require(renderer_blob==EXPECTED_RENDERER_BLOB,"renderer blob mismatch")
    ver=subprocess.run([str(blender),"--version"],capture_output=True,text=True,check=True,timeout=30).stdout.splitlines()[0]
    require(ver.startswith("Blender 5.2"),f"Blender family mismatch: {ver}")

    require(not marker_path.exists(),"F2 one-shot marker already exists")
    require(not result_path.exists(),"F2 result already exists")
    require(not subset_manifest_path.exists(),"F2 subset manifest already exists")
    if temp_root.exists():
        require(not any(temp_root.rglob("*")),"F2 temp root is not empty")

    subset=[by_id[cid] for cid in cont_ids]
    require([x["case_id"] for x in subset]==cont_ids,"continuation source order mismatch")
    meta_root.mkdir(parents=True,exist_ok=True)
    subset_manifest_path.write_text(json.dumps(subset,indent=2)+"\n",encoding="utf-8")
    subset_manifest_sha=sha256_file(subset_manifest_path)

    marker={
      "stage":STAGE,
      "authorization_token":AUTH_TOKEN,
      "continuation_plan_sha256":EXPECTED_PLAN_SHA,
      "canonical_plan_sha256":EXPECTED_CANONICAL_PLAN_SHA,
      "partial_render_inventory_sha256":EXPECTED_PARTIAL_INVENTORY_SHA,
      "source_render_manifest_sha256":EXPECTED_RENDER_MANIFEST_SHA,
      "historical_renderer_git_blob_sha":EXPECTED_RENDERER_BLOB,
      "continuation_render_manifest_sha256":subset_manifest_sha,
      "canonical_existing_png_count":EXPECTED_EXISTING_PNGS,
      "continuation_case_count":EXPECTED_TEMP_CASES,
      "temporary_png_count_expected":EXPECTED_TEMP_PNGS,
      "canonical_admission_authorized":False,
      "one_shot":True,
      "automatic_retry":False,
      "started_unix":time.time()
    }
    marker_path.write_text(json.dumps(marker,indent=2)+"\n",encoding="utf-8")

    started=time.time()
    try:
        temp_root.mkdir(parents=True,exist_ok=True)
        q=subprocess.run([
          str(blender),"--background","--python",str(renderer),"--",
          "--manifest",str(subset_manifest_path),"--out-dir",str(temp_root)
        ],capture_output=True,text=True,timeout=3600)
        require(q.returncode==0,f"Blender rc={q.returncode}\nSTDOUT:\n{q.stdout[-6000:]}\nSTDERR:\n{q.stderr[-6000:]}")

        dirs=sorted(p.name for p in temp_root.iterdir() if p.is_dir())
        require(dirs==sorted(cont_ids),"F2 temp case directory set mismatch")
        all_files=[p for p in temp_root.rglob("*") if p.is_file()]
        require(len(all_files)==EXPECTED_TEMP_PNGS,"F2 temp file count mismatch")
        require(all(p.suffix.lower()==".png" for p in all_files),"F2 non-PNG file found")

        rows=[]
        for cid in cont_ids:
            cdir=temp_root/cid
            files=[p for p in cdir.iterdir() if p.is_file()]
            require(len(files)==26,f"{cid}: temp file count != 26")
            require({p.stem for p in files}==set(VIEW_IDS),f"{cid}: temp view set mismatch")
            for vid in VIEW_IDS:
                p=cdir/f"{vid}.png"
                w,h,depth,color=png_ihdr(p)
                require((w,h,depth,color)==(224,224,8,6),f"{cid}/{vid}: PNG structural mismatch")
                rows.append({"case_id":cid,"view_id":vid,"png_sha256":sha256_file(p),"bytes":p.stat().st_size})

        require(len(rows)==EXPECTED_TEMP_PNGS,"F2 temp render row count mismatch")
        boundary=plan["boundary_case_id"]
        overlap={x["view_id"]:x for x in plan["boundary_existing_views"]}
        overlap_checks=[]
        for vid,meta in overlap.items():
            temp_row=next(x for x in rows if x["case_id"]==boundary and x["view_id"]==vid)
            canonical=canonical_root/boundary/f"{vid}.png"
            require(canonical.is_file(),f"canonical overlap missing: {boundary}/{vid}")
            canonical_sha=sha256_file(canonical)
            require(canonical_sha==meta["sha256"],f"canonical overlap drift: {vid}")
            require(temp_row["png_sha256"]==meta["sha256"],f"temp overlap nondeterminism: {vid}")
            require(temp_row["bytes"]==meta["bytes"],f"temp overlap byte-size mismatch: {vid}")
            overlap_checks.append({"view_id":vid,"expected_sha256":meta["sha256"],
                                   "canonical_sha256":canonical_sha,"temp_sha256":temp_row["png_sha256"],
                                   "match":True})

        # Canonical root must remain byte-for-byte identical after continuation render.
        post_files=[p for p in canonical_root.rglob("*") if p.is_file()]
        post_rel={str(p.relative_to(canonical_root)).replace("\\","/") for p in post_files}
        require(post_rel==set(expected_existing),"canonical root file set changed during F2")
        for rel,meta in expected_existing.items():
            p=canonical_root/Path(rel)
            require(p.stat().st_size==meta["bytes"] and sha256_file(p)==meta["sha256"],f"canonical changed during F2: {rel}")

        result={
          "stage":STAGE,
          "status":"COMPLETE",
          "verdict":PASS_VERDICT,
          "authorization_token":AUTH_TOKEN,
          "continuation_plan_sha256":EXPECTED_PLAN_SHA,
          "canonical_plan_sha256":EXPECTED_CANONICAL_PLAN_SHA,
          "continuation_render_manifest_sha256":subset_manifest_sha,
          "historical_renderer_git_blob_sha":EXPECTED_RENDERER_BLOB,
          "blender_version":ver,
          "continuation_case_ids":cont_ids,
          "case_count":EXPECTED_TEMP_CASES,
          "views_per_case":26,
          "png_count":EXPECTED_TEMP_PNGS,
          "temp_render_set_sha256":render_set_digest(rows),
          "renders":rows,
          "boundary_case_id":boundary,
          "boundary_overlap_checks":overlap_checks,
          "boundary_overlap_match":all(x["match"] for x in overlap_checks) and len(overlap_checks)==2,
          "canonical_existing_png_count_before":EXPECTED_EXISTING_PNGS,
          "canonical_existing_png_count_after":len(post_files),
          "canonical_files_mutated":False,
          "canonical_admission_performed":False,
          "elapsed_s":time.time()-started,
          "governance":{
            "scoring_performed":False,
            "review_performed":False,
            "d3_b_performed":False,
            "threshold_selection_performed":False,
            "holdout_accessed":False
          },
          "holdout100":"SEALED"
        }
        result_path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({
          "stage":STAGE,"verdict":PASS_VERDICT,"case_count":EXPECTED_TEMP_CASES,
          "png_count":EXPECTED_TEMP_PNGS,"boundary_overlap_match":result["boundary_overlap_match"],
          "temp_render_set_sha256":result["temp_render_set_sha256"],
          "report":str(result_path),"report_sha256":sha256_file(result_path),
          "canonical_admission_performed":False,"holdout100":"SEALED"
        },indent=2))
        return 0
    except Exception as e:
        fail={
          "stage":STAGE,"status":"FAILED","verdict":"D3_A3_M3_BOUNDED_CONTINUATION_RENDER_STOPPED",
          "authorization_token":AUTH_TOKEN,"continuation_plan_sha256":EXPECTED_PLAN_SHA,
          "error_type":type(e).__name__,"error":str(e),"traceback":traceback.format_exc(),
          "elapsed_s":time.time()-started,"retry_authorized":False,
          "canonical_admission_performed":False,
          "governance":{"scoring_performed":False,"review_performed":False,"holdout_accessed":False},
          "holdout100":"SEALED"
        }
        result_path.write_text(json.dumps(fail,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":fail["verdict"],"error":str(e),
                         "report":str(result_path),"report_sha256":sha256_file(result_path),
                         "retry_authorized":False,"canonical_admission_performed":False,
                         "holdout100":"SEALED"},indent=2))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
