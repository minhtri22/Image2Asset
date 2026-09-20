from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, subprocess, sys, time, traceback
from pathlib import Path

STAGE="R2.10-D1-F1-REPLAY"
CASE_ID="022_windex_bottle__v08"
EXPECTED_INPUT_SHA="19b9256238ecb9355cb974b0e1ce0d4f7cfa382346d53c59195c26db602520a6"
EXPECTED_CONTRACT_SHA="256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d"
EXPECTED_PREFLIGHT_SHA="be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e"
EXPECTED_F1_REPORT_SHA="38b1600bca022d427f5eb3e9ccba06dc09a83bc908c98c746fab887fbce2a7df"
EXPECTED_PARTIAL_SHA="54a65c66db5fd9720d8ac20b6946e44838c3537ce430850fed7a54bd7dd97a6b"
EXPECTED_AUTH_TOKEN="R2.10-D1-F1-REPLAY-v08-ATTEMPT2"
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

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d1_f1_replay_authorization.json"))
    ap.add_argument("--contract",default=str(root/"contracts/r2_10_d1_reconstruction_execution.json"))
    ap.add_argument("--preflight",default=str(root/"r2_10_d1_preflight_result.json"))
    ap.add_argument("--f1-report",default=str(root/"r2_10_d1_f1_failure_forensics.json"))
    ap.add_argument("--partial",default=str(root/"r2_10_d1_reconstruction_result.json"))
    ap.add_argument("--manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--historical-package-root",default=r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--models-root",default=r"D:\I2A\r1\models")
    ap.add_argument("--original-output-root",default=r"D:\I2A\r2_10_d1_reconstruction")
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d1_f1_retry")
    ap.add_argument("--out",default=str(root/"r2_10_d1_f1_replay_result.json"))
    a=ap.parse_args()

    auth_path=Path(a.authorization).resolve()
    contract_path=Path(a.contract).resolve()
    preflight=Path(a.preflight).resolve()
    f1=Path(a.f1_report).resolve()
    partial=Path(a.partial).resolve()
    manifest=Path(a.manifest).resolve()
    hist=Path(a.historical_package_root).resolve()
    runtime=Path(a.runtime_root).resolve()
    models=Path(a.models_root).resolve()
    original=Path(a.original_output_root).resolve()
    outroot=Path(a.output_root).resolve()
    out=Path(a.out).resolve()

    verify_hash(contract_path,EXPECTED_CONTRACT_SHA,"contract")
    verify_hash(preflight,EXPECTED_PREFLIGHT_SHA,"preflight")
    verify_hash(f1,EXPECTED_F1_REPORT_SHA,"F1 report")
    verify_hash(partial,EXPECTED_PARTIAL_SHA,"partial aggregate")
    auth=read_json(auth_path)
    require(auth.get("authorized") is True,"replay authorization false")
    require(auth.get("authorization_token")==EXPECTED_AUTH_TOKEN,"replay token mismatch")
    require(auth.get("failed_case_id")==CASE_ID and auth.get("allowed_attempt_number")==2,"replay scope mismatch")
    require(auth.get("max_replay_runs")==1 and auth.get("other_cases_authorized") is False,"replay breadth mismatch")

    first=read_json(original/CASE_ID/"D1_CASE.json")
    require(first.get("status")=="FAILED" and first.get("attempt_count")==1,"attempt-1 evidence mismatch")
    require(first.get("input_sha256")==EXPECTED_INPUT_SHA,"attempt-1 input mismatch")

    mj=read_json(manifest)
    mc=next((x for x in mj.get("cases",[]) if x.get("id")==CASE_ID),None)
    require(mc is not None,"case missing from manifest")
    inp=(manifest.parent/mc["input_png"]).resolve()
    verify_hash(inp,EXPECTED_INPUT_SHA,"replay input")

    verify_hash(hist/"r2/scripts/run_real_staging.py",EXPECTED_HIST_RUNNER_SHA,"historical runner")
    verify_hash(hist/"src/image2asset/models.py",EXPECTED_HIST_MODELS_SHA,"historical adapter")
    verify_hash(hist/"r1/workers/triposr_worker.py",EXPECTED_WORKER_SHA,"historical worker")
    verify_hash(runtime/"TripoSR/run.py",EXPECTED_RUNTIME_RUN_SHA,"preserved TripoSR run.py")
    verify_hash(models/"triposr-model/model.ckpt",EXPECTED_CKPT_SHA,"checkpoint")
    worker_python=runtime/"venv/Scripts/python.exe"
    require(worker_python.exists(),"worker python missing")
    probe_code=("import json,platform,torch;"
                "x=bool(hasattr(torch,'xpu') and torch.xpu.is_available());"
                "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,"
                "'xpu_available':x,'xpu_count':torch.xpu.device_count() if x else 0,"
                "'xpu_name':torch.xpu.get_device_name(0) if x else None}))")
    probe=json.loads(subprocess.run([str(worker_python),"-c",probe_code],capture_output=True,text=True,
                                    check=True,timeout=60).stdout.strip())
    require(probe.get("python")=="3.12.10","Python runtime drift")
    require(str(probe.get("torch","")).startswith("2.13.0"),"Torch runtime drift")
    require(probe.get("xpu_available") is True and probe.get("xpu_count",0)>=1,"XPU unavailable")
    require(probe.get("xpu_name")=="Intel(R) Arc(TM) 140V GPU (16GB)","XPU identity drift")
    head=subprocess.run(["git","-C",str(runtime/"TripoSR"),"rev-parse","HEAD"],
                        capture_output=True,text=True,check=True,timeout=10).stdout.strip().lower()
    require(head==EXPECTED_TRIPOSR_COMMIT,"TripoSR HEAD drift")
    marker=normalize_marker((runtime/"TRIPOSR_COMMIT.txt").read_text(encoding="utf-8",errors="replace"))
    require(marker==EXPECTED_TRIPOSR_COMMIT,"TripoSR marker drift")

    replay_case=outroot/CASE_ID
    replay_ev=replay_case/"D1_F1_REPLAY.json"
    require(not replay_ev.exists(),"replay evidence already exists; one-replay budget consumed")
    if replay_case.exists():
        residual=[p for p in replay_case.rglob("*") if p.is_file()]
        require(not residual,"replay output root contains files before authorized replay")

    configure_env(runtime,models)
    src=hist/"src"
    if str(src) not in sys.path: sys.path.insert(0,str(src))
    hp=hist/"r2/scripts/run_real_staging.py"
    spec=importlib.util.spec_from_file_location("i2a_r2_0_4_replay",hp)
    require(spec is not None and spec.loader is not None,"cannot load historical runner")
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    worker=hist/"r1/workers/triposr_worker.py"
    recon=mod.ProcessReconstructionAdapter([str(worker_python.resolve()),str(worker.resolve())],timeout_s=1200)
    reg=mod.registry(EXPECTED_CKPT_SHA)

    rd=replay_case/"reconstruction"
    replay_case.mkdir(parents=True,exist_ok=True)
    t0=time.time()
    status="FAILED"; error=None; art=None; artifact_sha=None; result_json={}
    try:
        rr=recon.reconstruct({
          "normalized_path":str(inp),
          "normalized_uri":f"ycb://{CASE_ID}",
          "input_sha256":EXPECTED_INPUT_SHA
        },reg,rd)
        art=Path(rr.artifact_path).resolve()
        require(art.exists(),"replay artifact missing")
        artifact_sha=sha256_file(art)
        if (rd/"result.json").exists(): result_json=read_json(rd/"result.json")
        status="SUCCESS"
    except Exception as e:
        error={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}

    report={
      "stage":STAGE,"status":status,"case_id":CASE_ID,"attempt_number":2,
      "authorization_token":EXPECTED_AUTH_TOKEN,
      "contract_sha256":EXPECTED_CONTRACT_SHA,
      "preflight_report_sha256":EXPECTED_PREFLIGHT_SHA,
      "f1_report_sha256":EXPECTED_F1_REPORT_SHA,
      "input_sha256":EXPECTED_INPUT_SHA,
      "artifact_path":str(art) if art else None,
      "artifact_sha256":artifact_sha,
      "artifact_bytes":art.stat().st_size if art else None,
      "pre_replay_runtime_probe":probe,
      "worker_result_runtime":result_json.get("runtime",{}),
      "error":error,"elapsed_s":time.time()-t0,
      "interpretation":"REPLAY_RESOLVED_RUNTIME_EVENT_CANDIDATE" if status=="SUCCESS" else "REPEATABLE_FAILURE_CANDIDATE",
      "governance":{"other_cases_executed":False,"automatic_retry":False,"blender":False,"scoring":False,
                    "review_labels":False,"gt_utility":False,"threshold_selection":False,"holdout_accessed":False},
      "full_resume_authorized":False
    }
    replay_ev.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"status":status,"case_id":CASE_ID,
                      "report":str(out),"report_sha256":sha256_file(out),
                      "artifact_sha256":artifact_sha,
                      "full_resume_authorized":False},indent=2))
    return 0 if status=="SUCCESS" else 3

if __name__=="__main__":
    raise SystemExit(main())
