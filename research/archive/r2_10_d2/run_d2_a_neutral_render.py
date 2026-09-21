from __future__ import annotations
import argparse, hashlib, json, subprocess, time
from pathlib import Path
from PIL import Image

STAGE="R2.10-D2-A"
AUTH_TOKEN="R2.10-D2-A-ff8609c0"
EXPECTED_PREFLIGHT_SHA="ff8609c04d3775d4b1f6f42f8625cf064e6fd528dd653e48b7e75e9aa805e0f4"
EXPECTED_D2_CONTRACT_SHA="e6e4bd1baf4c6a72007bbaaed989a284699e78b0893e4a697009e6e9de5e5bc4"
EXPECTED_D1_AUDIT_SHA="a1b987027ee7a0911d95237a1afff36834bee242c5ccdf3ca4dc4c3aadd6ff8b"
EXPECTED_ARTIFACT_SET_SHA="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0"
EXPECTED_RENDERER_BLOB="0fb056cd1982769720e7a8f085e19f424858d2f5"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
EXPECTED_PNGS=2600

def directions():
    return [f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1)
            if not (x==0 and y==0 and z==0)]
VIEW_IDS=directions()

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def require(x:bool,msg:str):
    if not x: raise RuntimeError(msg)

def run(cmd,timeout=None):
    q=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=timeout)
    if q.returncode!=0:
        raise RuntimeError(f"command failed rc={q.returncode}: {' '.join(map(str,cmd))}\nSTDOUT:\n{q.stdout[-5000:]}\nSTDERR:\n{q.stderr[-5000:]}")
    return q.stdout

def artifact_set_digest(rows:list[dict])->str:
    payload="".join(f"{x['case_id']}\0{x['artifact_sha256']}\n" for x in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_a_render_authorization.json"))
    ap.add_argument("--preflight",default=str(root/"r2_10_d2_preflight_result.json"))
    ap.add_argument("--d2-contract",default=str(root/"contracts/r2_10_d2_label_free_scoring_freeze.json"))
    ap.add_argument("--d1-audit",default=str(root/"r2_10_d1_complete_evidence_audit.json"))
    ap.add_argument("--blender",default=r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d2_neutral_renders")
    ap.add_argument("--render-manifest",default=str(root/"r2_10_d2_a_render_manifest.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_a_render_result.json"))
    a=ap.parse_args()

    authp=Path(a.authorization).resolve(); preflightp=Path(a.preflight).resolve()
    contractp=Path(a.d2_contract).resolve(); auditp=Path(a.d1_audit).resolve()
    blender=Path(a.blender).resolve(); outroot=Path(a.output_root).resolve()
    manifestp=Path(a.render_manifest).resolve(); out=Path(a.out).resolve()
    marker=outroot.parent/"r2_10_d2_a_attempt_started.json"
    renderer=(root/"r2_4_b/blender/render_neutral_multiview.py").resolve()

    require(authp.exists(),"D2-A authorization missing")
    auth=read_json(authp)
    require(auth.get("authorized") is True and auth.get("status")=="AUTHORIZED_ONE_SHOT","D2-A authorization inactive")
    require(auth.get("authorization_token")==AUTH_TOKEN,"D2-A token mismatch")
    require(auth.get("case_count")==EXPECTED_CASES and auth.get("views_per_case")==EXPECTED_VIEWS,"D2-A scope mismatch")
    require(auth.get("expected_png_count")==EXPECTED_PNGS,"D2-A expected PNG count mismatch")

    require(preflightp.exists() and sha256_file(preflightp)==EXPECTED_PREFLIGHT_SHA,"preflight identity mismatch")
    pf=read_json(preflightp)
    require(pf.get("verdict")=="D2_PREFLIGHT_PASS" and pf.get("checks_failed")==0,"preflight not PASS")
    require(pf.get("artifact_set_sha256")==EXPECTED_ARTIFACT_SET_SHA,"preflight corpus mismatch")
    require(pf.get("d2_a_authorized") is False,"preflight unexpectedly self-authorized D2-A")

    require(contractp.exists() and sha256_file(contractp)==EXPECTED_D2_CONTRACT_SHA,"D2 contract identity mismatch")
    c=read_json(contractp)
    require(c.get("stage")=="R2.10-D2" and c["renderer"]["output_expected_pngs"]==EXPECTED_PNGS,"D2 render contract mismatch")
    require(c["composition"]["d2_scope"]=="RAW_SPECIALIST_SCORES_ONLY","D2 scope drift")

    require(auditp.exists() and sha256_file(auditp)==EXPECTED_D1_AUDIT_SHA,"D1 audit identity mismatch")
    aj=read_json(auditp)
    require(aj.get("verdict")=="D1_RECONSTRUCTION_EVIDENCE_AUDIT_PASS","D1 audit not PASS")
    require(aj.get("artifact_set_sha256")==EXPECTED_ARTIFACT_SET_SHA,"D1 artifact-set mismatch")
    rows=aj.get("artifacts",[])
    require(len(rows)==EXPECTED_CASES,"D1 audit artifact count mismatch")
    require(len({x["case_id"] for x in rows})==EXPECTED_CASES,"D1 case IDs not unique")
    require(artifact_set_digest(rows)==EXPECTED_ARTIFACT_SET_SHA,"D1 ordered artifact-set digest mismatch")
    for x in rows:
        p=Path(x.get("artifact_path","")) if x.get("artifact_path") else None
        if p is None or not p.exists():
            # audit report stores case/hash/bytes but not necessarily path; derive from known provenance roots.
            cid=x["case_id"]
            if x.get("provenance")=="REPLAY_RESOLVED_SUCCESS":
                p=Path(r"D:\I2A\r2_10_d1_f1_retry")/cid/"reconstruction"/"raw.glb"
            else:
                p=Path(r"D:\I2A\r2_10_d1_reconstruction")/cid/"reconstruction"/"raw.glb"
        require(p.exists(),f"GLB missing: {x['case_id']} -> {p}")
        require(sha256_file(p)==x["artifact_sha256"],f"GLB SHA drift: {x['case_id']}")
        x["_resolved_glb"]=str(p.resolve())

    blob=run(["git","-C",root,"hash-object",renderer],timeout=30).strip()
    require(blob==EXPECTED_RENDERER_BLOB,f"renderer blob drift: {blob}")
    require(blender.exists(),f"Blender missing: {blender}")
    ver=run([blender,"--version"],timeout=30).splitlines()[0]
    require(ver.startswith("Blender 5.2"),f"Blender family drift: {ver}")

    require(not marker.exists(),"D2-A one-shot attempt marker already exists; authorization consumed by a prior attempt")
    if outroot.exists():
        existing=[p for p in outroot.rglob("*") if p.is_file() or p.is_dir()]
        require(not existing,f"D2-A output root is not empty: {outroot}")
    require(not out.exists(),"D2-A result already exists")
    require(not manifestp.exists(),"D2-A render manifest already exists")

    render_manifest=[{"review_id":x["case_id"],"case_id":x["case_id"],"glb":x["_resolved_glb"],
                      "artifact_sha256":x["artifact_sha256"]} for x in rows]
    manifestp.write_text(json.dumps(render_manifest,indent=2)+"\n",encoding="utf-8")
    manifest_sha=sha256_file(manifestp)

    marker.write_text(json.dumps({
      "stage":STAGE,"authorization_token":AUTH_TOKEN,"started_unix":time.time(),
      "preflight_sha256":EXPECTED_PREFLIGHT_SHA,"artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA,
      "render_manifest_sha256":manifest_sha,"output_root":str(outroot)
    },indent=2)+"\n",encoding="utf-8")

    started=time.time()
    status="FAILED"; error=None; blender_stdout=""
    try:
        outroot.mkdir(parents=True,exist_ok=True)
        blender_stdout=run([
          blender,"--background","--python",renderer,"--",
          "--manifest",manifestp,"--out-dir",outroot
        ],timeout=7200)

        dirs=sorted([p for p in outroot.iterdir() if p.is_dir()])
        require(len(dirs)==EXPECTED_CASES,f"render directory count mismatch: {len(dirs)}")
        dir_ids=[p.name for p in dirs]
        expected_ids=sorted(x["case_id"] for x in rows)
        require(dir_ids==expected_ids,"render directory IDs mismatch")

        render_rows=[]; total_bytes=0
        for x in rows:
            cid=x["case_id"]; case_dir=outroot/cid
            pngs=sorted(case_dir.glob("*.png"))
            require(len(pngs)==EXPECTED_VIEWS,f"{cid}: PNG count {len(pngs)} != {EXPECTED_VIEWS}")
            require({p.stem for p in pngs}==set(VIEW_IDS),f"{cid}: view set mismatch")
            for vid in VIEW_IDS:
                p=case_dir/f"{vid}.png"
                require(p.exists(),f"missing render {cid}/{vid}")
                with Image.open(p) as im:
                    require(im.size==(224,224),f"render size mismatch {cid}/{vid}: {im.size}")
                    require(im.mode=="RGBA",f"render mode mismatch {cid}/{vid}: {im.mode}")
                    im.verify()
                h=sha256_file(p); b=p.stat().st_size; total_bytes+=b
                render_rows.append({"case_id":cid,"view_id":vid,"png_sha256":h,"bytes":b})
        require(len(render_rows)==EXPECTED_PNGS,"render row count mismatch")
        payload="".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in render_rows).encode("utf-8")
        render_set_sha=hashlib.sha256(payload).hexdigest()
        status="SUCCESS"
        result={
          "stage":STAGE,"status":"COMPLETE","verdict":"D2_A_NEUTRAL_RENDER_MATERIALIZATION_PASS",
          "authorization_token":AUTH_TOKEN,
          "preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,
          "d2_contract_sha256":EXPECTED_D2_CONTRACT_SHA,
          "d1_evidence_audit_sha256":EXPECTED_D1_AUDIT_SHA,
          "artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA,
          "renderer_git_blob_sha":EXPECTED_RENDERER_BLOB,
          "blender_version":ver,
          "render_manifest_sha256":manifest_sha,
          "case_count":EXPECTED_CASES,"views_per_case":EXPECTED_VIEWS,
          "png_count":EXPECTED_PNGS,"render_total_bytes":total_bytes,
          "render_set_sha256":render_set_sha,
          "renders":render_rows,
          "elapsed_s":time.time()-started,
          "governance":{"dino_model_loaded":False,"dino_scoring":False,
                        "xfeat_model_loaded":False,"xfeat_scoring":False,
                        "ecdf_applied":False,"joint_score_computed":False,
                        "review_labels":False,"gt_utility":False,
                        "threshold_selection":False,"holdout_accessed":False},
          "d2_b_authorized":False,"d2_c_authorized":False
        }
        out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":result["verdict"],"case_count":EXPECTED_CASES,
                          "png_count":EXPECTED_PNGS,"render_set_sha256":render_set_sha,
                          "report":str(out),"report_sha256":sha256_file(out),
                          "d2_b_authorized":False,"d2_c_authorized":False},indent=2))
        return 0
    except Exception as e:
        error=str(e)
        fail={
          "stage":STAGE,"status":"FAILED","verdict":"D2_A_RENDER_MATERIALIZATION_STOPPED",
          "authorization_token":AUTH_TOKEN,"preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,
          "artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA,"error":error,
          "elapsed_s":time.time()-started,
          "governance":{"dino_model_loaded":False,"dino_scoring":False,
                        "xfeat_model_loaded":False,"xfeat_scoring":False,
                        "ecdf_applied":False,"joint_score_computed":False,
                        "review_labels":False,"gt_utility":False,
                        "threshold_selection":False,"holdout_accessed":False},
          "retry_authorized":False
        }
        out.write_text(json.dumps(fail,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":fail["verdict"],"error":error,
                          "report":str(out),"report_sha256":sha256_file(out),
                          "retry_authorized":False},indent=2))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
