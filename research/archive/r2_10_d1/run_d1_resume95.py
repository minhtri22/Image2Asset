from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, sys, time, traceback
from pathlib import Path

STAGE="R2.10-D1-RESUME95"
AUTH_TOKEN="R2.10-D1-RESUME95-fe2a56a3"
EXPECTED_CONTRACT_SHA="256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d"
EXPECTED_PREFLIGHT_SHA="be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e"
EXPECTED_PARTIAL_SHA="54a65c66db5fd9720d8ac20b6946e44838c3537ce430850fed7a54bd7dd97a6b"
EXPECTED_F1_SHA="38b1600bca022d427f5eb3e9ccba06dc09a83bc908c98c746fab887fbce2a7df"
EXPECTED_REPLAY_SHA="fe2a56a3c387432f156fd5192576dbde0e664f3137c6f875830e7388953ce07d"
EXPECTED_REPLAY_ARTIFACT_SHA="7358fd634a1840145fb2e3bbeac7bd2fe039b07840576530b294b0fcfb919e87"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_TRIPOSR_COMMIT="4feebafc0d09fb7006deec09d25a978b03e793de"
EXPECTED_CKPT_SHA="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"
EXPECTED_HIST_RUNNER_SHA="c95fb2ab87ce24505d4512e3ec9029d1acef6ec9e5a078e65a1b20695e0f2bb4"
EXPECTED_HIST_MODELS_SHA="a0b29f7afd0ac552877eebaba9104a29f4a0514b1ffc4d8eccbb31f5fbb9657d"
EXPECTED_WORKER_SHA="6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810"
EXPECTED_RUNTIME_RUN_SHA="9ed62b3e863bd1479282348407f4185f6d77a464abf8bf6883a6663e21298abe"
RESOLVED_CASES=[
 "022_windex_bottle__v00",
 "022_windex_bottle__v02",
 "022_windex_bottle__v04",
 "022_windex_bottle__v06",
 "022_windex_bottle__v08",
]
REPLAY_CASE="022_windex_bottle__v08"

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def require(x:bool,msg:str):
    if not x: raise RuntimeError(msg)

def verify_hash(p:Path,expected:str,label:str):
    require(p.exists(),f"{label} missing: {p}")
    got=sha256_file(p)
    require(got==expected,f"{label} SHA mismatch: {got} != {expected}")

def normalize_marker(s:str)->str:
    return s.lstrip("\ufeff").strip().lower()

def configure_env(runtime:Path,models:Path):
    os.environ["I2A_TRIPOSR_REPO"]=str((runtime/"TripoSR").resolve())
    os.environ["I2A_TRIPOSR_REPO_COMMIT"]=EXPECTED_TRIPOSR_COMMIT
    os.environ["I2A_TRIPOSR_MODEL_PATH"]=str((models/"triposr-model").resolve())
    os.environ["I2A_TRIPOSR_MODEL_SHA256"]=EXPECTED_CKPT_SHA
    os.environ["I2A_TRIPOSR_DEVICE"]="xpu"
    os.environ["I2A_TRIPOSR_MC_RESOLUTION"]="256"
    os.environ["I2A_TRIPOSR_CHUNK_SIZE"]="4096"
    os.environ["I2A_TRIPOSR_FOREGROUND_RATIO"]="0.85"
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"

def runtime_probe(py:Path)->dict:
    code=("import json,platform,torch;"
          "x=bool(hasattr(torch,'xpu') and torch.xpu.is_available());"
          "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,"
          "'xpu_available':x,'xpu_count':torch.xpu.device_count() if x else 0,"
          "'xpu_name':torch.xpu.get_device_name(0) if x else None}))")
    q=subprocess.run([str(py),"-c",code],capture_output=True,text=True,check=True,timeout=60)
    d=json.loads(q.stdout.strip())
    require(d.get("python")=="3.12.10","Python runtime drift")
    require(str(d.get("torch","")).startswith("2.13.0"),"Torch runtime drift")
    require(d.get("xpu_available") is True and d.get("xpu_count",0)>=1,"XPU unavailable")
    require(d.get("xpu_name")=="Intel(R) Arc(TM) 140V GPU (16GB)","XPU identity drift")
    return d

def valid_resume(ev:Path,input_sha:str)->bool:
    if not ev.exists(): return False
    try:
        e=read_json(ev)
        if e.get("status")!="SUCCESS": return False
        if e.get("input_sha256")!=input_sha: return False
        if e.get("authorization_token")!=AUTH_TOKEN: return False
        if e.get("contract_sha256")!=EXPECTED_CONTRACT_SHA: return False
        if e.get("preflight_report_sha256")!=EXPECTED_PREFLIGHT_SHA: return False
        art=Path(e["artifact_path"])
        return art.exists() and sha256_file(art)==e.get("artifact_sha256")
    except Exception:
        return False

def write_aggregate(out:Path,cases:list[dict],started:float,verdict:str):
    success=sum(1 for x in cases if x.get("status") in {"ORIGINAL_SUCCESS","REPLAY_RESOLVED_SUCCESS","SUCCESS","RESUMED_SUCCESS"})
    failed=sum(1 for x in cases if x.get("status")=="FAILED")
    report={
      "stage":STAGE,
      "status":"COMPLETE" if success==100 and failed==0 else "PARTIAL",
      "verdict":verdict,
      "case_count_expected":100,
      "success_count":success,
      "failed_count":failed,
      "resolved_prior_count":5,
      "resume_target_count":95,
      "cases":cases,
      "elapsed_s":time.time()-started,
      "contract_sha256":EXPECTED_CONTRACT_SHA,
      "preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,
      "original_partial_aggregate_sha256":EXPECTED_PARTIAL_SHA,
      "f1_report_sha256":EXPECTED_F1_SHA,
      "replay_report_sha256":EXPECTED_REPLAY_SHA,
      "authorization_token":AUTH_TOKEN,
      "governance":{"blender_processing_performed":False,"dino_scoring_performed":False,
                    "xfeat_scoring_performed":False,"review_labels_accessed":False,
                    "gt_utility_metrics_accessed":False,"threshold_selection_performed":False,
                    "holdout_accessed":False}
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d1_resume95_authorization.json"))
    ap.add_argument("--contract",default=str(root/"contracts/r2_10_d1_reconstruction_execution.json"))
    ap.add_argument("--preflight",default=str(root/"r2_10_d1_preflight_result.json"))
    ap.add_argument("--partial",default=str(root/"r2_10_d1_reconstruction_result.json"))
    ap.add_argument("--f1-report",default=str(root/"r2_10_d1_f1_failure_forensics.json"))
    ap.add_argument("--replay-report",default=str(root/"r2_10_d1_f1_replay_result.json"))
    ap.add_argument("--manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--historical-package-root",default=r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--models-root",default=r"D:\I2A\r1\models")
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d1_reconstruction")
    ap.add_argument("--replay-output-root",default=r"D:\I2A\r2_10_d1_f1_retry")
    ap.add_argument("--out",default=str(root/"r2_10_d1_resume95_result.json"))
    a=ap.parse_args()

    authp=Path(a.authorization).resolve(); contractp=Path(a.contract).resolve()
    preflight=Path(a.preflight).resolve(); partial=Path(a.partial).resolve()
    f1=Path(a.f1_report).resolve(); replayp=Path(a.replay_report).resolve()
    manifestp=Path(a.manifest).resolve(); hist=Path(a.historical_package_root).resolve()
    runtime=Path(a.runtime_root).resolve(); models=Path(a.models_root).resolve()
    outroot=Path(a.output_root).resolve(); replayroot=Path(a.replay_output_root).resolve()
    out=Path(a.out).resolve(); started=time.time()

    verify_hash(contractp,EXPECTED_CONTRACT_SHA,"contract")
    verify_hash(preflight,EXPECTED_PREFLIGHT_SHA,"preflight")
    verify_hash(partial,EXPECTED_PARTIAL_SHA,"partial aggregate")
    verify_hash(f1,EXPECTED_F1_SHA,"F1 report")
    verify_hash(replayp,EXPECTED_REPLAY_SHA,"replay report")
    verify_hash(manifestp,EXPECTED_MANIFEST_SHA,"fresh manifest")

    auth=read_json(authp)
    require(auth.get("authorized") is True and auth.get("authorization_token")==AUTH_TOKEN,"resume authorization invalid")
    require(auth.get("remaining_case_count")==95,"resume case count authorization mismatch")
    require(auth.get("resolved_case_ids")==RESOLVED_CASES,"resolved-case authorization mismatch")

    contract=read_json(contractp); manifest=read_json(manifestp); partialj=read_json(partial); replay=read_json(replayp)
    require(len(contract["inputs"]["cases"])==100,"contract case count drift")
    expected={c["id"]:(c["input_png"],c["png_sha256"]) for c in contract["inputs"]["cases"]}
    actual={c["id"]:(c["input_png"],c["png_sha256"]) for c in manifest.get("cases",[])}
    require(expected==actual and len(actual)==100,"manifest/contract mismatch")

    partial_rows={x["case_id"]:x for x in partialj.get("cases",[])}
    results=[]
    for cid in RESOLVED_CASES[:4]:
        require(cid in partial_rows and partial_rows[cid].get("status")=="SUCCESS",f"original success missing: {cid}")
        ev=read_json(outroot/cid/"D1_CASE.json")
        require(ev.get("status")=="SUCCESS",f"original D1_CASE not success: {cid}")
        require(ev.get("input_sha256")==expected[cid][1],f"original input drift: {cid}")
        art=Path(ev["artifact_path"])
        require(art.exists() and sha256_file(art)==ev.get("artifact_sha256"),f"original artifact drift: {cid}")
        require(ev.get("artifact_sha256")==partial_rows[cid].get("artifact_sha256"),f"partial artifact mismatch: {cid}")
        results.append({"case_id":cid,"status":"ORIGINAL_SUCCESS","artifact_path":str(art),"artifact_sha256":ev["artifact_sha256"]})

    firstfail=read_json(outroot/REPLAY_CASE/"D1_CASE.json")
    require(firstfail.get("status")=="FAILED" and firstfail.get("attempt_count")==1,"attempt-1 failure evidence drift")
    require(replay.get("status")=="SUCCESS" and replay.get("case_id")==REPLAY_CASE and replay.get("attempt_number")==2,"replay success evidence invalid")
    require(replay.get("input_sha256")==expected[REPLAY_CASE][1],"replay input drift")
    require(replay.get("artifact_sha256")==EXPECTED_REPLAY_ARTIFACT_SHA,"replay artifact identity mismatch")
    replay_art=Path(replay["artifact_path"])
    require(replay_art.exists() and replay_art.is_relative_to(replayroot),"replay artifact path outside replay root")
    verify_hash(replay_art,EXPECTED_REPLAY_ARTIFACT_SHA,"replay artifact")
    results.append({"case_id":REPLAY_CASE,"status":"REPLAY_RESOLVED_SUCCESS","attempt_number":2,
                    "artifact_path":str(replay_art),"artifact_sha256":EXPECTED_REPLAY_ARTIFACT_SHA})

    remaining=[c for c in contract["inputs"]["cases"] if c["id"] not in RESOLVED_CASES]
    require(len(remaining)==95,"remaining case count is not 95")

    for c in contract["inputs"]["cases"]:
        inp=manifestp.parent/c["input_png"]
        verify_hash(inp,c["png_sha256"],f"input {c['id']}")

    verify_hash(hist/"r2/scripts/run_real_staging.py",EXPECTED_HIST_RUNNER_SHA,"historical runner")
    verify_hash(hist/"src/image2asset/models.py",EXPECTED_HIST_MODELS_SHA,"historical adapter")
    verify_hash(hist/"r1/workers/triposr_worker.py",EXPECTED_WORKER_SHA,"historical worker")
    verify_hash(runtime/"TripoSR/run.py",EXPECTED_RUNTIME_RUN_SHA,"TripoSR run.py")
    verify_hash(models/"triposr-model/model.ckpt",EXPECTED_CKPT_SHA,"checkpoint")
    head=subprocess.run(["git","-C",str(runtime/"TripoSR"),"rev-parse","HEAD"],capture_output=True,text=True,check=True,timeout=10).stdout.strip().lower()
    require(head==EXPECTED_TRIPOSR_COMMIT,"TripoSR HEAD drift")
    marker=normalize_marker((runtime/"TRIPOSR_COMMIT.txt").read_text(encoding="utf-8",errors="replace"))
    require(marker==EXPECTED_TRIPOSR_COMMIT,"TripoSR marker drift")
    worker_python=runtime/"venv/Scripts/python.exe"; require(worker_python.exists(),"worker python missing")
    probe=runtime_probe(worker_python)
    free=shutil.disk_usage(outroot).free
    require(free>=int(contract["execution"]["free_disk_floor_bytes"]),f"disk below frozen floor: {free}")

    configure_env(runtime,models)
    src=hist/"src"
    if str(src) not in sys.path: sys.path.insert(0,str(src))
    hp=hist/"r2/scripts/run_real_staging.py"
    spec=importlib.util.spec_from_file_location("i2a_r2_0_4_resume95",hp)
    require(spec is not None and spec.loader is not None,"cannot load historical runner")
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    recon=mod.ProcessReconstructionAdapter([str(worker_python.resolve()),str((hist/"r1/workers/triposr_worker.py").resolve())],timeout_s=1200)
    reg=mod.registry(EXPECTED_CKPT_SHA)

    for n,c in enumerate(remaining,6):
        cid=c["id"]; inp=(manifestp.parent/c["input_png"]).resolve()
        case_root=outroot/cid; rd=case_root/"reconstruction"; evp=case_root/"D1_RESUME_CASE.json"
        case_root.mkdir(parents=True,exist_ok=True)

        if valid_resume(evp,c["png_sha256"]):
            ev=read_json(evp)
            results.append({"case_id":cid,"status":"RESUMED_SUCCESS","artifact_path":ev["artifact_path"],"artifact_sha256":ev["artifact_sha256"]})
            print(f"[{n:03d}/100] RESUME {cid} {ev['artifact_sha256'][:12]}",flush=True)
            continue
        if evp.exists():
            prior=read_json(evp)
            if prior.get("status")=="FAILED":
                raise RuntimeError(f"prior failed resume evidence exists for {cid}; retry is not authorized")

        print(f"[{n:03d}/100] RUN {cid}",flush=True)
        t0=time.time()
        try:
            rr=recon.reconstruct({"normalized_path":str(inp),"normalized_uri":f"ycb://{cid}","input_sha256":c["png_sha256"]},reg,rd)
            art=Path(rr.artifact_path).resolve(); require(art.exists(),f"artifact missing: {cid}")
            ah=sha256_file(art)
            rj=read_json(rd/"result.json") if (rd/"result.json").exists() else {}
            ev={"stage":STAGE,"case_id":cid,"status":"SUCCESS","input_sha256":c["png_sha256"],
                "authorization_token":AUTH_TOKEN,"contract_sha256":EXPECTED_CONTRACT_SHA,
                "preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,"artifact_path":str(art),
                "artifact_sha256":ah,"artifact_bytes":art.stat().st_size,"pre_resume_runtime_probe":probe,
                "worker_result_runtime":rj.get("runtime",{}),"elapsed_s":time.time()-t0,
                "governance":{"blender":False,"scoring":False,"review_labels":False,"gt_utility":False,"holdout_accessed":False}}
            evp.write_text(json.dumps(ev,indent=2)+"\n",encoding="utf-8")
            results.append({"case_id":cid,"status":"SUCCESS","artifact_path":str(art),"artifact_sha256":ah})
            print(f"[{n:03d}/100] PASS {cid} {ah[:12]}",flush=True)
        except Exception as e:
            ev={"stage":STAGE,"case_id":cid,"status":"FAILED","input_sha256":c["png_sha256"],
                "authorization_token":AUTH_TOKEN,"contract_sha256":EXPECTED_CONTRACT_SHA,
                "preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,"error_type":type(e).__name__,
                "error":str(e),"traceback":traceback.format_exc(),"elapsed_s":time.time()-t0,
                "governance":{"blender":False,"scoring":False,"review_labels":False,"gt_utility":False,"holdout_accessed":False}}
            evp.write_text(json.dumps(ev,indent=2)+"\n",encoding="utf-8")
            results.append({"case_id":cid,"status":"FAILED","error":str(e)})
            write_aggregate(out,results,started,"D1_RESUME95_STOPPED_ON_FIRST_FAILURE")
            print(f"[{n:03d}/100] FAIL {cid}: {e}",flush=True)
            return 3

    write_aggregate(out,results,started,"D1_RECONSTRUCTION_COMPLETE_100_OF_100")
    print(json.dumps({"stage":STAGE,"verdict":"D1_RECONSTRUCTION_COMPLETE_100_OF_100",
                      "success_count":100,"report":str(out),"report_sha256":sha256_file(out)},indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
