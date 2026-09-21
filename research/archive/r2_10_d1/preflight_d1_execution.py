from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

STAGE="R2.10-D1-PREFLIGHT"
EXPECTED_D01_SHA="8ca5d0cb9762faccd341d8a1ce3c3f6a8e598b64ec794351d1f047ac0a468fcf"
EXPECTED_D01_VERDICT="HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_TRIPOSR_COMMIT="4feebafc0d09fb7006deec09d25a978b03e793de"
EXPECTED_CKPT_SHA="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def normalize_marker(s:str)->str:
    return s.lstrip("\ufeff").strip().lower()

def check_hash(path:Path, expected:str, name:str)->dict:
    if not path.exists():
        return {"check":name,"path":str(path),"status":"MISSING","expected_sha256":expected}
    actual=sha256_file(path)
    return {"check":name,"path":str(path),"status":"PASS" if actual==expected else "HASH_MISMATCH",
            "expected_sha256":expected,"actual_sha256":actual}

def git_head(path:Path)->str|None:
    try:
        q=subprocess.run(["git","-C",str(path),"rev-parse","HEAD"],capture_output=True,text=True,check=True,timeout=10)
        return q.stdout.strip().lower()
    except Exception:
        return None

def runtime_probe(py:Path)->dict:
    code=("import json,platform,torch;"
          "x=bool(hasattr(torch,'xpu') and torch.xpu.is_available());"
          "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,"
          "'xpu_available':x,'xpu_count':torch.xpu.device_count() if x else 0,"
          "'xpu_name':torch.xpu.get_device_name(0) if x else None}))")
    try:
        q=subprocess.run([str(py),"-c",code],capture_output=True,text=True,check=True,timeout=60)
        return {"status":"PASS","data":json.loads(q.stdout.strip())}
    except Exception as e:
        return {"status":"ERROR","error":str(e)}

def fail_status(checks:list[dict])->str:
    changed={"HASH_MISMATCH","CONTENT_MISMATCH","COMMIT_MISMATCH","INPUT_SET_MISMATCH","RUNTIME_MISMATCH"}
    statuses={c.get("status") for c in checks}
    if statuses & changed: return "D1_PREFLIGHT_FAIL_IDENTITY_MISMATCH"
    if statuses - {"PASS"}: return "D1_PREFLIGHT_INCOMPLETE"
    return "D1_PREFLIGHT_PASS"

def main()->int:
    ap=argparse.ArgumentParser()
    root=Path(__file__).resolve().parent.parent
    ap.add_argument("--contract",default=str(root/"contracts/r2_10_d1_reconstruction_execution.json"))
    ap.add_argument("--d0-1-report",default=str(root/"r2_10_d0_1_exact_pipeline_fingerprint.json"))
    ap.add_argument("--manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--historical-package-root",default=r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--models-root",default=r"D:\I2A\r1\models")
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d1_reconstruction")
    ap.add_argument("--out",default=str(root/"r2_10_d1_preflight_result.json"))
    a=ap.parse_args()

    contract_path=Path(a.contract).resolve()
    contract=json.loads(contract_path.read_text(encoding="utf-8"))
    d01=Path(a.d0_1_report).resolve()
    manifest_path=Path(a.manifest).resolve()
    hist=Path(a.historical_package_root).resolve()
    runtime=Path(a.runtime_root).resolve()
    models=Path(a.models_root).resolve()
    outroot=Path(a.output_root).resolve()
    out=Path(a.out).resolve()
    checks=[]

    checks.append(check_hash(d01,EXPECTED_D01_SHA,"canonical_d0_1_report"))
    if d01.exists():
        r=json.loads(d01.read_text(encoding="utf-8"))
        checks.append({"check":"d0_1_verdict","status":"PASS" if r.get("verdict")==EXPECTED_D01_VERDICT else "CONTENT_MISMATCH",
                       "actual":r.get("verdict"),"expected":EXPECTED_D01_VERDICT})
        gov=r.get("governance",{})
        dirty=[k for k,v in gov.items() if v is True]
        checks.append({"check":"d0_1_zero_reconstruction_governance","status":"PASS" if not dirty else "CONTENT_MISMATCH","unexpected_true":dirty})

    checks.append(check_hash(manifest_path,EXPECTED_MANIFEST_SHA,"fresh_manifest"))
    if manifest_path.exists():
        m=json.loads(manifest_path.read_text(encoding="utf-8"))
        actual={c["id"]:(c["input_png"],c["png_sha256"]) for c in m.get("cases",[])}
        expected={c["id"]:(c["input_png"],c["png_sha256"]) for c in contract["inputs"]["cases"]}
        checks.append({"check":"exact_100_case_contract","status":"PASS" if actual==expected and len(actual)==100 else "INPUT_SET_MISMATCH",
                       "actual_count":len(actual),"expected_count":100})
        image_fail=[]
        base=manifest_path.parent
        for c in contract["inputs"]["cases"]:
            p=base/c["input_png"]
            if not p.exists():
                image_fail.append({"id":c["id"],"reason":"MISSING"})
                continue
            got=sha256_file(p)
            if got!=c["png_sha256"]:
                image_fail.append({"id":c["id"],"reason":"HASH_MISMATCH","actual":got,"expected":c["png_sha256"]})
        checks.append({"check":"all_input_png_hashes","status":"PASS" if not image_fail else "INPUT_SET_MISMATCH",
                       "failures":image_fail,"verified":100-len(image_fail)})

    for rel,exp in contract["historical_pipeline"]["package_hashes"].items():
        c=check_hash(hist/Path(rel),exp,"historical_package_hash")
        c["relative_path"]=rel; checks.append(c)

    triposr=runtime/"TripoSR"
    head=git_head(triposr)
    checks.append({"check":"triposr_git_head","status":"PASS" if head==EXPECTED_TRIPOSR_COMMIT else ("MISSING" if head is None else "COMMIT_MISMATCH"),
                   "actual":head,"expected":EXPECTED_TRIPOSR_COMMIT})
    marker=runtime/"TRIPOSR_COMMIT.txt"
    if marker.exists():
        actual=normalize_marker(marker.read_text(encoding="utf-8",errors="replace"))
        checks.append({"check":"triposr_commit_marker","status":"PASS" if actual==EXPECTED_TRIPOSR_COMMIT else "CONTENT_MISMATCH",
                       "actual":actual,"expected":EXPECTED_TRIPOSR_COMMIT})
    else:
        checks.append({"check":"triposr_commit_marker","status":"MISSING","path":str(marker)})

    for rel,exp in contract["historical_pipeline"]["runtime_hashes"].items():
        c=check_hash(triposr/Path(rel),exp,"triposr_runtime_hash")
        c["relative_path"]=rel; checks.append(c)
    checks.append(check_hash(models/"triposr-model"/"model.ckpt",EXPECTED_CKPT_SHA,"triposr_checkpoint"))

    py=runtime/"venv"/"Scripts"/"python.exe"
    rp=runtime_probe(py) if py.exists() else {"status":"MISSING","path":str(py)}
    if rp.get("status")=="PASS":
        d=rp["data"]
        good=(d.get("python")=="3.12.10" and str(d.get("torch","")).startswith("2.13.0") and
              d.get("xpu_available") is True and d.get("xpu_count",0)>=1 and
              d.get("xpu_name")=="Intel(R) Arc(TM) 140V GPU (16GB)")
        checks.append({"check":"runtime_identity","status":"PASS" if good else "RUNTIME_MISMATCH","actual":d})
    else:
        checks.append({"check":"runtime_identity","status":"ERROR","actual":rp})

    probe_parent=outroot if outroot.exists() else outroot.parent
    if not probe_parent.exists(): probe_parent=Path(a.output_root).anchor and Path(Path(a.output_root).anchor) or Path.cwd()
    free=shutil.disk_usage(probe_parent).free
    floor=int(contract["execution"]["free_disk_floor_bytes"])
    checks.append({"check":"free_disk_floor","status":"PASS" if free>=floor else "INCOMPLETE",
                   "free_bytes":free,"required_bytes":floor,"probe_path":str(probe_parent)})

    verdict=fail_status(checks)
    report={
      "stage":STAGE,"status":"COMPLETE","verdict":verdict,
      "contract_sha256":sha256_file(contract_path),
      "canonical_d0_1_report_sha256":sha256_file(d01) if d01.exists() else None,
      "fresh_manifest_sha256":sha256_file(manifest_path) if manifest_path.exists() else None,
      "case_count":100,"checks":checks,"runtime_probe":rp,
      "execution_plan":{"concurrency":1,"per_case_timeout_s":1200,"output_root":str(outroot),
                        "adapter":"image2asset.models.ProcessReconstructionAdapter",
                        "historical_worker":str(hist/"r1/workers/triposr_worker.py")},
      "governance":{"model_loaded":False,"reconstruction_performed":False,"blender_processing_performed":False,
                    "scoring_performed":False,"review_labels_accessed":False,"gt_utility_metrics_accessed":False,
                    "threshold_selection_performed":False,"holdout_accessed":False},
      "execution_authorized":False,
      "next_authorization":"INDEPENDENT_D1_PREFLIGHT_REVIEW_REQUIRED" if verdict=="D1_PREFLIGHT_PASS" else "RECONSTRUCTION_FORBIDDEN"
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,"report":str(out),
                      "contract_sha256":report["contract_sha256"],"free_bytes":free},indent=2))
    return 0 if verdict=="D1_PREFLIGHT_PASS" else 3

if __name__=="__main__":
    raise SystemExit(main())
