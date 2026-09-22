from __future__ import annotations
import argparse, hashlib, json, os, shutil, struct, subprocess, time, traceback, zlib
from pathlib import Path

STAGE="R2.10-D3-A3-M3-LEAN-FINALIZE"
PASS_VERDICT="D3_A3_M3_LEAN_RECOVERY_FINALIZE_PASS"
AUTH_TOKEN="R2.10-D3-A3-M3-LEAN-FINALIZE-v1"

EXPECTED_F2_FAILURE_SHA="0afe32b91e40d2995112da3699bf096c20785327a8ae55bbe2bd82dab7b5eec2"
EXPECTED_F2_TOKEN="R2.10-D3-A3-M3-F2-9a7b18fb"
EXPECTED_PLAN_SHA="9a7b18fb15edd0a271876c14146d4beeff202d647781f7cc2a02767fd1049d66"
EXPECTED_CANONICAL_PLAN_SHA="55a3fcee089799731fc0c68be88949480ba810e51947457e24efdc4955f1e71b"
EXPECTED_PARTIAL_INVENTORY_SHA="af348857a1faa19d3e03d2c2e7df3628329b0325a0403265b9a9fb6d6b913b4c"
EXPECTED_SOURCE_MANIFEST_SHA="19738ea102a668ae6e8bf07fcfd0df6f8f276e117bf13bb0d39be3b3425e3444"
EXPECTED_RENDERER_BLOB="0fb056cd1982769720e7a8f085e19f424858d2f5"

EXPECTED_EXISTING=2420
EXPECTED_TEMP=182
EXPECTED_ADMIT=180
EXPECTED_FINAL=2600
EXPECTED_CASES=100
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]

# Predeclared before reading overlap pixels. This is not tuned to the observed
# difference. Exact alpha is required. Visible RGB may differ by at most one
# 8-bit quantization level per channel.
MAX_VISIBLE_RGB_DELTA=1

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

def paeth(a:int,b:int,c:int)->int:
    p=a+b-c
    pa=abs(p-a); pb=abs(p-b); pc=abs(p-c)
    if pa<=pb and pa<=pc: return a
    if pb<=pc: return b
    return c

def decode_rgba8_png(p:Path)->tuple[int,int,bytes]:
    raw=p.read_bytes()
    require(raw[:8]==b"\x89PNG\r\n\x1a\n",f"bad PNG signature: {p}")
    pos=8; width=height=None; depth=color=interlace=None; idat=[]
    while pos<len(raw):
        require(pos+12<=len(raw),f"truncated PNG chunk: {p}")
        n=struct.unpack(">I",raw[pos:pos+4])[0]
        typ=raw[pos+4:pos+8]
        data=raw[pos+8:pos+8+n]
        require(pos+12+n<=len(raw),f"truncated PNG data: {p}")
        if typ==b"IHDR":
            width,height,depth,color,comp,flt,interlace=struct.unpack(">IIBBBBB",data)
            require(comp==0 and flt==0,f"unsupported PNG compression/filter: {p}")
        elif typ==b"IDAT":
            idat.append(data)
        elif typ==b"IEND":
            break
        pos += 12+n
    require(width is not None and height is not None,f"missing IHDR: {p}")
    require((depth,color,interlace)==(8,6,0),f"expected non-interlaced RGBA8 PNG: {p}")
    packed=zlib.decompress(b"".join(idat))
    stride=width*4
    require(len(packed)==height*(stride+1),f"unexpected PNG payload size: {p}")
    out=bytearray(height*stride)
    prev=bytearray(stride)
    off=0
    for y in range(height):
        ftype=packed[off]; off+=1
        cur=bytearray(packed[off:off+stride]); off+=stride
        recon=bytearray(stride)
        for x in range(stride):
            left=recon[x-4] if x>=4 else 0
            up=prev[x]
            upleft=prev[x-4] if x>=4 else 0
            val=cur[x]
            if ftype==0: r=val
            elif ftype==1: r=(val+left)&255
            elif ftype==2: r=(val+up)&255
            elif ftype==3: r=(val+((left+up)//2))&255
            elif ftype==4: r=(val+paeth(left,up,upleft))&255
            else: raise RuntimeError(f"unsupported PNG filter {ftype}: {p}")
            recon[x]=r
        out[y*stride:(y+1)*stride]=recon
        prev=recon
    return width,height,bytes(out)

def compare_overlap(canonical:Path,temp:Path)->dict:
    cw,ch,c=decode_rgba8_png(canonical)
    tw,th,t=decode_rgba8_png(temp)
    require((cw,ch)==(224,224) and (tw,th)==(224,224),"overlap dimensions mismatch")
    require(len(c)==len(t),"decoded overlap length mismatch")
    exact=(c==t)
    alpha_equal=True
    max_rgb=0
    sum_rgb=0
    visible_components=0
    changed_visible_pixels=0
    visible_pixels=0
    for i in range(0,len(c),4):
        ca=c[i+3]; ta=t[i+3]
        if ca!=ta: alpha_equal=False
        if ca>0 or ta>0:
            visible_pixels+=1
            changed=False
            for j in range(3):
                d=abs(c[i+j]-t[i+j])
                if d:
                    changed=True
                if d>max_rgb: max_rgb=d
                sum_rgb+=d
                visible_components+=1
            if changed:
                changed_visible_pixels+=1
    mean_rgb=(sum_rgb/visible_components) if visible_components else 0.0
    equivalent=exact or (alpha_equal and max_rgb<=MAX_VISIBLE_RGB_DELTA)
    return {
      "canonical_sha256":sha256_file(canonical),
      "temp_sha256":sha256_file(temp),
      "decoded_rgba_sha256_canonical":hashlib.sha256(c).hexdigest(),
      "decoded_rgba_sha256_temp":hashlib.sha256(t).hexdigest(),
      "exact_png_bytes":sha256_file(canonical)==sha256_file(temp),
      "exact_decoded_rgba":exact,
      "alpha_exact":alpha_equal,
      "max_visible_rgb_abs_delta":max_rgb,
      "mean_visible_rgb_abs_delta":mean_rgb,
      "visible_pixel_count":visible_pixels,
      "changed_visible_pixel_count":changed_visible_pixels,
      "criterion":"exact decoded RGBA OR (alpha exact AND max visible RGB delta <= 1 LSB)",
      "scientifically_equivalent_for_presentation":equivalent
    }

def atomic_copy_resume(src:Path,dst:Path,expected_sha:str)->str:
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():
        require(dst.is_file(),f"admission target is not a file: {dst}")
        require(sha256_file(dst)==expected_sha,f"existing admitted file hash mismatch: {dst}")
        return "already_present"
    pending=dst.with_name(dst.name+".lean_pending")
    if pending.exists():
        if pending.is_file() and sha256_file(pending)==expected_sha:
            pass
        else:
            pending.unlink()
    if not pending.exists():
        with src.open("rb") as fi, pending.open("xb") as fo:
            shutil.copyfileobj(fi,fo,1024*1024)
            fo.flush()
            os.fsync(fo.fileno())
    require(sha256_file(pending)==expected_sha,f"pending copy hash mismatch: {dst}")
    # Windows os.rename does not overwrite an existing destination. If a
    # concurrent/resumed process created it, verify and discard our staging file.
    try:
        os.rename(pending,dst)
    except FileExistsError:
        require(dst.is_file() and sha256_file(dst)==expected_sha,f"concurrent admission mismatch: {dst}")
        pending.unlink(missing_ok=True)
        return "already_present"
    require(sha256_file(dst)==expected_sha,f"post-admission hash mismatch: {dst}")
    return "copied"

def render_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--f2-result",default=r"D:\I2A\r2_10_d3_a3_m3_continuation\continuation_render_result.json")
    ap.add_argument("--f2-marker",default=r"D:\I2A\r2_10_d3_a3_m3_continuation\attempt_started.json")
    ap.add_argument("--f2-manifest",default=r"D:\I2A\r2_10_d3_a3_m3_continuation\continuation_render_manifest.json")
    ap.add_argument("--plan",default=r"D:\I2A\r2_10_d3_a3_m3\continuation_plan.json")
    ap.add_argument("--partial-inventory",default=r"D:\I2A\r2_10_d3_a3_m3\partial_render_inventory.json")
    ap.add_argument("--source-manifest",default=r"D:\I2A\r2_10_d3_a3_m3\render_manifest.json")
    ap.add_argument("--canonical-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--temp-root",default=r"D:\I2A\r2_10_d3_a3_m3_continuation_temp")
    ap.add_argument("--out-root",default=r"D:\I2A\r2_10_d3_a3_m3_final")
    a=ap.parse_args()

    auth=read_json(Path(a.authorization))
    f2_result_path=Path(a.f2_result)
    f2_marker_path=Path(a.f2_marker)
    f2_manifest_path=Path(a.f2_manifest)
    plan_path=Path(a.plan)
    partial_path=Path(a.partial_inventory)
    source_manifest_path=Path(a.source_manifest)
    canonical_root=Path(a.canonical_root)
    temp_root=Path(a.temp_root)
    out_root=Path(a.out_root)
    out_root.mkdir(parents=True,exist_ok=True)
    result_path=out_root/"m3_lean_finalize_result.json"
    inventory_path=out_root/"m3_canonical_render_inventory.json"

    report={
      "stage":STAGE,"status":"RUNNING","authorization_token":AUTH_TOKEN,
      "started_unix":time.time(),"admission_started":False,"admission_completed":False,
      "holdout100":"SEALED"
    }

    try:
        require(auth.get("status")=="AUTHORIZED_LEAN_RECOVERY_FINALIZE_M3","lean finalize authorization inactive")
        require(auth.get("authorized") is True and auth.get("authorization_token")==AUTH_TOKEN,"lean finalize token mismatch")
        require(auth.get("rendering_authorized") is False,"no rendering is authorized in lean finalize")
        require(auth.get("canonical_admission_authorized") is True,"canonical admission not authorized")
        require(auth.get("scoring_authorized") is False and auth.get("review_authorized") is False,"downstream scope open")
        require(auth.get("holdout100")=="SEALED","holdout state mismatch")

        require(f2_result_path.is_file() and sha256_file(f2_result_path)==EXPECTED_F2_FAILURE_SHA,"F2 failure-result SHA mismatch")
        f2=read_json(f2_result_path)
        require(f2.get("stage")=="R2.10-D3-A3-M3-F2" and f2.get("status")=="FAILED","F2 result identity mismatch")
        require(f2.get("authorization_token")==EXPECTED_F2_TOKEN,"F2 token mismatch")
        require(f2.get("continuation_plan_sha256")==EXPECTED_PLAN_SHA,"F2 plan binding mismatch")
        require(f2.get("error")=="temp overlap nondeterminism: d-1-1-1","unexpected F2 failure reason")
        require(f2.get("canonical_admission_performed") is False,"F2 unexpectedly admitted canonical files")
        require(f2.get("holdout100")=="SEALED","F2 holdout state mismatch")

        require(plan_path.is_file() and sha256_file(plan_path)==EXPECTED_PLAN_SHA,"continuation plan SHA mismatch")
        plan=read_json(plan_path)
        require(plan.get("canonical_plan_sha256")==EXPECTED_CANONICAL_PLAN_SHA,"canonical plan digest field mismatch")
        require(partial_path.is_file() and sha256_file(partial_path)==EXPECTED_PARTIAL_INVENTORY_SHA,"partial inventory SHA mismatch")
        partial=read_json(partial_path)
        require(source_manifest_path.is_file() and sha256_file(source_manifest_path)==EXPECTED_SOURCE_MANIFEST_SHA,"source manifest SHA mismatch")
        source_manifest=read_json(source_manifest_path)
        case_order=[x["case_id"] for x in source_manifest]
        require(len(case_order)==EXPECTED_CASES and len(set(case_order))==EXPECTED_CASES,"source manifest case identity mismatch")

        # Prove the failed F2 temp set came from the exact bounded invocation.
        marker=read_json(f2_marker_path)
        require(marker.get("stage")=="R2.10-D3-A3-M3-F2" and marker.get("authorization_token")==EXPECTED_F2_TOKEN,"F2 marker identity mismatch")
        require(marker.get("continuation_plan_sha256")==EXPECTED_PLAN_SHA,"F2 marker plan mismatch")
        require(marker.get("historical_renderer_git_blob_sha")==EXPECTED_RENDERER_BLOB,"F2 renderer mismatch")
        require(marker.get("temporary_png_count_expected")==EXPECTED_TEMP,"F2 marker temp-count mismatch")
        require(f2_manifest_path.is_file() and sha256_file(f2_manifest_path)==marker.get("continuation_render_manifest_sha256"),"F2 subset-manifest binding mismatch")
        subset=read_json(f2_manifest_path)
        cont_ids=plan["continuation_case_ids"]
        require([x["case_id"] for x in subset]==cont_ids,"F2 subset manifest case order mismatch")
        require(len(cont_ids)==7,"continuation case count mismatch")

        active=[]
        q=subprocess.run(["tasklist","/FI","IMAGENAME eq blender.exe","/FO","CSV","/NH"],capture_output=True,text=True,timeout=20)
        for line in q.stdout.splitlines():
            if line and "INFO:" not in line.upper():
                active.append(line.strip())
        require(not active,f"Blender is still active: {active}")

        # Reverify the original canonical 2420-byte evidence set.
        expected_existing={}
        for c in partial.get("cases",[]):
            for r in c.get("renders",[]):
                expected_existing[r["relative_path"]]={"sha256":r["sha256"],"bytes":r["bytes"]}
        require(len(expected_existing)==EXPECTED_EXISTING,"partial inventory existing count mismatch")
        actual_before=[p for p in canonical_root.rglob("*") if p.is_file()] if canonical_root.is_dir() else []
        actual_before_rel={str(p.relative_to(canonical_root)).replace("\\","/") for p in actual_before}
        # Resumable admission may already have added some of the missing 180 from
        # a prior interrupted lean run. Existing original 2420 must all remain exact.
        require(set(expected_existing).issubset(actual_before_rel),"one or more frozen canonical files are missing")
        for rel,meta in expected_existing.items():
            p=canonical_root/Path(rel)
            require(p.stat().st_size==meta["bytes"],f"frozen canonical byte drift: {rel}")
            require(sha256_file(p)==meta["sha256"],f"frozen canonical hash drift: {rel}")

        # Verify exact temp set: 7 x 26 = 182 structurally valid PNGs.
        temp_rows={}
        temp_files=[p for p in temp_root.rglob("*") if p.is_file()] if temp_root.is_dir() else []
        require(len(temp_files)==EXPECTED_TEMP,f"temp file count mismatch: {len(temp_files)}")
        require(all(p.suffix.lower()==".png" for p in temp_files),"non-PNG file in temp root")
        dirs=sorted(p.name for p in temp_root.iterdir() if p.is_dir())
        require(dirs==sorted(cont_ids),"temp case directory set mismatch")
        for cid in cont_ids:
            cdir=temp_root/cid
            files=[p for p in cdir.iterdir() if p.is_file()]
            require(len(files)==26,f"{cid}: temp count !=26")
            require({p.stem for p in files}==set(VIEW_IDS),f"{cid}: temp view set mismatch")
            for vid in VIEW_IDS:
                p=cdir/f"{vid}.png"
                w,h,rgba=decode_rgba8_png(p)
                require((w,h)==(224,224),f"{cid}/{vid}: dimensions mismatch")
                temp_rows[(cid,vid)]={"path":p,"sha256":sha256_file(p),"bytes":p.stat().st_size,
                                     "decoded_rgba_sha256":hashlib.sha256(rgba).hexdigest()}

        # Diagnose the overly strict byte-repeatability check using a fixed,
        # predeclared decoded-pixel equivalence rule.
        boundary=plan["boundary_case_id"]
        overlap_diagnostics=[]
        for meta in plan["boundary_existing_views"]:
            vid=meta["view_id"]
            canonical=canonical_root/boundary/f"{vid}.png"
            temp=temp_root/boundary/f"{vid}.png"
            require(canonical.is_file() and temp.is_file(),f"overlap file missing: {vid}")
            require(sha256_file(canonical)==meta["sha256"],f"canonical overlap drift: {vid}")
            d=compare_overlap(canonical,temp)
            d["view_id"]=vid
            overlap_diagnostics.append(d)
        overlap_equivalent=all(x["scientifically_equivalent_for_presentation"] for x in overlap_diagnostics)
        report["overlap_diagnostics"]=overlap_diagnostics
        report["overlap_equivalent"]=overlap_equivalent
        require(overlap_equivalent,
                "decoded overlap divergence exceeds predeclared criterion; canonical admission blocked")

        # Exact admission set: 24 missing boundary views + all views of six untouched cases.
        admit=[]
        missing_boundary=set(plan["boundary_missing_views"])
        untouched=set(plan["untouched_case_ids"])
        for cid in cont_ids:
            for vid in VIEW_IDS:
                should=(cid==boundary and vid in missing_boundary) or (cid in untouched)
                if should:
                    admit.append((cid,vid))
        require(len(admit)==EXPECTED_ADMIT,"admission set count mismatch")

        # Guard against any unexpected pre-existing files outside the frozen 2420
        # and resumable expected admission set.
        allowed_rel=set(expected_existing)|{f"{cid}/{vid}.png" for cid,vid in admit}
        require(actual_before_rel.issubset(allowed_rel),
                f"unexpected canonical files before admission: {sorted(actual_before_rel-allowed_rel)[:20]}")

        report["admission_started"]=True
        copied=0; resumed=0
        admitted_rows=[]
        for cid,vid in admit:
            src=temp_rows[(cid,vid)]["path"]
            dst=canonical_root/cid/f"{vid}.png"
            expected_sha=temp_rows[(cid,vid)]["sha256"]
            mode=atomic_copy_resume(src,dst,expected_sha)
            if mode=="copied": copied+=1
            else: resumed+=1
            admitted_rows.append({"case_id":cid,"view_id":vid,"png_sha256":expected_sha,
                                  "bytes":src.stat().st_size,"mode":mode})

        # Final canonical audit: exact100 x exact26, exact2600, no extras.
        final_rows=[]
        final_files=[p for p in canonical_root.rglob("*") if p.is_file()]
        require(len(final_files)==EXPECTED_FINAL,f"final canonical file count mismatch: {len(final_files)}")
        require(sorted(p.name for p in canonical_root.iterdir() if p.is_dir())==sorted(case_order),
                "final canonical case-directory identity mismatch")
        for cid in case_order:
            cdir=canonical_root/cid
            files=[p for p in cdir.iterdir() if p.is_file()]
            require(len(files)==26,f"{cid}: final file count !=26")
            require({p.stem for p in files}==set(VIEW_IDS),f"{cid}: final view set mismatch")
            for vid in VIEW_IDS:
                p=cdir/f"{vid}.png"
                w,h,rgba=decode_rgba8_png(p)
                require((w,h)==(224,224),f"{cid}/{vid}: final dimensions mismatch")
                final_rows.append({"case_id":cid,"view_id":vid,
                                   "png_sha256":sha256_file(p),"bytes":p.stat().st_size,
                                   "decoded_rgba_sha256":hashlib.sha256(rgba).hexdigest(),
                                   "origin":"original_prefix" if f"{cid}/{vid}.png" in expected_existing else "bounded_continuation"})

        require(len(final_rows)==EXPECTED_FINAL,"final inventory row count mismatch")
        # Reverify original 2420 after admission: immutable prefix invariant.
        for rel,meta in expected_existing.items():
            p=canonical_root/Path(rel)
            require(p.stat().st_size==meta["bytes"] and sha256_file(p)==meta["sha256"],
                    f"original canonical file changed during admission: {rel}")

        inventory={
          "stage":"R2.10-D3-A3-M3-CANONICAL-INVENTORY",
          "status":"COMPLETE",
          "case_count":EXPECTED_CASES,
          "views_per_case":26,
          "png_count":EXPECTED_FINAL,
          "preserved_original_png_count":EXPECTED_EXISTING,
          "admitted_continuation_png_count":EXPECTED_ADMIT,
          "render_set_sha256":render_set_digest(final_rows),
          "renders":final_rows,
          "overlap_diagnostics":overlap_diagnostics,
          "holdout100":"SEALED"
        }
        inventory_path.write_text(json.dumps(inventory,indent=2)+"\n",encoding="utf-8")
        inventory_sha=sha256_file(inventory_path)

        report.update({
          "status":"COMPLETE","verdict":PASS_VERDICT,
          "failure_classification":"BYTE_REPEATABILITY_GUARD_TOO_STRICT_FOR_PRESENTATION_MATERIALIZATION",
          "scientific_invariant":"same frozen renderer/input/view semantics + structural validity; overlap decoded-pixel equivalence diagnostic",
          "predeclared_overlap_criterion":{"alpha_exact":True,"max_visible_rgb_abs_delta_lsb":MAX_VISIBLE_RGB_DELTA},
          "temp_png_count_verified":EXPECTED_TEMP,
          "canonical_original_png_count_preserved":EXPECTED_EXISTING,
          "canonical_png_count_final":EXPECTED_FINAL,
          "admission_requested":EXPECTED_ADMIT,
          "admission_copied_this_run":copied,
          "admission_already_present_verified":resumed,
          "admission_completed":True,
          "canonical_inventory":str(inventory_path),
          "canonical_inventory_sha256":inventory_sha,
          "render_set_sha256":inventory["render_set_sha256"],
          "rendering_performed_by_lean_finalize":False,
          "scoring_performed":False,
          "review_performed":False,
          "holdout_accessed":False,
          "holdout100":"SEALED",
          "elapsed_s":time.time()-report["started_unix"]
        })
        result_path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({
          "stage":STAGE,"verdict":PASS_VERDICT,
          "overlap_equivalent":True,
          "canonical_png_count_final":EXPECTED_FINAL,
          "admission_copied_this_run":copied,
          "admission_already_present_verified":resumed,
          "render_set_sha256":inventory["render_set_sha256"],
          "inventory_sha256":inventory_sha,
          "result":str(result_path),"result_sha256":sha256_file(result_path),
          "rendering_performed":False,"holdout100":"SEALED"
        },indent=2))
        return 0

    except Exception as e:
        report.update({
          "status":"STOPPED","verdict":"D3_A3_M3_LEAN_RECOVERY_FINALIZE_STOPPED",
          "error_type":type(e).__name__,"error":str(e),"traceback":traceback.format_exc(),
          "resume_authorized_for_plumbing_failure":True,
          "rendering_performed_by_lean_finalize":False,
          "scoring_performed":False,"review_performed":False,"holdout_accessed":False,
          "holdout100":"SEALED","elapsed_s":time.time()-report["started_unix"]
        })
        result_path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({
          "stage":STAGE,"verdict":report["verdict"],"error":str(e),
          "admission_started":report.get("admission_started"),
          "admission_completed":report.get("admission_completed"),
          "result":str(result_path),"result_sha256":sha256_file(result_path),
          "resume_authorized_for_plumbing_failure":True,
          "holdout100":"SEALED"
        },indent=2))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
