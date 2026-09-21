from __future__ import annotations
import argparse, hashlib, json, platform, subprocess, sys
from pathlib import Path

STAGE="R2.10-D0.1"
EXPECTED_D0_SHA256="5dd00bde3d98cf8636d4e535104efa9be516e8622dad3294a9accdd7d1cbf5ff"
EXPECTED_FRESH_MANIFEST_SHA256="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_TRIPOSR_COMMIT="4feebafc0d09fb7006deec09d25a978b03e793de"
EXPECTED_MODEL_SHA256="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"

EXPECTED_PACKAGE_HASHES={
 "RUN_R2_WINDOWS.ps1":"c411561fbcb235d604bb16b74c7b7646df8a7b40a347848957c0c378c56cb678",
 r"r1\workers\triposr_worker.py":"6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810",
 r"r1\scripts\SETUP_TRIPOSR_WINDOWS.ps1":"388717c59dc6b229176b2f226eafdffdaf781caca591a041dd11e7426ee1d5fd",
 r"r1\MODEL_SELECTION.md":"b852164e9a345bf28996fd66ebc4d786569dfb4092b554d558a10ed95161e3ce",
 r"r1\SOURCE_EVIDENCE.md":"4659bf4ceda07baefb622a7a1bc21982c7e7abfa6472720277c823061d8feaab",
 "R2_REAL500_CALIBRATION_PROTOCOL.md":"20a5f3ba1396fd95a261df69e5804ebe0076723322948bc344a72c4216a6c4c3",
 "pyproject.toml":"b6f950dfda8bb197714c8bba0bc1cfb41a140c4cc9a135afc18ece838fe1a468",
}
EXPECTED_RUNTIME_HASHES={
 "run.py":"9ed62b3e863bd1479282348407f4185f6d77a464abf8bf6883a6663e21298abe",
 r"tsr\system.py":"7aec93e421394ad7c746b6d63a0189532b57b26af9a199fc75ac3bb7c993c94f",
 r"tsr\models\isosurface.py":"b3b87333264b87ff53ea1cd6b853ec9f3eb03f50d5f5c87d567638b2f41b5f1f",
 r"tsr\models\tokenizers\image.py":"7dd6c414497b4a5ba6ac406c6aff8af405623d95197c0cc83536e604e0437216",
}
REQUIRED_RUNNER_TOKENS=[
 EXPECTED_TRIPOSR_COMMIT, EXPECTED_MODEL_SHA256,
 'I2A_TRIPOSR_DEVICE="xpu"', 'I2A_TRIPOSR_MC_RESOLUTION="256"',
 'I2A_TRIPOSR_CHUNK_SIZE="4096"', 'I2A_TRIPOSR_FOREGROUND_RATIO="0.85"',
 '"--timeout","1200"',
]

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def check_file(path:Path, expected:str)->dict:
    if not path.exists():
        return {"path":str(path),"exists":False,"expected_sha256":expected,"status":"MISSING"}
    actual=sha256_file(path)
    return {"path":str(path),"exists":True,"expected_sha256":expected,"actual_sha256":actual,
            "status":"PASS" if actual==expected else "HASH_MISMATCH"}

def normalize_commit_marker(text:str)->str:
    return text.lstrip("\ufeff").strip().lower()

def git_head(repo:Path)->str|None:
    try:
        q=subprocess.run(["git","-C",str(repo),"rev-parse","HEAD"],capture_output=True,text=True,check=True,timeout=10)
        return q.stdout.strip().lower()
    except Exception:
        return None

def python_probe(py:Path)->dict:
    code=(
      "import json,platform,torch;"
      "d={'python':platform.python_version(),'torch':torch.__version__,"
      "'xpu_available':bool(hasattr(torch,'xpu') and torch.xpu.is_available()),"
      "'xpu_count':torch.xpu.device_count() if hasattr(torch,'xpu') and torch.xpu.is_available() else 0,"
      "'xpu_name':torch.xpu.get_device_name(0) if hasattr(torch,'xpu') and torch.xpu.is_available() else None};"
      "print(json.dumps(d))"
    )
    try:
        q=subprocess.run([str(py),"-c",code],capture_output=True,text=True,timeout=60,check=True)
        return {"status":"PASS","data":json.loads(q.stdout.strip())}
    except Exception as e:
        return {"status":"ERROR","error":str(e)}

def classify(checks:list[dict], xpu_ok:bool)->str:
    statuses=[c.get("status") for c in checks]
    if "HASH_MISMATCH" in statuses or "CONTENT_MISMATCH" in statuses or "COMMIT_MISMATCH" in statuses:
        return "HISTORICAL_PIPELINE_CHANGED_REQUIRES_QUALIFICATION"
    if "MISSING" in statuses or "ERROR" in statuses or not xpu_ok:
        return "HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE"
    return "HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE"

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--repo-root",default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--d0-report",default=None)
    ap.add_argument("--historical-package-root",default=r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--models-root",default=r"D:\I2A\r1\models")
    ap.add_argument("--dataset-root",default=r"D:\I2A\r2-ycb")
    ap.add_argument("--out",default=None)
    a=ap.parse_args()

    repo=Path(a.repo_root).resolve()
    d0=Path(a.d0_report).resolve() if a.d0_report else repo/"r2_10_d0_historical_pipeline_provenance.json"
    hist=Path(a.historical_package_root).resolve()
    runtime=Path(a.runtime_root).resolve()
    models=Path(a.models_root).resolve()
    dataset=Path(a.dataset_root).resolve()
    out=Path(a.out).resolve() if a.out else repo/"r2_10_d0_1_exact_pipeline_fingerprint.json"

    checks=[]
    checks.append(check_file(d0,EXPECTED_D0_SHA256))
    checks[-1]["check"]="d0_report"
    fresh=dataset/"fresh_dev100_r2_10"/"manifest.json"
    checks.append(check_file(fresh,EXPECTED_FRESH_MANIFEST_SHA256)); checks[-1]["check"]="fresh_manifest"

    for rel,exp in EXPECTED_PACKAGE_HASHES.items():
        c=check_file(hist/Path(rel),exp); c["check"]="historical_package_file"; c["relative_path"]=rel; checks.append(c)

    repo_file=hist/"RUN_R2_WINDOWS.ps1"
    if repo_file.exists():
        txt=repo_file.read_text(encoding="utf-8",errors="replace")
        missing=[t for t in REQUIRED_RUNNER_TOKENS if t not in txt]
        checks.append({"check":"historical_runner_contract","path":str(repo_file),
                       "status":"PASS" if not missing else "CONTENT_MISMATCH","missing_tokens":missing})
    else:
        checks.append({"check":"historical_runner_contract","path":str(repo_file),"status":"MISSING"})

    triposr=runtime/"TripoSR"
    head=git_head(triposr)
    checks.append({"check":"runtime_triposr_git_head","path":str(triposr),"actual":head,
                   "expected":EXPECTED_TRIPOSR_COMMIT,
                   "status":"PASS" if head==EXPECTED_TRIPOSR_COMMIT else ("MISSING" if head is None else "COMMIT_MISMATCH")})
    commit_file=runtime/"TRIPOSR_COMMIT.txt"
    if commit_file.exists():
        val=normalize_commit_marker(commit_file.read_text(encoding="utf-8",errors="replace"))
        checks.append({"check":"runtime_commit_marker","path":str(commit_file),"actual":val,
                       "expected":EXPECTED_TRIPOSR_COMMIT,"status":"PASS" if val==EXPECTED_TRIPOSR_COMMIT else "CONTENT_MISMATCH"})
    else:
        checks.append({"check":"runtime_commit_marker","path":str(commit_file),"status":"MISSING"})

    for rel,exp in EXPECTED_RUNTIME_HASHES.items():
        c=check_file(triposr/Path(rel),exp); c["check"]="runtime_source_file"; c["relative_path"]=rel; checks.append(c)

    ckpt=models/"triposr-model"/"model.ckpt"
    c=check_file(ckpt,EXPECTED_MODEL_SHA256); c["check"]="triposr_checkpoint"; checks.append(c)

    model_dir=models/"triposr-model"
    model_inventory=[]
    if model_dir.exists():
        for fp in sorted(x for x in model_dir.rglob("*") if x.is_file()):
            rec={"relative_path":str(fp.relative_to(model_dir)),"size_bytes":fp.stat().st_size}
            if fp.stat().st_size <= 20_000_000:
                rec["sha256"]=sha256_file(fp)
            model_inventory.append(rec)

    py=runtime/"venv"/"Scripts"/"python.exe"
    probe=python_probe(py) if py.exists() else {"status":"MISSING","path":str(py)}
    xpu_ok=bool(probe.get("status")=="PASS" and probe.get("data",{}).get("xpu_available"))
    if probe.get("status")=="PASS":
        torch_ver=str(probe["data"].get("torch",""))
        probe["torch_expected"]="2.13.0"
        probe["torch_version_match"]=torch_ver.startswith("2.13.0")
        if not probe["torch_version_match"]:
            checks.append({"check":"torch_version","actual":torch_ver,"expected_prefix":"2.13.0","status":"CONTENT_MISMATCH"})
        else:
            checks.append({"check":"torch_version","actual":torch_ver,"expected_prefix":"2.13.0","status":"PASS"})
    else:
        checks.append({"check":"python_xpu_probe","status":probe.get("status","ERROR")})

    verdict=classify(checks,xpu_ok)
    report={
      "stage":STAGE,"status":"COMPLETE","verdict":verdict,
      "source_d0_report_sha256":sha256_file(d0) if d0.exists() else None,
      "historical_package_root":str(hist),"runtime_root":str(runtime),"models_root":str(models),
      "expected_triposr_commit":EXPECTED_TRIPOSR_COMMIT,"expected_checkpoint_sha256":EXPECTED_MODEL_SHA256,
      "checks":checks,"runtime_probe":probe,"model_directory_inventory":model_inventory,
      "governance":{"reconstruction_performed":False,"model_loaded":False,"scoring_performed":False,
                    "review_labels_accessed":False,"gt_utility_metrics_accessed":False,
                    "holdout_accessed":False,"threshold_selection_performed":False,"archives_extracted":False},
      "next_authorization":"D1_EXECUTION_FREEZE_ALLOWED" if verdict=="HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE" else "RECONSTRUCTION_REMAINS_FORBIDDEN"
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,"xpu_available":xpu_ok,"report":str(out)},indent=2))
    return 0 if verdict=="HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE" else 3

if __name__=="__main__":
    raise SystemExit(main())
