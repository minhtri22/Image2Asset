from __future__ import annotations
import argparse, hashlib, json, struct, subprocess, time, traceback
from pathlib import Path

STAGE="R2.10-D3-A3-M3-EXECUTION"
PASS_VERDICT="D3_A3_M3_NEUTRAL_RENDER_MATERIALIZATION_PASS"
AUTH_TOKEN="R2.10-D3-A3-M3-E-c663aeb0"
EXPECTED_PREFLIGHT_SHA="c663aeb061e7f0d28eee96023afd710e637865bcb6bb3140fc2f261072929c3f"
EXPECTED_M2_AUDIT_SHA="9f4c0b28394645015b1c22c43a86bafa75d447b3d1153d8223d1238ae97ace67"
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

def require(cond:bool,msg:str):
    if not cond:
        raise RuntimeError(msg)

def is_within(child:Path,parent:Path)->bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False

def png_ihdr(p:Path)->tuple[int,int,int,int]:
    with p.open("rb") as f:
        sig=f.read(8)
        require(sig==b"\x89PNG\r\n\x1a\n",f"PNG signature mismatch: {p}")
        length=struct.unpack(">I",f.read(4))[0]
        ctype=f.read(4)
        require(ctype==b"IHDR" and length==13,f"PNG IHDR missing: {p}")
        data=f.read(13)
        require(len(data)==13,f"PNG IHDR truncated: {p}")
        w,h,bit_depth,color_type,compression,filter_method,interlace=struct.unpack(">IIBBBBB",data)
        require(compression==0 and filter_method==0,f"PNG compression/filter mismatch: {p}")
        return w,h,bit_depth,color_type

def render_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--contract",required=True)
    ap.add_argument("--preflight",required=True)
    ap.add_argument("--m2-audit",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_integrity_audit.json")
    ap.add_argument("--m2-inventory",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_artifact_inventory.json")
    ap.add_argument("--m2-root",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction")
    ap.add_argument("--renderer",default=r"research\archive\r2_4_b\blender\render_neutral_multiview.py")
    ap.add_argument("--blender",default=r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--meta-root",default=r"D:\I2A\r2_10_d3_a3_m3")
    a=ap.parse_args()

    auth_path=Path(a.authorization).resolve()
    contract_path=Path(a.contract).resolve()
    preflight_path=Path(a.preflight).resolve()
    audit_path=Path(a.m2_audit).resolve()
    inventory_path=Path(a.m2_inventory).resolve()
    m2_root=Path(a.m2_root).resolve()
    renderer=Path(a.renderer).resolve()
    blender=Path(a.blender).resolve()
    output_root=Path(a.output_root).resolve()
    meta_root=Path(a.meta_root).resolve()
    manifest_path=meta_root/"render_manifest.json"
    marker_path=meta_root/"attempt_started.json"
    result_path=meta_root/"render_result.json"

    auth=read_json(auth_path)
    contract=read_json(contract_path)
    require(auth.get("status")=="AUTHORIZED_RENDERING_ONLY","M3 rendering authorization inactive")
    require(auth.get("authorized") is True and auth.get("rendering_authorized") is True,"M3 rendering not authorized")
    require(auth.get("authorization_token")==AUTH_TOKEN,"M3 rendering authorization token mismatch")
    require(auth.get("scoring_authorized") is False and auth.get("review_authorized") is False and auth.get("d3_b_authorized") is False,"downstream scope unexpectedly open")
    require(auth.get("holdout100")=="SEALED","holdout state mismatch")
    require(contract.get("stage")=="R2.10-D3-A3-M3","M3 contract stage mismatch")

    require(preflight_path.is_file(),"M3 preflight missing")
    require(sha256_file(preflight_path)==EXPECTED_PREFLIGHT_SHA,"M3 preflight SHA mismatch")
    pf=read_json(preflight_path)
    require(pf.get("verdict")=="D3_A3_M3_ZERO_RENDER_PREFLIGHT_PASS","M3 preflight not PASS")
    require(pf.get("checks_passed")==12 and pf.get("checks_failed")==0,"M3 preflight check counts mismatch")
    require(pf.get("rendering_performed") is False and pf.get("holdout100")=="SEALED","M3 preflight boundary mismatch")

    require(sha256_file(audit_path)==EXPECTED_M2_AUDIT_SHA,"M2 audit SHA mismatch")
    require(sha256_file(inventory_path)==EXPECTED_M2_INVENTORY_SHA,"M2 inventory SHA mismatch")
    inventory=read_json(inventory_path)
    rows=inventory.get("artifacts",[])
    require(inventory.get("case_count")==EXPECTED_CASES and len(rows)==EXPECTED_CASES,"M2 inventory exact100 mismatch")
    require(inventory.get("holdout100")=="SEALED","M2 inventory holdout state mismatch")

    seen=set()
    manifest=[]
    for row in rows:
        cid=row.get("case_id")
        require(isinstance(cid,str) and cid and cid not in seen,f"invalid/duplicate case id: {cid}")
        seen.add(cid)
        rel=row.get("artifact_relative_path")
        require(isinstance(rel,str) and rel,"artifact relative path missing")
        p=(m2_root/rel).resolve()
        require(is_within(p,m2_root),f"artifact outside M2 root: {cid}")
        require(p.is_file(),f"artifact missing: {cid}")
        require(sha256_file(p)==row.get("artifact_sha256"),f"artifact SHA drift: {cid}")
        require(p.stat().st_size==row.get("artifact_bytes"),f"artifact byte drift: {cid}")
        manifest.append({"review_id":cid,"case_id":cid,"glb":str(p),"artifact_sha256":row["artifact_sha256"]})
    require(len(manifest)==EXPECTED_CASES,"render manifest row count mismatch")

    renderer_blob=subprocess.run(["git","hash-object",str(renderer)],capture_output=True,text=True,check=True,timeout=30).stdout.strip()
    require(renderer_blob==EXPECTED_RENDERER_BLOB,f"renderer blob drift: {renderer_blob}")
    require(blender.is_file(),f"Blender missing: {blender}")
    ver=subprocess.run([str(blender),"--version"],capture_output=True,text=True,check=True,timeout=30).stdout.splitlines()[0]
    require(ver.startswith("Blender 5.2"),f"Blender family drift: {ver}")

    require(not marker_path.exists(),"M3 one-shot attempt marker already exists; authorization already consumed by a prior start")
    require(not result_path.exists(),"M3 result already exists")
    require(not manifest_path.exists(),"M3 render manifest already exists")
    if output_root.exists():
        existing=[p for p in output_root.rglob("*") if p.is_file() or p.is_dir()]
        require(not existing,f"M3 output root is not empty: {output_root}")

    meta_root.mkdir(parents=True,exist_ok=True)
    manifest_path.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    manifest_sha=sha256_file(manifest_path)
    marker={
      "stage":STAGE,
      "authorization_token":AUTH_TOKEN,
      "preflight_sha256":EXPECTED_PREFLIGHT_SHA,
      "m2_integrity_audit_sha256":EXPECTED_M2_AUDIT_SHA,
      "m2_artifact_inventory_sha256":EXPECTED_M2_INVENTORY_SHA,
      "renderer_git_blob_sha":EXPECTED_RENDERER_BLOB,
      "render_manifest_sha256":manifest_sha,
      "output_root":str(output_root),
      "case_count":EXPECTED_CASES,
      "views_per_case":EXPECTED_VIEWS,
      "expected_png_count":EXPECTED_PNGS,
      "started_unix":time.time(),
      "one_shot":True,
      "automatic_retry":False
    }
    marker_path.write_text(json.dumps(marker,indent=2)+"\n",encoding="utf-8")

    started=time.time()
    try:
        output_root.mkdir(parents=True,exist_ok=True)
        q=subprocess.run([
          str(blender),"--background","--python",str(renderer),"--",
          "--manifest",str(manifest_path),"--out-dir",str(output_root)
        ],capture_output=True,text=True,timeout=7200)
        require(q.returncode==0,
                f"Blender returned rc={q.returncode}\nSTDOUT:\n{q.stdout[-6000:]}\nSTDERR:\n{q.stderr[-6000:]}")

        case_dirs=sorted([p for p in output_root.iterdir() if p.is_dir()])
        expected_ids=sorted(x["case_id"] for x in manifest)
        require([p.name for p in case_dirs]==expected_ids,"render case directory set mismatch")

        all_files=[p for p in output_root.rglob("*") if p.is_file()]
        require(len(all_files)==EXPECTED_PNGS,f"render file count mismatch: {len(all_files)}")
        require(all(p.suffix.lower()==".png" for p in all_files),"non-PNG file found under render root")

        render_rows=[]
        total_bytes=0
        for m in manifest:
            cid=m["case_id"]
            case_dir=output_root/cid
            pngs=[p for p in case_dir.iterdir() if p.is_file()]
            require(len(pngs)==EXPECTED_VIEWS,f"{cid}: file count != 26")
            require({p.stem for p in pngs}==set(VIEW_IDS),f"{cid}: frozen view set mismatch")
            for vid in VIEW_IDS:
                p=case_dir/f"{vid}.png"
                require(p.is_file(),f"missing render: {cid}/{vid}")
                w,h,bit_depth,color_type=png_ihdr(p)
                require((w,h)==(224,224),f"{cid}/{vid}: dimensions {(w,h)}")
                require(bit_depth==8,f"{cid}/{vid}: bit depth {bit_depth}")
                require(color_type==6,f"{cid}/{vid}: PNG color type {color_type} is not RGBA")
                hsh=sha256_file(p)
                size=p.stat().st_size
                total_bytes+=size
                render_rows.append({"case_id":cid,"view_id":vid,"png_sha256":hsh,"bytes":size})

        require(len(render_rows)==EXPECTED_PNGS,"render row count mismatch")
        render_sha=render_set_digest(render_rows)
        result={
          "stage":STAGE,
          "status":"COMPLETE",
          "verdict":PASS_VERDICT,
          "authorization_token":AUTH_TOKEN,
          "preflight_sha256":EXPECTED_PREFLIGHT_SHA,
          "m2_integrity_audit_sha256":EXPECTED_M2_AUDIT_SHA,
          "m2_artifact_inventory_sha256":EXPECTED_M2_INVENTORY_SHA,
          "renderer_git_blob_sha":EXPECTED_RENDERER_BLOB,
          "blender_version":ver,
          "render_manifest_sha256":manifest_sha,
          "case_count":EXPECTED_CASES,
          "views_per_case":EXPECTED_VIEWS,
          "png_count":EXPECTED_PNGS,
          "render_total_bytes":total_bytes,
          "render_set_sha256":render_sha,
          "renders":render_rows,
          "elapsed_s":time.time()-started,
          "governance":{
            "reconstruction_performed":False,
            "dino_model_loaded":False,
            "dino_scoring":False,
            "xfeat_model_loaded":False,
            "xfeat_scoring":False,
            "review_labels_accessed":False,
            "review_performed":False,
            "gt_utility_metrics_accessed":False,
            "threshold_selection_performed":False,
            "holdout_accessed":False
          },
          "scoring_authorized":False,
          "review_authorized":False,
          "d3_b_authorized":False,
          "holdout100":"SEALED"
        }
        result_path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({
          "stage":STAGE,"verdict":PASS_VERDICT,"case_count":EXPECTED_CASES,
          "views_per_case":EXPECTED_VIEWS,"png_count":EXPECTED_PNGS,
          "render_set_sha256":render_sha,"report":str(result_path),
          "report_sha256":sha256_file(result_path),"holdout100":"SEALED"
        },indent=2))
        return 0
    except Exception as e:
        fail={
          "stage":STAGE,
          "status":"FAILED",
          "verdict":"D3_A3_M3_RENDER_MATERIALIZATION_STOPPED",
          "authorization_token":AUTH_TOKEN,
          "preflight_sha256":EXPECTED_PREFLIGHT_SHA,
          "m2_artifact_inventory_sha256":EXPECTED_M2_INVENTORY_SHA,
          "error_type":type(e).__name__,
          "error":str(e),
          "traceback":traceback.format_exc(),
          "elapsed_s":time.time()-started,
          "retry_authorized":False,
          "governance":{
            "scoring_performed":False,
            "review_performed":False,
            "holdout_accessed":False
          },
          "holdout100":"SEALED"
        }
        result_path.write_text(json.dumps(fail,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":fail["verdict"],"error":str(e),
                          "report":str(result_path),"report_sha256":sha256_file(result_path),
                          "retry_authorized":False,"holdout100":"SEALED"},indent=2))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
