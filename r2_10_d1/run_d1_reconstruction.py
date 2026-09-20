from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, sys, time, traceback
from pathlib import Path

STAGE="R2.10-D1-EXECUTION"
EXPECTED_CONTRACT_SHA="256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d"
EXPECTED_PREFLIGHT_SHA="be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e"
EXPECTED_PREFLIGHT_VERDICT="D1_PREFLIGHT_PASS"
EXPECTED_AUTH_TOKEN="R2.10-D1-AUTH-be8c7ed1-256d55c1-100"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_TRIPOSR_COMMIT="4feebafc0d09fb7006deec09d25a978b03e793de"
EXPECTED_CKPT_SHA="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"
EXPECTED_HIST_RUNNER_SHA="c95fb2ab87ce24505d4512e3ec9029d1acef6ec9e5a078e65a1b20695e0f2bb4"
EXPECTED_HIST_MODELS_SHA="a0b29f7afd0ac552877eebaba9104a29f4a0514b1ffc4d8eccbb31f5fbb9657d"
EXPECTED_WORKER_SHA="6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810"
EXPECTED_RUNTIME_RUN_SHA="9ed62b3e863bd1479282348407f4185f6d77a464abf8bf6883a6663e21298abe"

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def require(cond:bool,msg:str):
    if not cond: raise RuntimeError(msg)

def normalize_marker(s:str)->str:
    return s.lstrip("\ufeff").strip().lower()

def verify_hash(path:Path, expected:str, label:str):
    require(path.exists(),f"{label} missing: {path}")
    got=sha256_file(path)
    require(got==expected,f"{label} SHA mismatch: {got} != {expected}")

def verify_pre_execution(root:Path, contract_path:Path, auth_path:Path, preflight_path:Path,
                         manifest_path:Path, hist:Path, runtime:Path, models:Path, outroot:Path)->tuple[dict,dict]:
    verify_hash(contract_path,EXPECTED_CONTRACT_SHA,"D1 contract")
    verify_hash(preflight_path,EXPECTED_PREFLIGHT_SHA,"D1 preflight report")
    verify_hash(manifest_path,EXPECTED_MANIFEST_SHA,"fresh manifest")

    contract=read_json(contract_path)
    auth=read_json(auth_path)
    preflight=read_json(preflight_path)
    manifest=read_json(manifest_path)

    require(preflight.get("verdict")==EXPECTED_PREFLIGHT_VERDICT,"preflight verdict is not PASS")
    require(auth.get("authorized") is True,"authorization is not true")
    require(auth.get("authorization_token")==EXPECTED_AUTH_TOKEN,"authorization token mismatch")
    require(auth.get("contract_sha256")==EXPECTED_CONTRACT_SHA,"authorization contract SHA mismatch")
    require(auth.get("preflight_report_sha256")==EXPECTED_PREFLIGHT_SHA,"authorization preflight SHA mismatch")
    require(auth.get("case_count")==100,"authorization case count mismatch")
    require(auth.get("holdout100")=="SEALED","authorization holdout state mismatch")

    expected={c["id"]:(c["input_png"],c["png_sha256"]) for c in contract["inputs"]["cases"]}
    actual={c["id"]:(c["input_png"],c["png_sha256"]) for c in manifest.get("cases",[])}
    require(len(expected)==100 and len(actual)==100 and expected==actual,"exact 100-case input contract mismatch")
    for c in contract["inputs"]["cases"]:
        p=manifest_path.parent/c["input_png"]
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
    require(probe["name"]=="Intel(R) Arc(TM) 140V GPU (16GB)","XPU device identity drift")

    outroot.mkdir(parents=True,exist_ok=True)
    free=shutil.disk_usage(outroot).free
    require(free>=int(contract["execution"]["free_disk_floor_bytes"]),
            f"free disk below frozen floor: {free}")

    return contract,manifest

def load_historical_execution(hist:Path):
    src=hist/"src"
    if str(src) not in sys.path: sys.path.insert(0,str(src))
    p=hist/"r2/scripts/run_real_staging.py"
    spec=importlib.util.spec_from_file_location("i2a_r2_0_4_execution",p)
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
    return case_root/"D1_CASE.json"

def valid_resume(ev_path:Path,input_sha:str)->bool:
    if not ev_path.exists(): return False
    try:
        e=read_json(ev_path)
        if e.get("status")!="SUCCESS": return False
        if e.get("input_sha256")!=input_sha: return False
        if e.get("contract_sha256")!=EXPECTED_CONTRACT_SHA: return False
        if e.get("preflight_report_sha256")!=EXPECTED_PREFLIGHT_SHA: return False
        if e.get("authorization_token")!=EXPECTED_AUTH_TOKEN: return False
        art=Path(e["artifact_path"])
        if not art.exists(): return False
        return sha256_file(art)==e.get("artifact_sha256")
    except Exception:
        return False

def write_aggregate(out:Path,cases:list[dict],started:float,verdict:str):
    success=sum(1 for x in cases if x["status"] in {"SUCCESS","RESUMED_SUCCESS"})
    failed=sum(1 for x in cases if x["status"]=="FAILED")
    report={
      "stage":STAGE,"status":"COMPLETE" if failed==0 and success==100 else "PARTIAL",
      "verdict":verdict,"case_count_expected":100,"success_count":success,"failed_count":failed,
      "cases":cases,"elapsed_s":time.time()-started,
      "contract_sha256":EXPECTED_CONTRACT_SHA,"preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,
      "authorization_token":EXPECTED_AUTH_TOKEN,
      "governance":{"blender_processing_performed":False,"dino_scoring_performed":False,
                    "xfeat_scoring_performed":False,"review_labels_accessed":False,
                    "gt_utility_metrics_accessed":False,"threshold_selection_performed":False,
                    "holdout_accessed":False}
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--contract",default=str(root/"contracts/r2_10_d1_reconstruction_execution.json"))
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d1_execution_authorization.json"))
    ap.add_argument("--preflight",default=str(root/"r2_10_d1_preflight_result.json"))
    ap.add_argument("--manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--historical-package-root",default=r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--models-root",default=r"D:\I2A\r1\models")
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d1_reconstruction")
    ap.add_argument("--out",default=str(root/"r2_10_d1_reconstruction_result.json"))
    a=ap.parse_args()

    contract_path=Path(a.contract).resolve(); auth_path=Path(a.authorization).resolve()
    preflight_path=Path(a.preflight).resolve(); manifest_path=Path(a.manifest).resolve()
    hist=Path(a.historical_package_root).resolve(); runtime=Path(a.runtime_root).resolve()
    models=Path(a.models_root).resolve(); outroot=Path(a.output_root).resolve()
    aggregate=Path(a.out).resolve()
    started=time.time()

    contract,manifest=verify_pre_execution(root,contract_path,auth_path,preflight_path,
                                           manifest_path,hist,runtime,models,outroot)
    configure_exact_env(runtime,models)
    histmod=load_historical_execution(hist)
    worker_python=runtime/"venv/Scripts/python.exe"
    worker=hist/"r1/workers/triposr_worker.py"
    recon=histmod.ProcessReconstructionAdapter([str(worker_python.resolve()),str(worker.resolve())],timeout_s=1200)
    reg=histmod.registry(EXPECTED_CKPT_SHA)

    manifest_by_id={c["id"]:c for c in manifest["cases"]}
    case_results=[]
    for index,frozen in enumerate(contract["inputs"]["cases"],1):
        cid=frozen["id"]; c=manifest_by_id[cid]
        inp=manifest_path.parent/c["input_png"]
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

        prior_attempt=0
        if evp.exists():
            try: prior_attempt=int(read_json(evp).get("attempt_count",0))
            except Exception: prior_attempt=0
        attempt=prior_attempt+1
        print(f"[{index:03d}/100] RUN {cid} attempt={attempt}",flush=True)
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
              "stage":STAGE,"case_id":cid,"status":"SUCCESS","attempt_count":attempt,
              "input_png":str(inp.resolve()),"input_sha256":input_sha,
              "contract_sha256":EXPECTED_CONTRACT_SHA,"preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,
              "authorization_token":EXPECTED_AUTH_TOKEN,
              "artifact_path":str(art),"artifact_sha256":artifact_sha,"artifact_bytes":art.stat().st_size,
              "adapter_runtime_ms":getattr(rr,"runtime_ms",None),"worker_seed":getattr(rr,"seed",None),
              "worker_warnings":list(getattr(rr,"warnings",[]) or []),
              "worker_result_runtime":result_json.get("runtime",{}),
              "worker_result_provenance":result_json.get("provenance",{}),
              "elapsed_s":time.time()-t0,
              "governance":{"blender_processing_performed":False,"scoring_performed":False,
                            "review_labels_accessed":False,"gt_utility_metrics_accessed":False,
                            "holdout_accessed":False}
            }
            evp.write_text(json.dumps(ev,indent=2)+"\n",encoding="utf-8")
            case_results.append({"case_id":cid,"status":"SUCCESS","artifact_sha256":artifact_sha})
            print(f"[{index:03d}/100] PASS {cid} {artifact_sha[:12]}",flush=True)
        except Exception as e:
            ev={
              "stage":STAGE,"case_id":cid,"status":"FAILED","attempt_count":attempt,
              "input_png":str(inp.resolve()),"input_sha256":input_sha,
              "contract_sha256":EXPECTED_CONTRACT_SHA,"preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,
              "authorization_token":EXPECTED_AUTH_TOKEN,
              "error_type":type(e).__name__,"error":str(e),"traceback":traceback.format_exc(),
              "elapsed_s":time.time()-t0,
              "governance":{"blender_processing_performed":False,"scoring_performed":False,
                            "review_labels_accessed":False,"gt_utility_metrics_accessed":False,
                            "holdout_accessed":False}
            }
            evp.write_text(json.dumps(ev,indent=2)+"\n",encoding="utf-8")
            case_results.append({"case_id":cid,"status":"FAILED","error":str(e)})
            write_aggregate(aggregate,case_results,started,"D1_RECONSTRUCTION_STOPPED_ON_FIRST_FAILURE")
            print(f"[{index:03d}/100] FAIL {cid}: {e}",flush=True)
            return 3

    write_aggregate(aggregate,case_results,started,"D1_RECONSTRUCTION_COMPLETE_100_OF_100")
    print(json.dumps({"stage":STAGE,"verdict":"D1_RECONSTRUCTION_COMPLETE_100_OF_100",
                      "success_count":100,"report":str(aggregate)},indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
