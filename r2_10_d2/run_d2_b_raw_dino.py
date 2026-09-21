from __future__ import annotations
import argparse,csv,hashlib,json,math,shutil,subprocess,time
from pathlib import Path

STAGE="R2.10-D2-B"
AUTH_TOKEN="R2.10-D2-B-60bb4ce6"
EXPECTED_AUDIT_SHA="60bb4ce6694ec8ac82eff03c62f404ca11a53ee1131df18d836411e4483c907d"
EXPECTED_D2_CONTRACT_SHA="e6e4bd1baf4c6a72007bbaaed989a284699e78b0893e4a697009e6e9de5e5bc4"
EXPECTED_RENDER_RESULT_SHA="02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62"
EXPECTED_RENDER_SET_SHA="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_ARTIFACT_SET_SHA="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0"
EXPECTED_SCORER_BLOB="dbb7a656a114b9a168320a1d2f8ef23dbbfb6c9f"
EXPECTED_LIB_BLOB="f33e781faae20c51a1735ae1d7a116caac626b5c"
EXPECTED_SOURCE_BLOB="81dcaeb26e00168ee4b8eb483672b81b221fdb95"
EXPECTED_DINO_SHA="a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e"
EXPECTED_DINO_REV="f010b0593df30cda23c40c5fb62811f21e53f5ec"
EXPECTED_DEVICE="Intel(R) Arc(TM) 140V GPU (16GB)"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
VIEW_IDS={f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not (x==0 and y==0 and z==0)}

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

def raw_score_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['score']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_b_dino_authorization.json"))
    ap.add_argument("--d2-a-audit",default=str(root/"r2_10_d2_a_integrity_audit.json"))
    ap.add_argument("--d2-contract",default=str(root/"contracts/r2_10_d2_label_free_scoring_freeze.json"))
    ap.add_argument("--d2-a-result",default=str(root/"r2_10_d2_a_render_result.json"))
    ap.add_argument("--fresh-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--render-root",default=r"D:\I2A\r2_10_d2_neutral_renders")
    ap.add_argument("--dino-model-dir",default=r"D:\I2A\models\dino-vitb16-f010b059")
    ap.add_argument("--python",dest="python_exe",default=r"D:\I2A\r1-xpu\venv\Scripts\python.exe")
    ap.add_argument("--staging-root",default=r"D:\I2A\r2_10_d2_b_dino_staging")
    ap.add_argument("--out-csv",default=str(root/"r2_10_d2_b_dino_raw_scores.csv"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_b_dino_result.json"))
    a=ap.parse_args()

    authp=Path(a.authorization).resolve(); auditp=Path(a.d2_a_audit).resolve(); contractp=Path(a.d2_contract).resolve()
    render_resultp=Path(a.d2_a_result).resolve(); manifestp=Path(a.fresh_manifest).resolve()
    renderroot=Path(a.render_root).resolve(); dino=Path(a.dino_model_dir).resolve()
    py=Path(a.python_exe).resolve(); staging=Path(a.staging_root).resolve()
    outcsv=Path(a.out_csv).resolve(); out=Path(a.out).resolve()
    scorer=(root/"r2_4_b/scripts/score_po_dino.py").resolve()
    lib=(root/"r2_4_b/scripts/po_dino_lib.py").resolve()
    dsrc=(root/"r2_4_b/scripts/dino_source.py").resolve()
    marker=staging.parent/"r2_10_d2_b_attempt_started.json"
    casecsv=staging/"case_manifest.csv"
    datasetroot=staging/"dataset"
    staged_images=datasetroot/"staged500/images"

    auth=read_json(authp)
    require(auth.get("authorized") is True and auth.get("status")=="AUTHORIZED_ONE_SHOT","D2-B authorization inactive")
    require(auth.get("authorization_token")==AUTH_TOKEN,"D2-B token mismatch")
    require(auth.get("d2_contract_sha256")==EXPECTED_D2_CONTRACT_SHA,"D2-B authorization contract SHA mismatch")
    require(contractp.exists() and sha256_file(contractp)==EXPECTED_D2_CONTRACT_SHA,"D2 contract identity mismatch")
    dc=read_json(contractp)
    require(dc.get("stage")=="R2.10-D2" and dc.get("candidate_id")=="PO-DINO-XFEAT-CONJ-v1","D2 contract semantic identity mismatch")
    require(dc["composition"]["d2_scope"]=="RAW_SPECIALIST_SCORES_ONLY","D2 contract scoring scope drift")

    require(auditp.exists() and sha256_file(auditp)==EXPECTED_AUDIT_SHA,"D2-A audit identity mismatch")
    aud=read_json(auditp)
    require(aud.get("verdict")=="D2_A_INDEPENDENT_RENDER_INTEGRITY_AUDIT_PASS","D2-A audit not PASS")
    require(aud.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"audited render-set mismatch")
    require(aud.get("d2_a_close_eligible") is True,"D2-A not close-eligible")
    require(aud.get("d2_b_authorized") is False,"D2-A audit unexpectedly self-authorized D2-B")

    require(render_resultp.exists() and sha256_file(render_resultp)==EXPECTED_RENDER_RESULT_SHA,"D2-A result identity mismatch")
    rr=read_json(render_resultp)
    require(rr.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA and rr.get("png_count")==2600,"D2-A render result mismatch")

    require(manifestp.exists() and sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest identity mismatch")
    fm=read_json(manifestp); cases=fm.get("cases",[])
    require(len(cases)==EXPECTED_CASES,"fresh case count mismatch")
    require(len({x["id"] for x in cases})==EXPECTED_CASES,"fresh case IDs not unique")

    for rel,expected in [(scorer,EXPECTED_SCORER_BLOB),(lib,EXPECTED_LIB_BLOB),(dsrc,EXPECTED_SOURCE_BLOB)]:
        got=run(["git","-C",root,"hash-object",rel],timeout=30).strip()
        require(got==expected,f"source blob drift {rel}: {got}")

    require(dino.is_dir(),"DINO model directory missing")
    require(sha256_file(dino/"pytorch_model.bin")==EXPECTED_DINO_SHA,"DINO weights SHA mismatch")
    require(py.exists(),"Python runtime missing")
    probe=json.loads(run([py,"-c",
        "import json,platform,torch; x=bool(hasattr(torch,'xpu') and torch.xpu.is_available()); "
        "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,'xpu':x,"
        "'count':torch.xpu.device_count() if x else 0,'name':torch.xpu.get_device_name(0) if x else None}))"
    ],timeout=60))
    require(probe.get("python")=="3.12.10","Python drift")
    require(str(probe.get("torch","")).startswith("2.13.0"),"Torch drift")
    require(probe.get("xpu") is True and probe.get("count",0)>=1,"XPU unavailable")
    require(probe.get("name")==EXPECTED_DEVICE,"XPU identity drift")

    require(renderroot.is_dir(),"audited render root missing")
    dirs=[p for p in renderroot.iterdir() if p.is_dir()]
    require(len(dirs)==EXPECTED_CASES,"render root case count mismatch")
    for c in cases:
        cid=c["id"]; rd=renderroot/cid
        require(rd.is_dir(),f"render case missing: {cid}")
        pngs=list(rd.glob("*.png"))
        require(len(pngs)==EXPECTED_VIEWS and {p.stem for p in pngs}==VIEW_IDS,f"render view set mismatch: {cid}")

    require(not marker.exists(),"D2-B one-shot attempt marker already exists")
    if staging.exists():
        require(not any(staging.rglob("*")),"D2-B staging root is not empty")
    require(not outcsv.exists() and not Path(str(outcsv)+".provenance.json").exists() and not out.exists(),"D2-B output already exists")

    staged_images.mkdir(parents=True,exist_ok=True)
    manifest_rows=[]
    for c in cases:
        cid=c["id"]; obj=c["object_id"]
        src=manifestp.parent/c["input_png"]
        require(src.exists(),f"source missing: {cid}")
        require(sha256_file(src)==c["png_sha256"],f"source SHA drift: {cid}")
        dst=staged_images/f"{cid}.png"
        shutil.copyfile(src,dst)
        require(sha256_file(dst)==c["png_sha256"],f"staging byte identity mismatch: {cid}")
        manifest_rows.append({"review_id":cid,"case_id":cid,"object_id":obj})

    with casecsv.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=["review_id","case_id","object_id"])
        w.writeheader(); w.writerows(manifest_rows)

    marker.write_text(json.dumps({
      "stage":STAGE,"authorization_token":AUTH_TOKEN,"started_unix":time.time(),
      "d2_a_audit_sha256":EXPECTED_AUDIT_SHA,"render_set_sha256":EXPECTED_RENDER_SET_SHA,
      "fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,"case_manifest_sha256":sha256_file(casecsv)
    },indent=2)+"\n",encoding="utf-8")

    started=time.time()
    try:
        run([
          py,scorer,
          "--case-manifest",casecsv,
          "--dataset-root",datasetroot,
          "--renders-root",renderroot,
          "--model","facebook/dino-vitb16",
          "--revision",EXPECTED_DINO_REV,
          "--model-local-dir",dino,
          "--device","xpu",
          "--out",outcsv
        ],timeout=14400)

        provp=Path(str(outcsv)+".provenance.json")
        require(outcsv.exists() and provp.exists(),"DINO scorer outputs missing")
        with outcsv.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        require(len(rows)==EXPECTED_CASES,"raw DINO score row count mismatch")
        require([r["case_id"] for r in rows]==[c["id"] for c in cases],"raw DINO case order/identity mismatch")
        require(len({r["case_id"] for r in rows})==EXPECTED_CASES,"raw DINO duplicate case ID")
        for r,c in zip(rows,cases):
            require(r["review_id"]==c["id"] and r["object_id"]==c["object_id"],f"raw DINO metadata mismatch: {c['id']}")
            s=float(r["score"]); require(math.isfinite(s),f"non-finite DINO score: {c['id']}")
            require(r["best_view"] in VIEW_IDS,f"invalid DINO best_view: {c['id']}")

        prov=read_json(provp)
        require(prov.get("candidate")=="PO-DINO-MVC-v1","historical DINO scorer candidate identity mismatch")
        require(prov.get("model")=="facebook/dino-vitb16","DINO model mismatch")
        require(prov.get("requested_revision")==EXPECTED_DINO_REV,"DINO revision mismatch")
        require(prov.get("model_load_mode")=="local_verified_snapshot","DINO load mode mismatch")
        require(prov.get("pytorch_model_sha256")==EXPECTED_DINO_SHA,"DINO weight provenance mismatch")
        require(prov.get("device")=="xpu","DINO device mismatch")
        require(prov.get("cases")==EXPECTED_CASES,"DINO provenance case count mismatch")
        require(prov.get("labels_accessed_during_scoring") is False and prov.get("holdout_accessed") is False,"DINO scorer governance violation")

        digest=raw_score_digest(rows)
        result={
          "stage":STAGE,"status":"COMPLETE","verdict":"D2_B_RAW_DINO_SCORING_PASS",
          "authorization_token":AUTH_TOKEN,
          "d2_a_integrity_audit_sha256":EXPECTED_AUDIT_SHA,
          "render_set_sha256":EXPECTED_RENDER_SET_SHA,
          "fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,
          "artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA,
          "case_count":EXPECTED_CASES,"views_per_case":EXPECTED_VIEWS,
          "raw_score_csv":str(outcsv),"raw_score_csv_sha256":sha256_file(outcsv),
          "provenance_json":str(provp),"provenance_json_sha256":sha256_file(provp),
          "raw_dino_score_set_sha256":digest,
          "score_min":min(float(r["score"]) for r in rows),
          "score_max":max(float(r["score"]) for r in rows),
          "elapsed_s":time.time()-started,
          "runtime_probe":probe,
          "governance":{"xfeat_model_loaded":False,"xfeat_scoring":False,
                        "ecdf_applied":False,"dino_rank_computed":False,
                        "joint_score_computed":False,"review_labels":False,
                        "gt_utility":False,"threshold_selection":False,
                        "holdout_accessed":False},
          "d2_c_authorized":False,"rank_transform_authorized":False,
          "joint_score_authorized":False,"label_evaluation_authorized":False
        }
        out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":result["verdict"],"case_count":EXPECTED_CASES,
                          "raw_dino_score_set_sha256":digest,
                          "raw_score_csv_sha256":result["raw_score_csv_sha256"],
                          "report":str(out),"report_sha256":sha256_file(out),
                          "d2_c_authorized":False},indent=2))
        return 0
    except Exception as e:
        fail={
          "stage":STAGE,"status":"FAILED","verdict":"D2_B_RAW_DINO_SCORING_STOPPED",
          "authorization_token":AUTH_TOKEN,"error":str(e),"elapsed_s":time.time()-started,
          "retry_authorized":False,
          "governance":{"xfeat_model_loaded":False,"xfeat_scoring":False,
                        "ecdf_applied":False,"dino_rank_computed":False,
                        "joint_score_computed":False,"review_labels":False,
                        "gt_utility":False,"threshold_selection":False,
                        "holdout_accessed":False}
        }
        out.write_text(json.dumps(fail,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":fail["verdict"],"error":str(e),
                          "report":str(out),"report_sha256":sha256_file(out),
                          "retry_authorized":False},indent=2))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
