from __future__ import annotations
import argparse,csv,hashlib,json,os,shutil,sys,time,traceback,zipfile
from pathlib import Path

VIEWS=["d+0+0+1","d+1+0+0","d+1-1+1"]

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def md5_file(p:Path)->str:
    h=hashlib.md5()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8-sig"))

def require(cond:bool,msg:str):
    if not cond: raise RuntimeError(msg)

def load_lock(p:Path)->dict:
    d=read_json(p)
    require(d.get("status")=="STATIC_PACKAGE_REVIEW_PASS_EXECUTION_AUTHORIZED","smoke lock not execution-authorized")
    a=d.get("authorization",{})
    require(a.get("generation_authorized") is True,"generation not authorized")
    require(d.get("boundaries",{}).get("exact_case_count")==6,"exact-six lock drift")
    require(len(d.get("cases",[]))==6,"case list drift")
    require(d.get("boundaries",{}).get("holdout100")=="SEALED","holdout state drift")
    return d

def validate_inputs(lock:dict):
    seen=set()
    for c in lock["cases"]:
        sid=c["slot_id"]; require(sid not in seen,f"duplicate slot {sid}"); seen.add(sid)
        p=Path(c["source_path"]); require(p.is_file(),f"missing input {sid}: {p}")
        require(sha256_file(p)==c["source_sha256"],f"source SHA drift {sid}")
        require(Path(c["incumbent_final_glb"]).is_file(),f"missing incumbent GLB {sid}")
        for v in VIEWS:
            require(Path(c["incumbent_previews"][v]).is_file(),f"missing incumbent preview {sid}/{v}")

def generate(args)->int:
    lock=load_lock(Path(args.lock).resolve())
    closure=read_json(Path(args.runtime_closure_evidence).resolve())
    require(closure.get("verdict")==lock.get("continuation",{}).get("required_runtime_closure_verdict"),"runtime closure evidence is not PASS")
    require(closure.get("full_model_constructed") is True and closure.get("model_to_cpu") is True,"runtime closure did not prove full CPU model construction")
    require(closure.get("generation_attempted") is False and closure.get("case_execution_attempted") is False,"runtime closure boundary drift")
    validate_inputs(lock)
    out=Path(args.output_root).resolve()
    meta=out/"meta"; runs=out/"runs"; renders=out/"renders"; review=out/"review"
    marker_path=meta/"attempt_started.json"
    generation_result_path=meta/"generation_result.json"
    continuation=False
    if marker_path.exists():
        cont=lock.get("continuation",{})
        require(cont.get("status")=="CONDITIONALLY_AUTHORIZED_AFTER_RUNTIME_CLOSURE_PASS","existing attempt marker but continuation is not authorized")
        require(not generation_result_path.exists(),"generation result already exists")
        for p in (runs,renders,review):
            if p.exists(): require(not any(x.is_file() for x in p.rglob("*")),"pre-case continuation residue contains files")
        old_marker=read_json(marker_path)
        require(old_marker.get("case_count")==6,"original attempt marker case-count drift")
        require(old_marker.get("model_revision")==lock["candidate"]["model_revision"],"original attempt marker model-revision drift")
        continuation=True
    else:
        require(not generation_result_path.exists(),"generation result already exists")
    for p in (meta,runs,renders,review): p.mkdir(parents=True,exist_ok=True)

    repo=Path(args.sf3d_repo).resolve()
    model_dir=Path(args.model_dir).resolve()
    require((model_dir/"config.yaml").is_file(),"locked config.yaml missing")
    weights=model_dir/"model.safetensors"
    require(weights.is_file(),"locked model.safetensors missing")
    require(weights.stat().st_size==int(lock["candidate"]["model_checkpoint_bytes"]),"checkpoint byte-size drift")
    actual_checkpoint_sha256=sha256_file(weights)
    require(
        actual_checkpoint_sha256==lock["candidate"]["model_checkpoint_sha256"],
        f"checkpoint SHA256 drift: {actual_checkpoint_sha256}",
    )

    os.environ["SF3D_USE_CPU"]="1"
    os.environ["CUDA_VISIBLE_DEVICES"]=""
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    dino_dep=lock["candidate"]["runtime_dependencies"]["dinov2"]
    dino_dir=Path(closure["dino"]["local_dir"]).resolve()
    require((dino_dir/"config.json").is_file(),"locked DINOv2 config missing")
    dino_weights=dino_dir/"model.safetensors"
    require(dino_weights.is_file(),"locked DINOv2 weights missing")
    require(dino_weights.stat().st_size==int(dino_dep["weight_bytes"]),"DINOv2 byte-size drift")
    actual_dino_sha256=sha256_file(dino_weights)
    require(actual_dino_sha256==dino_dep["weight_sha256"],f"DINOv2 SHA256 drift: {actual_dino_sha256}")
    os.environ["SF3D_DINOV2_LOCAL_DIR"]=str(dino_dir)
    clip_dep=lock["candidate"]["runtime_dependencies"]["openclip"]
    openclip_file=Path(closure["openclip"]["local_file"]).resolve()
    require(openclip_file.is_file(),"locked OpenCLIP checkpoint missing")
    require(openclip_file.stat().st_size==int(clip_dep["weight_bytes"]),"OpenCLIP byte-size drift")
    actual_openclip_sha256=sha256_file(openclip_file)
    require(actual_openclip_sha256==clip_dep["weight_sha256"],f"OpenCLIP SHA256 drift: {actual_openclip_sha256}")
    os.environ["SF3D_OPENCLIP_LOCAL_PATH"]=str(openclip_file)
    pre=lock["candidate"]["preprocessing"]
    u2home=os.environ.get("U2NET_HOME","")
    require(bool(u2home),"U2NET_HOME missing; setup/run launcher must pin the preprocessing model root")
    u2model=Path(u2home)/"u2net.onnx"
    require(u2model.is_file(),f"locked rembg model missing: {u2model}")
    require(md5_file(u2model)==pre["rembg_model_md5"],"locked rembg u2net MD5 drift")
    sys.path.insert(0,str(repo))

    import rembg,torch,trimesh
    from PIL import Image
    from sf3d.system import SF3D
    from sf3d.utils import remove_background,resize_foreground

    require(not torch.cuda.is_available(),"CPU smoke unexpectedly sees CUDA-capable torch")
    marker={
      "stage":"QH1_SF3D_CPU_SMOKE",
      "started_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
      "case_count":6,"device":"cpu","model_revision":lock["candidate"]["model_revision"],
      "source_commit":lock["candidate"]["source_commit"],"automatic_retry":False,"holdout100":"SEALED"
    }
    if not continuation:
        marker_path.write_text(json.dumps(marker,indent=2)+"\n",encoding="utf-8")
    else:
        (meta/"continuation_authorized.json").write_text(json.dumps({
          "schema_version":1,"classification":lock["continuation"]["classification"],
          "same_scientific_attempt":True,"original_attempt_marker_preserved":True,
          "runtime_closure_verdict":closure["verdict"],"case_attempt_count_before_continuation":0
        },indent=2)+"\n",encoding="utf-8")

    load_t0=time.perf_counter()
    model=SF3D.from_pretrained(str(model_dir),config_name="config.yaml",weight_name="model.safetensors")
    model.to("cpu"); model.eval()
    model_load_s=time.perf_counter()-load_t0
    rembg_session=rembg.new_session(pre["rembg_model"],providers=list(pre["providers"]))

    rows=[]; render_manifest=[]
    for idx,c in enumerate(lock["cases"]):
        sid=c["slot_id"]; case_dir=runs/sid; case_dir.mkdir(parents=True,exist_ok=True)
        row={"slot_id":sid,"role":c["role"],"source_path":c["source_path"],"source_sha256":c["source_sha256"],"success":False}
        t0=time.perf_counter()
        try:
            p0=time.perf_counter()
            image=remove_background(Image.open(c["source_path"]).convert("RGBA"),rembg_session)
            image=resize_foreground(image,float(lock["candidate"]["foreground_ratio"]))
            input_png=case_dir/"input.png"; image.save(input_png)
            row["preprocess_seconds"]=time.perf_counter()-p0
            row["prepared_input_sha256"]=sha256_file(input_png)

            i0=time.perf_counter()
            with torch.no_grad():
                mesh,_=model.run_image(
                    [image],
                    bake_resolution=int(lock["candidate"]["texture_resolution"]),
                    remesh=lock["candidate"]["remesh_option"],
                    vertex_count=int(lock["candidate"]["target_vertex_count"]),
                )
            row["generation_seconds"]=time.perf_counter()-i0

            e0=time.perf_counter()
            glb=case_dir/"mesh.glb"
            mesh.export(glb,include_normals=True)
            row["export_seconds"]=time.perf_counter()-e0
            row["glb_bytes"]=glb.stat().st_size
            row["glb_sha256"]=sha256_file(glb)

            scene=trimesh.load(str(glb),force="scene")
            row["glb_load_success"]=bool(getattr(scene,"geometry",{}))
            require(row["glb_load_success"],f"{sid}: GLB reload has no geometry")
            row["success"]=True
            render_manifest.append({"review_id":sid,"case_id":sid,"glb":str(glb),"artifact_sha256":row["glb_sha256"]})
        except Exception as e:
            row["error_type"]=type(e).__name__; row["error"]=str(e); row["traceback"]=traceback.format_exc()
        row["case_wall_seconds"]=time.perf_counter()-t0
        rows.append(row)
        print(f"[{idx+1}/6] {sid} success={row['success']} wall={row['case_wall_seconds']:.1f}s",flush=True)

    result={
      "schema_version":1,"stage":"QH1_SF3D_CPU_SMOKE_GENERATION","status":"COMPLETE",
      "device":"cpu","model_load_seconds":model_load_s,"model_revision":lock["candidate"]["model_revision"],
      "checkpoint_sha256":actual_checkpoint_sha256,"dinov2_checkpoint_sha256":actual_dino_sha256,"openclip_checkpoint_sha256":actual_openclip_sha256,
      "continuation_from_pre_case_failure":continuation,
      "preprocessing":{"rembg_model":pre["rembg_model"],"rembg_model_md5":pre["rembg_model_md5"],"providers":pre["providers"],"u2net_home":u2home},
      "source_commit":lock["candidate"]["source_commit"],"cases":rows,
      "success_count":sum(1 for r in rows if r["success"]),"failed_count":sum(1 for r in rows if not r["success"]),
      "all_cases_attempted":len(rows)==6,"automatic_retry":False,"holdout100":"SEALED"
    }
    (meta/"generation_result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    (meta/"render_manifest.json").write_text(json.dumps(render_manifest,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"generation_result":str(meta/"generation_result.json"),"success_count":result["success_count"],"failed_count":result["failed_count"],"render_manifest":str(meta/"render_manifest.json")},indent=2))
    return 0


def audit_existing_generation(args)->int:
    lock=load_lock(Path(args.lock).resolve())
    out=Path(args.output_root).resolve()
    meta=out/"meta"; runs=out/"runs"
    marker_path=meta/"attempt_started.json"
    result_path=meta/"generation_result.json"
    manifest_path=meta/"render_manifest.json"
    require(marker_path.is_file(),"existing generation audit: attempt_started.json missing")
    require(result_path.is_file(),"existing generation audit: generation_result.json missing")
    require(manifest_path.is_file(),"existing generation audit: render_manifest.json missing")

    marker=read_json(marker_path)
    gen=read_json(result_path)
    manifest=read_json(manifest_path)

    require(marker.get("case_count")==6,"existing generation audit: marker case_count drift")
    require(marker.get("model_revision")==lock["candidate"]["model_revision"],"existing generation audit: marker model_revision drift")
    require(marker.get("source_commit")==lock["candidate"]["source_commit"],"existing generation audit: marker source_commit drift")
    require(marker.get("holdout100")=="SEALED","existing generation audit: marker holdout drift")

    require(gen.get("stage")=="QH1_SF3D_CPU_SMOKE_GENERATION","existing generation audit: wrong stage")
    require(gen.get("status")=="COMPLETE","existing generation audit: result not COMPLETE")
    require(gen.get("device")=="cpu","existing generation audit: device drift")
    require(gen.get("model_revision")==lock["candidate"]["model_revision"],"existing generation audit: model_revision drift")
    require(gen.get("source_commit")==lock["candidate"]["source_commit"],"existing generation audit: source_commit drift")
    require(gen.get("checkpoint_sha256")==lock["candidate"]["model_checkpoint_sha256"],"existing generation audit: SF3D checkpoint drift")
    require(gen.get("dinov2_checkpoint_sha256")==lock["candidate"]["runtime_dependencies"]["dinov2"]["weight_sha256"],"existing generation audit: DINOv2 checkpoint drift")
    require(gen.get("openclip_checkpoint_sha256")==lock["candidate"]["runtime_dependencies"]["openclip"]["weight_sha256"],"existing generation audit: OpenCLIP checkpoint drift")
    require(gen.get("holdout100")=="SEALED","existing generation audit: holdout drift")
    require(gen.get("all_cases_attempted") is True,"existing generation audit: not all exact-six cases were attempted")
    require(gen.get("automatic_retry") is False,"existing generation audit: automatic_retry drift")

    rows=gen.get("cases",[])
    require(len(rows)==6,"existing generation audit: result case count != 6")
    expected=[c["slot_id"] for c in lock["cases"]]
    actual=[r.get("slot_id") for r in rows]
    require(actual==expected,f"existing generation audit: case order/identity drift: {actual}")

    success_rows=[r for r in rows if r.get("success") is True]
    failed_rows=[r for r in rows if r.get("success") is not True]
    require(gen.get("success_count")==len(success_rows),"existing generation audit: success_count drift")
    require(gen.get("failed_count")==len(failed_rows),"existing generation audit: failed_count drift")
    require(len(success_rows)+len(failed_rows)==6,"existing generation audit: attempted-count drift")

    manifest_by={m.get("case_id"):m for m in manifest}
    require(len(manifest_by)==len(success_rows),"existing generation audit: render manifest cardinality drift")
    artifact_checks=[]
    for r in success_rows:
        sid=r["slot_id"]
        case_dir=runs/sid
        inp=case_dir/"input.png"
        glb=case_dir/"mesh.glb"
        require(inp.is_file(),f"existing generation audit: missing prepared input {sid}")
        require(glb.is_file(),f"existing generation audit: missing GLB {sid}")
        require(r.get("prepared_input_sha256")==sha256_file(inp),f"existing generation audit: prepared input SHA drift {sid}")
        require(r.get("glb_sha256")==sha256_file(glb),f"existing generation audit: GLB SHA drift {sid}")
        require(int(r.get("glb_bytes",0))==glb.stat().st_size,f"existing generation audit: GLB byte drift {sid}")
        require(r.get("glb_load_success") is True,f"existing generation audit: GLB load flag not true {sid}")
        m=manifest_by.get(sid)
        require(m is not None,f"existing generation audit: manifest missing {sid}")
        require(m.get("artifact_sha256")==r.get("glb_sha256"),f"existing generation audit: manifest hash drift {sid}")
        artifact_checks.append({"slot_id":sid,"glb_sha256":r["glb_sha256"],"glb_bytes":r["glb_bytes"]})

    audit={
      "schema_version":1,
      "stage":"QH1_SF3D_CPU_SMOKE_EXISTING_GENERATION_AUDIT",
      "verdict":"QH1_SF3D_EXISTING_GENERATION_AUDIT_PASS",
      "same_attempt":True,
      "generation_rerun_required":False,
      "case_count":6,
      "success_count":len(success_rows),
      "failed_count":len(failed_rows),
      "artifacts_verified":artifact_checks,
      "holdout100":"SEALED"
    }
    audit_path=meta/"existing_generation_audit.json"
    audit_path.write_text(json.dumps(audit,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(audit,indent=2))
    return 0

def package(args)->int:
    lock=load_lock(Path(args.lock).resolve())
    out=Path(args.output_root).resolve(); meta=out/"meta"; renders=out/"renders"; review=out/"review"
    gen=read_json(meta/"generation_result.json")
    review.mkdir(parents=True,exist_ok=True)
    csv_path=review/"QH1_SF3D_CPU_SMOKE_REVIEW.csv"
    zip_path=review/"QH1_SF3D_CPU_SMOKE_REVIEW.zip"
    fields=["slot_id","role","incumbent_uat_verdict","incumbent_dominant_defect","sf3d_generation_success","sf3d_glb_load_success","sf3d_generation_seconds","sf3d_uat_verdict","sf3d_dominant_defect","visual_improvement_vs_incumbent","review_notes"]
    rows_by={r["slot_id"]:r for r in gen["cases"]}
    with csv_path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for c in lock["cases"]:
            r=rows_by[c["slot_id"]]
            w.writerow({
              "slot_id":c["slot_id"],"role":c["role"],"incumbent_uat_verdict":c["incumbent_uat_verdict"],
              "incumbent_dominant_defect":c["dominant_defect"],"sf3d_generation_success":r["success"],
              "sf3d_glb_load_success":r.get("glb_load_success",False),"sf3d_generation_seconds":r.get("generation_seconds",""),
              "sf3d_uat_verdict":"","sf3d_dominant_defect":"","visual_improvement_vs_incumbent":"","review_notes":""
            })
    with zipfile.ZipFile(zip_path,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.write(csv_path,"QH1_SF3D_CPU_SMOKE_REVIEW.csv")
        for c in lock["cases"]:
            sid=c["slot_id"]; base=f"{sid}/"
            z.write(c["source_path"],base+"source"+Path(c["source_path"]).suffix.lower())
            z.write(c["incumbent_final_glb"],base+"incumbent/asset.glb")
            for v in VIEWS:
                z.write(c["incumbent_previews"][v],base+f"incumbent/{v}.png")
            r=rows_by[sid]
            if r["success"]:
                glb=out/"runs"/sid/"mesh.glb"; z.write(glb,base+"sf3d/mesh.glb")
                inp=out/"runs"/sid/"input.png"; z.write(inp,base+"sf3d/input.png")
                for v in VIEWS:
                    p=renders/sid/f"{v}.png"
                    require(p.is_file(),f"missing SF3D render {sid}/{v}")
                    z.write(p,base+f"sf3d/{v}.png")
            meta_obj={"slot_id":sid,"incumbent_uat_verdict":c["incumbent_uat_verdict"],"incumbent_dominant_defect":c["dominant_defect"],"sf3d_generation":r}
            z.writestr(base+"metadata.json",json.dumps(meta_obj,indent=2)+"\n")
    pkg={"schema_version":1,"stage":"QH1_SF3D_CPU_SMOKE_REVIEW_PACKAGE","review_csv":str(csv_path),"review_zip":str(zip_path),"review_zip_sha256":sha256_file(zip_path),"case_count":6,"holdout100":"SEALED"}
    (meta/"review_package_result.json").write_text(json.dumps(pkg,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(pkg,indent=2))
    return 0

def main()->int:
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    for name in ("generate","audit-existing","package"):
        p=sub.add_parser(name)
        p.add_argument("--lock",required=True); p.add_argument("--output-root",required=True)
        if name=="generate":
            p.add_argument("--sf3d-repo",required=True); p.add_argument("--model-dir",required=True); p.add_argument("--runtime-closure-evidence",required=True)
    a=ap.parse_args()
    if a.cmd=="generate":
        return generate(a)
    if a.cmd=="audit-existing":
        return audit_existing_generation(a)
    return package(a)

if __name__=="__main__":
    raise SystemExit(main())
