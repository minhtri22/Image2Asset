from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, sys, time, traceback
from pathlib import Path

STAGE="R2.10-D3-A3-M2-EXECUTION"
EXPECTED_AUTH_TOKEN="R2.10-D3-A3-M2-E-5c89c79e"
EXPECTED_PREFLIGHT_SHA="5c89c79e71e86423019eabfcfc135fba69e79bd791e949e8e780ab893337ab77"
EXPECTED_M2_CONTRACT_GIT_BLOB="1a3c49749e6339629df3d892bbae1009f73ad19e"
EXPECTED_INVENTORY_SHA="69fccdec1f8d3864c40907d0d61d09730543936df4ffd168e85762270eb154ff"
EXPECTED_TRIPOSR_COMMIT="4feebafc0d09fb7006deec09d25a978b03e793de"
EXPECTED_CKPT_SHA="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"
EXPECTED_HIST_RUNNER_SHA="c95fb2ab87ce24505d4512e3ec9029d1acef6ec9e5a078e65a1b20695e0f2bb4"
EXPECTED_HIST_MODELS_SHA="a0b29f7afd0ac552877eebaba9104a29f4a0514b1ffc4d8eccbb31f5fbb9657d"
EXPECTED_WORKER_SHA="6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810"
EXPECTED_RUNTIME_RUN_SHA="9ed62b3e863bd1479282348407f4185f6d77a464abf8bf6883a6663e21298abe"
EXPECTED_DEVICE="Intel(R) Arc(TM) 140V GPU (16GB)"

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

def normalize_marker(s:str)->str:
    return s.lstrip("\ufeff").strip().lower()

def verify_hash(path:Path, expected:str, label:str):
    require(path.exists(),f"{label} missing: {path}")
    got=sha256_file(path)
    require(got==expected,f"{label} SHA mismatch: {got} != {expected}")

def verify_pre_execution(contract_path:Path, auth_path:Path, preflight_path:Path, inventory_path:Path,
                         m1_root:Path, hist:Path, runtime:Path, models:Path, outroot:Path)->tuple[dict,dict]:
    verify_hash(preflight_path,EXPECTED_PREFLIGHT_SHA,"M2 preflight")
    contract=read_json(contract_path)
    auth=read_json(auth_path)
    preflight=read_json(preflight_path)
    inventory=read_json(inventory_path)

    require(contract.get("stage")=="R2.10-D3-A3-M2","M2 contract stage mismatch")
    require(contract.get("inputs",{}).get("case_count")==100,"M2 contract case count mismatch")
    require(preflight.get("verdict")=="D3_A3_M2_ZERO_RECONSTRUCTION_PREFLIGHT_PASS","M2 preflight is not PASS")
    require(preflight.get("checks_passed")==13 and preflight.get("checks_failed")==0,"M2 preflight check count mismatch")
    require(preflight.get("reconstruction_performed") is False,"M2 preflight reports reconstruction")

    require(auth.get("status")=="AUTHORIZED_RECONSTRUCTION_ONLY","M2 execution authorization status mismatch")
    require(auth.get("authorized") is True,"M2 execution authorization is not true")
    require(auth.get("authorization_token")==EXPECTED_AUTH_TOKEN,"M2 execution authorization token mismatch")
    require(auth.get("reconstruction_authorized") is True,"reconstruction not authorized")
    require(auth.get("rendering_authorized") is False,"rendering unexpectedly authorized")
    require(auth.get("scoring_authorized") is False,"scoring unexpectedly authorized")
    require(auth.get("review_authorized") is False,"review unexpectedly authorized")
    require(auth.get("holdout100")=="SEALED","holdout state mismatch")

    inv_map={c["id"]:(c["png_relative_path"],c["png_sha256"]) for c in inventory.get("cases",[])}
    con_map={c["id"]:(c["input_png"],c["png_sha256"]) for c in contract["inputs"]["cases"]}
    require(len(inv_map)==100 and len(con_map)==100 and inv_map==con_map,"exact100 input contract/inventory mismatch")
    for c in contract["inputs"]["cases"]:
        p=m1_root/c["input_png"]
        verify_hash(p,c["png_sha256"],f"input {c['id']}")

    verify_hash(hist/"r2/scripts/run_real_staging.py",EXPECTED_HIST_RUNNER_SHA,"historical R2 runner")
    verify_hash(hist/"src/image2asset/models.py",EXPECTED_HIST_MODELS_SHA,"historical reconstruction adapter")
    verify_hash(hist/"r1/workers/triposr_worker.py",EXPECTED_WORKER_SHA,"historical TripoSR worker")
    verify_hash(runtime/"TripoSR/run.py",EXPECTED_RUNTIME_RUN_SHA,"preserved TripoSR run.py")
    verify_hash(models/"triposr-model/model.ckpt",EXPECTED_CKPT_SHA,"TripoSR checkpoint")

    head=subprocess.run(["git","-C",str(runtime/"TripoSR"),"rev-parse","HEAD"],
                        capture_output=True,text=True,check=True,timeout=10).stdout.strip().lower()
    require(head==EXPECTED_TRIPOSR_COMMIT,f"TripoSR HEAD mismatch: {head}")
    marker=normalize_marker((runtime/"TRIPOSR_COMMIT.txt").read_text(encoding="utf-8",errors="replace"))
    require(marker==EXPECTED_TRIPOSR_COMMIT,f"TripoSR marker mismatch: {marker}")

    py=runtime/"venv/Scripts/python.exe"
    require(py.exists(),f"worker python missing: {py}")
    probe_code=("import json,platform,torch;"
                "x=bool(hasattr(torch,'xpu') and torch.xpu.is_available());"
                "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,"
                "'xpu':x,'count':torch.xpu.device_count() if x else 0,"
                "'name':torch.xpu.get_device_name(0) if x else None}))")
    probe=json.loads(subprocess.run([str(py),"-c",probe_code],capture_output=True,text=True,
                                    check=True,timeout=60).stdout.strip())
    require(probe["python"]=="3.12.10","Python runtime drift")
    require(str(probe["torch"]).startswith("2.13.0"),"Torch runtime drift")
    require(probe["xpu"] is True and probe["count"]>=1,"XPU unavailable")
    require(probe["name"]==EXPECTED_DEVICE,"XPU device identity drift")

    outroot.mkdir(parents=True,exist_ok=True)
    free=shutil.disk_usage(outroot).free
    require(free>=10737418240,f"free disk below frozen floor: {free}")

    return contract,inventory

def load_historical_execution(hist:Path):
    src=hist/"src"
    if str(src) not in sys.path:
        sys.path.insert(0,str(src))
    p=hist/"r2/scripts/run_real_staging.py"
    spec=importlib.util.spec_from_file_location("i2a_r2_0_4_execution_m2",p)
    require(spec is not None and spec.loader is not None,"cannot load historical R2 runner")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    require(hasattr(mod,"ProcessReconstructionAdapter"),"historical adapter symbol missing")
    require(hasattr(mod,"registry"),"historical registry function missing")
    return mod

def configure_exact_env(runtime:Path,models:Path):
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

def evidence_path(case_root:Path)->Path:
    return case_root/"M2_CASE.json"

def valid_resume(ev_path:Path,input_sha:str)->bool:
    if not ev_path.exists():
        return False
    try:
        e=read_json(ev_path)
        if e.get("status")!="SUCCESS":
            return False
        if e.get("input_sha256")!=input_sha:
            return False
        if e.get("authorization_token")!=EXPECTED_AUTH_TOKEN:
            return False
        if e.get("m2_contract_git_blob")!=EXPECTED_M2_CONTRACT_GIT_BLOB:
            return False
        art=Path(e["artifact_path"])
        if not art.exists():
            return False
        return sha256_file(art)==e.get("artifact_sha256")
    except Exception:
        return False

def write_aggregate(out:Path,cases:list[dict],started:float,verdict:str):
    success=sum(1 for x in cases if x["status"] in {"SUCCESS","RESUMED_SUCCESS"})
    failed=sum(1 for x in cases if x["status"]=="FAILED")
    report={
      "stage":STAGE,
      "status":"COMPLETE" if failed==0 and success==100 else "PARTIAL",
      "verdict":verdict,
      "case_count_expected":100,
      "success_count":success,
      "failed_count":failed,
      "cases":cases,
      "elapsed_s":time.time()-started,
      "preflight_sha256":EXPECTED_PREFLIGHT_SHA,
      "m2_contract_git_blob":EXPECTED_M2_CONTRACT_GIT_BLOB,
      "authorization_token":EXPECTED_AUTH_TOKEN,
      "governance":{
        "blender_processing_performed":False,
        "rendering_performed":False,
        "dino_scoring_performed":False,
        "xfeat_scoring_performed":False,
        "review_labels_accessed":False,
        "gt_utility_metrics_accessed":False,
        "threshold_selection_performed":False,
        "holdout_accessed":False
      }
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--contract",required=True)
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--preflight",required=True)
    ap.add_argument("--inventory",required=True)
    ap.add_argument("--m1-root",default=r"D:\I2A\r2_10_d3_a3_m1")
    ap.add_argument("--historical-package-root",default=r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--models-root",default=r"D:\I2A\r1\models")
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction")
    ap.add_argument("--out",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_result.json")
    a=ap.parse_args()

    contract_path=Path(a.contract).resolve()
    auth_path=Path(a.authorization).resolve()
    preflight_path=Path(a.preflight).resolve()
    inventory_path=Path(a.inventory).resolve()
    m1_root=Path(a.m1_root).resolve()
    hist=Path(a.historical_package_root).resolve()
    runtime=Path(a.runtime_root).resolve()
    models=Path(a.models_root).resolve()
    outroot=Path(a.output_root).resolve()
    aggregate=Path(a.out).resolve()
    started=time.time()

    contract,inventory=verify_pre_execution(contract_path,auth_path,preflight_path,inventory_path,
                                            m1_root,hist,runtime,models,outroot)
    configure_exact_env(runtime,models)
    histmod=load_historical_execution(hist)
    worker_python=runtime/"venv/Scripts/python.exe"
    worker=hist/"r1/workers/triposr_worker.py"
    recon=histmod.ProcessReconstructionAdapter([str(worker_python.resolve()),str(worker.resolve())],timeout_s=1200)
    reg=histmod.registry(EXPECTED_CKPT_SHA)

    inv_by_id={c["id"]:c for c in inventory["cases"]}
    case_results=[]
    for index,frozen in enumerate(contract["inputs"]["cases"],1):
        cid=frozen["id"]
        inv=inv_by_id[cid]
        inp=m1_root/inv["png_relative_path"]
        input_sha=sha256_file(inp)
        case_root=outroot/cid
        rd=case_root/"reconstruction"
        evp=evidence_path(case_root)
        case_root.mkdir(parents=True,exist_ok=True)

        if valid_resume(evp,input_sha):
            old=read_json(evp)
            case_results.append({"case_id":cid,"status":"RESUMED_SUCCESS","artifact_sha256":old["artifact_sha256"]})
            print(f"[{index:03d}/100] RESUME {cid} {old['artifact_sha256'][:12]}",flush=True)
            continue

        if evp.exists():
            old=read_json(evp)
            if old.get("status")=="FAILED":
                raise RuntimeError(f"prior explicit FAILED evidence exists for {cid}; separate retry adjudication required")

        print(f"[{index:03d}/100] RUN {cid} attempt=1",flush=True)
        t0=time.time()
        try:
            rr=recon.reconstruct({
              "normalized_path":str(inp.resolve()),
              "normalized_uri":f"ycb://{cid}",
              "input_sha256":input_sha
            },reg,rd)
            art=Path(rr.artifact_path).resolve()
            require(art.exists(),f"artifact missing after reconstruction: {art}")
            artifact_sha=sha256_file(art)
            result_json=read_json(rd/"result.json") if (rd/"result.json").exists() else {}
            ev={
              "stage":STAGE,
              "case_id":cid,
              "status":"SUCCESS",
              "attempt_count":1,
              "input_png":str(inp.resolve()),
              "input_sha256":input_sha,
              "preflight_sha256":EXPECTED_PREFLIGHT_SHA,
              "m2_contract_git_blob":EXPECTED_M2_CONTRACT_GIT_BLOB,
              "authorization_token":EXPECTED_AUTH_TOKEN,
              "artifact_path":str(art),
              "artifact_sha256":artifact_sha,
              "artifact_bytes":art.stat().st_size,
              "adapter_runtime_ms":getattr(rr,"runtime_ms",None),
              "worker_seed":getattr(rr,"seed",None),
              "worker_warnings":list(getattr(rr,"warnings",[]) or []),
              "worker_result_runtime":result_json.get("runtime",{}),
              "worker_result_provenance":result_json.get("provenance",{}),
              "elapsed_s":time.time()-t0,
              "governance":{
                "blender_processing_performed":False,
                "rendering_performed":False,
                "scoring_performed":False,
                "review_labels_accessed":False,
                "gt_utility_metrics_accessed":False,
                "holdout_accessed":False
              }
            }
            evp.write_text(json.dumps(ev,indent=2)+"\n",encoding="utf-8")
            case_results.append({"case_id":cid,"status":"SUCCESS","artifact_sha256":artifact_sha})
            print(f"[{index:03d}/100] PASS {cid} {artifact_sha[:12]}",flush=True)
        except Exception as e:
            ev={
              "stage":STAGE,
              "case_id":cid,
              "status":"FAILED",
              "attempt_count":1,
              "input_png":str(inp.resolve()),
              "input_sha256":input_sha,
              "preflight_sha256":EXPECTED_PREFLIGHT_SHA,
              "m2_contract_git_blob":EXPECTED_M2_CONTRACT_GIT_BLOB,
              "authorization_token":EXPECTED_AUTH_TOKEN,
              "error_type":type(e).__name__,
              "error":str(e),
              "traceback":traceback.format_exc(),
              "elapsed_s":time.time()-t0,
              "governance":{
                "blender_processing_performed":False,
                "rendering_performed":False,
                "scoring_performed":False,
                "review_labels_accessed":False,
                "gt_utility_metrics_accessed":False,
                "holdout_accessed":False
              }
            }
            evp.write_text(json.dumps(ev,indent=2)+"\n",encoding="utf-8")
            case_results.append({"case_id":cid,"status":"FAILED","error":str(e)})
            write_aggregate(aggregate,case_results,started,"D3_A3_M2_RECONSTRUCTION_STOPPED_ON_FIRST_FAILURE")
            print(f"[{index:03d}/100] FAIL {cid}: {e}",flush=True)
            return 3

    write_aggregate(aggregate,case_results,started,"D3_A3_M2_RECONSTRUCTION_COMPLETE_100_OF_100")
    print(json.dumps({
      "stage":STAGE,
      "verdict":"D3_A3_M2_RECONSTRUCTION_COMPLETE_100_OF_100",
      "success_count":100,
      "failed_count":0,
      "report":str(aggregate),
      "holdout100":"SEALED"
    },indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
