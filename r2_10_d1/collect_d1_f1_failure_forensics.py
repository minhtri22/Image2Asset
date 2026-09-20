from __future__ import annotations
import argparse, hashlib, json, os, shutil, subprocess, sys, time, zipfile
from pathlib import Path

STAGE="R2.10-D1-F1"
EXPECTED_AGG_SHA="54a65c66db5fd9720d8ac20b6946e44838c3537ce430850fed7a54bd7dd97a6b"
EXPECTED_CONTRACT_SHA="256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d"
EXPECTED_PREFLIGHT_SHA="be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e"
FAILED_CASE="022_windex_bottle__v08"
SUCCESS_CASES=[
    "022_windex_bottle__v00",
    "022_windex_bottle__v02",
    "022_windex_bottle__v04",
    "022_windex_bottle__v06",
]
EXPECTED_FAILED_INPUT_SHA="19b9256238ecb9355cb974b0e1ce0d4f7cfa382346d53c59195c26db602520a6"
EXPECTED_RC_DECIMAL=3221227274
EXPECTED_RC_HEX="0xC000070A"

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def tail_text(p:Path,limit=20000)->str|None:
    if not p.exists() or not p.is_file(): return None
    s=p.read_text(encoding="utf-8",errors="replace")
    return s[-limit:]

def inv(root:Path)->list[dict]:
    out=[]
    if not root.exists(): return out
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        rel=str(p.relative_to(root))
        row={"path":rel,"bytes":p.stat().st_size}
        try: row["sha256"]=sha256_file(p)
        except Exception as e: row["sha256_error"]=str(e)
        out.append(row)
    return out

def file_snapshot(path:Path)->dict:
    if not path.exists():
        return {"path":str(path),"exists":False}
    d={"path":str(path),"exists":True,"bytes":path.stat().st_size,"sha256":sha256_file(path)}
    if path.suffix.lower() in {".json",".txt",".log"}:
        d["tail"]=tail_text(path)
    return d

def runtime_probe(py:Path)->dict:
    code=("import json,platform,torch;"
          "x=bool(hasattr(torch,'xpu') and torch.xpu.is_available());"
          "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,"
          "'xpu_available':x,'xpu_count':torch.xpu.device_count() if x else 0,"
          "'xpu_name':torch.xpu.get_device_name(0) if x else None}))")
    try:
        q=subprocess.run([str(py),"-c",code],capture_output=True,text=True,check=True,timeout=60)
        return {"status":"PASS","data":json.loads(q.stdout.strip()),"stderr":q.stderr[-4000:]}
    except Exception as e:
        return {"status":"ERROR","error":str(e)}

def windows_events(aggregate:Path)->dict:
    # Read-only bounded OS log probe around aggregate file modification time.
    try:
        stamp=aggregate.stat().st_mtime
        start=time.strftime("%Y-%m-%dT%H:%M:%S",time.localtime(stamp-600))
        end=time.strftime("%Y-%m-%dT%H:%M:%S",time.localtime(stamp+600))
        ps=(
          "$s=[datetime]::Parse('"+start+"');$e=[datetime]::Parse('"+end+"');"
          "$rx='python|torch|xpu|intel|graphics|level zero|igc|ze_intel|application error';"
          "$all=@();"
          "foreach($ln in @('Application','System')){"
          " try{$all+=Get-WinEvent -FilterHashtable @{LogName=$ln;StartTime=$s;EndTime=$e} -ErrorAction Stop | "
          " Where-Object {($_.ProviderName -match $rx) -or ($_.Message -match $rx)} | "
          " Select-Object TimeCreated,LogName,Id,LevelDisplayName,ProviderName,Message}catch{}"
          "};$all | ConvertTo-Json -Depth 4 -Compress"
        )
        q=subprocess.run(["powershell.exe","-NoProfile","-Command",ps],capture_output=True,text=True,timeout=60)
        raw=q.stdout.strip()
        if not raw: return {"status":"PASS","start_local":start,"end_local":end,"events":[]}
        data=json.loads(raw)
        if isinstance(data,dict): data=[data]
        for e in data:
            if isinstance(e,dict) and isinstance(e.get("Message"),str):
                e["Message"]=e["Message"][:6000]
        return {"status":"PASS","start_local":start,"end_local":end,"events":data}
    except Exception as e:
        return {"status":"ERROR","error":str(e)}

def copy_small(src:Path,dst:Path,max_bytes=20*1024*1024):
    if src.exists() and src.is_file() and src.stat().st_size<=max_bytes:
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dst)

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--aggregate",default=str(root/"r2_10_d1_reconstruction_result.json"))
    ap.add_argument("--manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d1_reconstruction")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--out",default=str(root/"r2_10_d1_f1_failure_forensics.json"))
    ap.add_argument("--zip",dest="zip_path",default=str(root/"r2_10_d1_f1_failure_forensics.zip"))
    a=ap.parse_args()

    aggregate=Path(a.aggregate).resolve()
    manifest_path=Path(a.manifest).resolve()
    output_root=Path(a.output_root).resolve()
    runtime=Path(a.runtime_root).resolve()
    out=Path(a.out).resolve()
    zpath=Path(a.zip_path).resolve()

    checks=[]
    if not aggregate.exists():
        checks.append({"check":"aggregate_exists","status":"MISSING"})
        report={"stage":STAGE,"verdict":"D1_F1_FORENSICS_INCOMPLETE","checks":checks}
        out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        return 3

    agg_sha=sha256_file(aggregate)
    checks.append({"check":"aggregate_sha","status":"PASS" if agg_sha==EXPECTED_AGG_SHA else "MISMATCH",
                   "actual":agg_sha,"expected":EXPECTED_AGG_SHA})
    agg=read_json(aggregate)
    checks.append({"check":"aggregate_verdict","status":"PASS" if agg.get("verdict")=="D1_RECONSTRUCTION_STOPPED_ON_FIRST_FAILURE" else "MISMATCH",
                   "actual":agg.get("verdict")})
    checks.append({"check":"aggregate_counts","status":"PASS" if agg.get("success_count")==4 and agg.get("failed_count")==1 else "MISMATCH",
                   "success":agg.get("success_count"),"failed":agg.get("failed_count")})
    checks.append({"check":"contract_identity","status":"PASS" if agg.get("contract_sha256")==EXPECTED_CONTRACT_SHA else "MISMATCH",
                   "actual":agg.get("contract_sha256")})
    checks.append({"check":"preflight_identity","status":"PASS" if agg.get("preflight_report_sha256")==EXPECTED_PREFLIGHT_SHA else "MISMATCH",
                   "actual":agg.get("preflight_report_sha256")})

    fail_rows=[x for x in agg.get("cases",[]) if x.get("status")=="FAILED"]
    fail_ok=(len(fail_rows)==1 and fail_rows[0].get("case_id")==FAILED_CASE and str(EXPECTED_RC_DECIMAL) in fail_rows[0].get("error",""))
    checks.append({"check":"failed_case_signature","status":"PASS" if fail_ok else "MISMATCH",
                   "failed_rows":fail_rows})

    manifest=read_json(manifest_path) if manifest_path.exists() else {}
    mcase=next((x for x in manifest.get("cases",[]) if x.get("id")==FAILED_CASE),None)
    input_path=(manifest_path.parent/mcase["input_png"]).resolve() if mcase else None
    input_ok=bool(input_path and input_path.exists() and sha256_file(input_path)==EXPECTED_FAILED_INPUT_SHA)
    checks.append({"check":"failed_input_identity","status":"PASS" if input_ok else "MISMATCH",
                   "manifest_case":mcase,
                   "actual_sha256":sha256_file(input_path) if input_path and input_path.exists() else None,
                   "expected_sha256":EXPECTED_FAILED_INPUT_SHA})

    failed_root=output_root/FAILED_CASE
    failed_evidence=failed_root/"D1_CASE.json"
    failed_case=read_json(failed_evidence) if failed_evidence.exists() else None
    failed_case_ok=bool(failed_case and failed_case.get("status")=="FAILED" and failed_case.get("attempt_count")==1)
    checks.append({"check":"failed_D1_CASE","status":"PASS" if failed_case_ok else "INCOMPLETE",
                   "exists":failed_evidence.exists(),
                   "case_status":failed_case.get("status") if failed_case else None,
                   "attempt_count":failed_case.get("attempt_count") if failed_case else None})

    success_snapshots=[]
    for cid in SUCCESS_CASES:
        cr=output_root/cid
        ev=cr/"D1_CASE.json"
        ej=read_json(ev) if ev.exists() else {}
        success_snapshots.append({
          "case_id":cid,
          "D1_CASE":file_snapshot(ev),
          "status":ej.get("status"),
          "attempt_count":ej.get("attempt_count"),
          "input_sha256":ej.get("input_sha256"),
          "artifact_sha256":ej.get("artifact_sha256"),
          "worker_result_runtime":ej.get("worker_result_runtime"),
          "stdout":file_snapshot(cr/"reconstruction"/"triposr.stdout.log"),
          "stderr":file_snapshot(cr/"reconstruction"/"triposr.stderr.log"),
          "result_json":file_snapshot(cr/"reconstruction"/"result.json"),
        })

    recon=failed_root/"reconstruction"
    failed_files={
      "D1_CASE":file_snapshot(failed_evidence),
      "request_json":file_snapshot(recon/"request.json"),
      "result_json":file_snapshot(recon/"result.json"),
      "stdout":file_snapshot(recon/"triposr.stdout.log"),
      "stderr":file_snapshot(recon/"triposr.stderr.log"),
      "inventory":inv(failed_root),
    }

    rp=runtime_probe(runtime/"venv"/"Scripts"/"python.exe")
    events=windows_events(aggregate)
    disk=shutil.disk_usage(output_root if output_root.exists() else output_root.parent)

    all_pass=all(x["status"]=="PASS" for x in checks)
    report={
      "stage":STAGE,
      "status":"COMPLETE" if all_pass else "INCOMPLETE",
      "verdict":"D1_F1_FORENSICS_COLLECTED" if all_pass else "D1_F1_FORENSICS_INCOMPLETE",
      "aggregate_report_sha256":agg_sha,
      "failed_case_id":FAILED_CASE,
      "failure_signature":{"rc_decimal":EXPECTED_RC_DECIMAL,"rc_hex":EXPECTED_RC_HEX,
                           "historical_signature":"STATUS_THREADPOOL_HANDLE_EXCEPTION",
                           "classification_before_replay":"RUNTIME_FAILURE_SIGNATURE_NOT_YET_TRANSIENT_OR_REPEATABLE"},
      "checks":checks,
      "failed_input_manifest":mcase,
      "failed_case":failed_case,
      "failed_files":failed_files,
      "preceding_success_cases":success_snapshots,
      "post_failure_runtime_probe":rp,
      "windows_events":events,
      "disk":{"free_bytes":disk.free,"total_bytes":disk.total},
      "governance":{"model_loaded_by_collector":False,"reconstruction_performed_by_collector":False,
                    "retry_performed":False,"blender_processing_performed":False,
                    "scoring_performed":False,"review_labels_accessed":False,
                    "gt_utility_metrics_accessed":False,"threshold_selection_performed":False,
                    "holdout_accessed":False},
      "retry_authorized":False,
      "next":"INDEPENDENT_D1_F1_ADJUDICATION"
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")

    evidence_dir=root/"r2_10_d1_f1_evidence"
    if evidence_dir.exists(): shutil.rmtree(evidence_dir)
    evidence_dir.mkdir(parents=True)
    shutil.copy2(out,evidence_dir/out.name)
    shutil.copy2(aggregate,evidence_dir/aggregate.name)

    for src,name in [
      (failed_evidence,"failed/D1_CASE.json"),
      (recon/"request.json","failed/request.json"),
      (recon/"result.json","failed/result.json"),
      (recon/"triposr.stdout.log","failed/triposr.stdout.log"),
      (recon/"triposr.stderr.log","failed/triposr.stderr.log"),
    ]:
        copy_small(src,evidence_dir/name)

    for cid in SUCCESS_CASES:
        cr=output_root/cid
        for src,name in [
          (cr/"D1_CASE.json",f"success/{cid}/D1_CASE.json"),
          (cr/"reconstruction"/"result.json",f"success/{cid}/result.json"),
          (cr/"reconstruction"/"triposr.stdout.log",f"success/{cid}/triposr.stdout.log"),
          (cr/"reconstruction"/"triposr.stderr.log",f"success/{cid}/triposr.stderr.log"),
        ]:
            copy_small(src,evidence_dir/name)

    with zipfile.ZipFile(zpath,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(x for x in evidence_dir.rglob("*") if x.is_file()):
            z.write(p,p.relative_to(evidence_dir).as_posix())

    print(json.dumps({
      "stage":STAGE,"verdict":report["verdict"],
      "failed_case":FAILED_CASE,"aggregate_sha256":agg_sha,
      "report":str(out),"report_sha256":sha256_file(out),
      "zip":str(zpath),"zip_sha256":sha256_file(zpath),
      "post_failure_xpu_available":rp.get("data",{}).get("xpu_available"),
      "retry_authorized":False
    },indent=2))
    return 0 if all_pass else 3

if __name__=="__main__":
    raise SystemExit(main())
