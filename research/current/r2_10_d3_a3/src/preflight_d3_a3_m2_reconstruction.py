from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

STAGE="R2.10-D3-A3-M2-P0"
PASS_VERDICT="D3_A3_M2_ZERO_RECONSTRUCTION_PREFLIGHT_PASS"
EXPECTED_M1_RESULT_SHA="03a451c607e1e3465576cb452351a8aeca7bfe337b213a688ebf506712ec1399"
EXPECTED_M1_MANIFEST_SHA="78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a"
EXPECTED_M1_MARKER_SHA="cee81cb2d529d613942f85f07183701e81366d2d85c6c4640f67fa0485d8e689"
EXPECTED_INVENTORY_SHA="69fccdec1f8d3864c40907d0d61d09730543936df4ffd168e85762270eb154ff"
EXPECTED_TRIPOSR_COMMIT="4feebafc0d09fb7006deec09d25a978b03e793de"
EXPECTED_CKPT_SHA="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"
EXPECTED_DEVICE="Intel(R) Arc(TM) 140V GPU (16GB)"

PACKAGE_HASHES={
    r"r1\workers\triposr_worker.py":"6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810",
    r"r2\scripts\run_real_staging.py":"c95fb2ab87ce24505d4512e3ec9029d1acef6ec9e5a078e65a1b20695e0f2bb4",
    r"src\image2asset\models.py":"a0b29f7afd0ac552877eebaba9104a29f4a0514b1ffc4d8eccbb31f5fbb9657d",
    r"src\image2asset\domain.py":"15d92b3e5cd8c345b18f352270df4c294d66eabfa11362d3dcb9cbd9f2a70e49",
}
RUNTIME_HASHES={
    "run.py":"9ed62b3e863bd1479282348407f4185f6d77a464abf8bf6883a6663e21298abe",
    r"tsr\system.py":"7aec93e421394ad7c746b6d63a0189532b57b26af9a199fc75ac3bb7c993c94f",
    r"tsr\models\isosurface.py":"b3b87333264b87ff53ea1cd6b853ec9f3eb03f50d5f5c87d567638b2f41b5f1f",
    r"tsr\models\tokenizers\image.py":"7dd6c414497b4a5ba6ac406c6aff8af405623d95197c0cc83536e604e0437216",
}

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def read_json(p:Path):
    return json.loads(p.read_text(encoding="utf-8"))

def normalize_marker(s:str)->str:
    return s.lstrip("\ufeff").strip().lower()

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--contract",required=True)
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--inventory",required=True)
    ap.add_argument("--m1-root",default=r"D:\I2A\r2_10_d3_a3_m1")
    ap.add_argument("--historical-package-root",default=r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--models-root",default=r"D:\I2A\r1\models")
    ap.add_argument("--planned-output-root",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction")
    ap.add_argument("--out",required=True)
    a=ap.parse_args()

    contract_path=Path(a.contract).resolve()
    auth_path=Path(a.authorization).resolve()
    inventory_path=Path(a.inventory).resolve()
    m1=Path(a.m1_root).resolve()
    hist=Path(a.historical_package_root).resolve()
    runtime=Path(a.runtime_root).resolve()
    models=Path(a.models_root).resolve()
    planned=Path(a.planned_output_root).resolve()
    out=Path(a.out).resolve()

    checks=[]
    def check(name,ok,detail):
        checks.append({"name":name,"pass":bool(ok),"detail":detail})

    contract=read_json(contract_path)
    auth=read_json(auth_path)
    inventory=read_json(inventory_path)

    check("contract_stage_and_execution_closed",
          contract.get("stage")=="R2.10-D3-A3-M2"
          and contract.get("execution",{}).get("reconstruction_authorized") is False,
          {"stage":contract.get("stage"),"reconstruction_authorized":contract.get("execution",{}).get("reconstruction_authorized")})

    check("preflight_authorization_exact",
          auth.get("status")=="AUTHORIZED_ZERO_RECONSTRUCTION_PREFLIGHT_ONLY"
          and auth.get("authorized") is True
          and auth.get("authorization_token")=="R2.10-D3-A3-M2-P0-dd196143"
          and auth.get("reconstruction_authorized") is False
          and auth.get("holdout100")=="SEALED",
          {"status":auth.get("status"),"token":auth.get("authorization_token"),"reconstruction_authorized":auth.get("reconstruction_authorized"),"holdout100":auth.get("holdout100")})

    m1_result=m1/"materialization_result.json"
    m1_manifest=m1/"manifest.json"
    m1_marker=m1/"attempt_started.json"
    hashes={
      "result":sha256_file(m1_result) if m1_result.is_file() else None,
      "manifest":sha256_file(m1_manifest) if m1_manifest.is_file() else None,
      "marker":sha256_file(m1_marker) if m1_marker.is_file() else None,
    }
    check("m1_frozen_artifacts_exact",
          hashes=={"result":EXPECTED_M1_RESULT_SHA,"manifest":EXPECTED_M1_MANIFEST_SHA,"marker":EXPECTED_M1_MARKER_SHA},
          {"expected":{"result":EXPECTED_M1_RESULT_SHA,"manifest":EXPECTED_M1_MANIFEST_SHA,"marker":EXPECTED_M1_MARKER_SHA},"actual":hashes})

    inv_cases=inventory.get("cases",[])
    contract_cases=contract.get("inputs",{}).get("cases",[])
    inv_map={x["id"]:(x["png_relative_path"],x["png_sha256"],x["raw_rgba_sha256"]) for x in inv_cases}
    con_map={x["id"]:(x["input_png"],x["png_sha256"],x["raw_rgba_sha256"]) for x in contract_cases}
    check("exact100_inventory_contract_identity",
          len(inv_map)==100 and len(con_map)==100 and inv_map==con_map,
          {"inventory_cases":len(inv_map),"contract_cases":len(con_map),"same":inv_map==con_map})

    png_failures=[]
    expected_names=[]
    for c in contract_cases:
        p=m1/c["input_png"]
        expected_names.append(Path(c["input_png"]).name)
        if not p.is_file():
            png_failures.append({"id":c["id"],"reason":"missing"})
            continue
        got=sha256_file(p)
        if got!=c["png_sha256"]:
            png_failures.append({"id":c["id"],"reason":"sha256","expected":c["png_sha256"],"actual":got})
    disk_names=sorted(p.name for p in (m1/"images").glob("*.png")) if (m1/"images").is_dir() else []
    check("exact100_input_png_hashes",
          not png_failures and len(expected_names)==100 and sorted(expected_names)==disk_names,
          {"verified":100-len(png_failures),"failures":png_failures[:20],"disk_count":len(disk_names),"expected_count":len(expected_names)})

    pkg_fail=[]
    for rel,expected in PACKAGE_HASHES.items():
        p=hist/Path(rel)
        got=sha256_file(p) if p.is_file() else None
        if got!=expected: pkg_fail.append({"path":str(p),"expected":expected,"actual":got})
    check("historical_package_hashes_exact",not pkg_fail,{"failures":pkg_fail})

    rt_fail=[]
    triposr=runtime/"TripoSR"
    for rel,expected in RUNTIME_HASHES.items():
        p=triposr/Path(rel)
        got=sha256_file(p) if p.is_file() else None
        if got!=expected: rt_fail.append({"path":str(p),"expected":expected,"actual":got})
    check("triposr_runtime_hashes_exact",not rt_fail,{"failures":rt_fail})

    git_head=None
    try:
        git_head=subprocess.run(["git","-C",str(triposr),"rev-parse","HEAD"],capture_output=True,text=True,check=True,timeout=10).stdout.strip().lower()
    except Exception as e:
        git_head=f"ERROR:{type(e).__name__}:{e}"
    marker_path=runtime/"TRIPOSR_COMMIT.txt"
    marker=normalize_marker(marker_path.read_text(encoding="utf-8",errors="replace")) if marker_path.is_file() else None
    check("triposr_commit_identity_exact",
          git_head==EXPECTED_TRIPOSR_COMMIT and marker==EXPECTED_TRIPOSR_COMMIT,
          {"git_head":git_head,"marker":marker,"expected":EXPECTED_TRIPOSR_COMMIT})

    ckpt=models/"triposr-model"/"model.ckpt"
    ckpt_sha=sha256_file(ckpt) if ckpt.is_file() else None
    check("checkpoint_sha256_exact",ckpt_sha==EXPECTED_CKPT_SHA,{"expected":EXPECTED_CKPT_SHA,"actual":ckpt_sha})

    py=runtime/"venv"/"Scripts"/"python.exe"
    probe=None
    try:
        code=("import json,platform,torch;"
              "x=bool(hasattr(torch,'xpu') and torch.xpu.is_available());"
              "print(json.dumps({'python':platform.python_version(),'torch':torch.__version__,"
              "'xpu':x,'count':torch.xpu.device_count() if x else 0,"
              "'name':torch.xpu.get_device_name(0) if x else None}))")
        probe=json.loads(subprocess.run([str(py),"-c",code],capture_output=True,text=True,check=True,timeout=60).stdout.strip())
    except Exception as e:
        probe={"error":f"{type(e).__name__}:{e}"}
    runtime_ok=(probe.get("python")=="3.12.10" and str(probe.get("torch","")).startswith("2.13.0")
                and probe.get("xpu") is True and int(probe.get("count",0))>=1
                and probe.get("name")==EXPECTED_DEVICE)
    check("python_torch_xpu_identity_exact",runtime_ok,probe)

    disk_target=planned if planned.exists() else planned.parent
    free=shutil.disk_usage(disk_target).free
    check("free_disk_floor",free>=10737418240,{"free_bytes":free,"floor_bytes":10737418240,"path":str(disk_target)})

    forbidden_existing=[]
    if planned.exists():
        forbidden_existing=[str(p) for p in planned.rglob("*") if p.is_file()][:20]
    check("planned_output_root_has_no_prior_execution_artifacts",not forbidden_existing,{"existing_files":forbidden_existing})

    check("governance_boundaries_closed",
          auth.get("reconstruction_authorized") is False
          and auth.get("rendering_authorized") is False
          and auth.get("scoring_authorized") is False
          and auth.get("review_authorized") is False
          and auth.get("holdout100")=="SEALED",
          {"reconstruction_authorized":auth.get("reconstruction_authorized"),
           "rendering_authorized":auth.get("rendering_authorized"),
           "scoring_authorized":auth.get("scoring_authorized"),
           "review_authorized":auth.get("review_authorized"),
           "holdout100":auth.get("holdout100")})

    failed=[x for x in checks if not x["pass"]]
    verdict=PASS_VERDICT if not failed else "D3_A3_M2_ZERO_RECONSTRUCTION_PREFLIGHT_FAIL"
    result={
      "stage":STAGE,
      "status":"COMPLETE",
      "verdict":verdict,
      "checks_passed":len(checks)-len(failed),
      "checks_failed":len(failed),
      "check_count":len(checks),
      "checks":checks,
      "input_case_count":100,
      "reconstruction_performed":False,
      "rendering_performed":False,
      "scoring_performed":False,
      "review_performed":False,
      "holdout_accessed":False,
      "holdout100":"SEALED",
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
    return 0 if not failed else 2

if __name__=="__main__":
    raise SystemExit(main())
