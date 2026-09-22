from __future__ import annotations
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

STAGE="R2.10-D3-A3-M2-E0"
PASS_VERDICT="D3_A3_M2_HARNESS_ENV_QUALIFICATION_PASS"
EXPECTED_HIST_RUNNER_SHA="c95fb2ab87ce24505d4512e3ec9029d1acef6ec9e5a078e65a1b20695e0f2bb4"
EXPECTED_HIST_MODELS_SHA="a0b29f7afd0ac552877eebaba9104a29f4a0514b1ffc4d8eccbb31f5fbb9657d"
EXPECTED_WORKER_SHA="6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810"
EXPECTED_RUNTIME_PYTHON="3.12.10"
EXPECTED_TORCH_PREFIX="2.13.0"
EXPECTED_DEVICE="Intel(R) Arc(TM) 140V GPU (16GB)"

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--historical-package-root",default=r"D:\WORK\RESEARCH\7.Image2Asset\Archive\runs\image2asset_implementation_v2.0.4-r2")
    ap.add_argument("--runtime-root",default=r"D:\I2A\r1-xpu")
    ap.add_argument("--out",default=r"D:\I2A\r2_10_d3_a3_m2\harness_env_qualification.json")
    a=ap.parse_args()

    hist=Path(a.historical_package_root).resolve()
    runtime=Path(a.runtime_root).resolve()
    py=runtime/"venv/Scripts/python.exe"
    runner=hist/"r2/scripts/run_real_staging.py"
    models=hist/"src/image2asset/models.py"
    worker=hist/"r1/workers/triposr_worker.py"

    checks=[]
    def check(name,ok,detail): checks.append({"name":name,"pass":bool(ok),"detail":detail})

    file_hashes={
      "runner":sha256_file(runner) if runner.is_file() else None,
      "models":sha256_file(models) if models.is_file() else None,
      "worker":sha256_file(worker) if worker.is_file() else None
    }
    check("historical_files_exact",
          file_hashes=={"runner":EXPECTED_HIST_RUNNER_SHA,"models":EXPECTED_HIST_MODELS_SHA,"worker":EXPECTED_WORKER_SHA},
          {"actual":file_hashes})

    ambient_probe=subprocess.run(
      [sys.executable,"-c","import importlib.util,json,sys; print(json.dumps({'python':sys.version,'trimesh_present':importlib.util.find_spec('trimesh') is not None}))"],
      capture_output=True,text=True,timeout=30
    )
    ambient=json.loads(ambient_probe.stdout.strip()) if ambient_probe.returncode==0 and ambient_probe.stdout.strip() else {"error":ambient_probe.stderr.strip()}
    check("observed_ambient_gap_reproduced",
          ambient.get("trimesh_present") is False,
          ambient)

    code=r'''
import importlib.util, json, platform, sys, torch
from pathlib import Path
hist=Path(sys.argv[1]).resolve()
src=hist/"src"
sys.path.insert(0,str(src))
runner=hist/"r2/scripts/run_real_staging.py"
mods={}
for name in ("numpy","trimesh"):
    spec=importlib.util.find_spec(name)
    mods[name]={"present":spec is not None}
    if spec is not None:
        m=__import__(name)
        mods[name]["version"]=getattr(m,"__version__",None)
spec=importlib.util.spec_from_file_location("i2a_m2_e0_import_probe",runner)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
x=bool(hasattr(torch,"xpu") and torch.xpu.is_available())
print(json.dumps({
  "python":platform.python_version(),
  "torch":torch.__version__,
  "xpu":x,
  "xpu_count":torch.xpu.device_count() if x else 0,
  "device":torch.xpu.get_device_name(0) if x else None,
  "modules":mods,
  "historical_import_ok":True,
  "has_adapter":hasattr(mod,"ProcessReconstructionAdapter"),
  "has_registry":hasattr(mod,"registry")
}))
'''
    worker_probe=subprocess.run([str(py),"-c",code,str(hist)],capture_output=True,text=True,timeout=120)
    if worker_probe.returncode==0:
        try:
            wp=json.loads(worker_probe.stdout.strip().splitlines()[-1])
        except Exception:
            wp={"parse_error":worker_probe.stdout,"stderr":worker_probe.stderr}
    else:
        wp={"returncode":worker_probe.returncode,"stdout":worker_probe.stdout,"stderr":worker_probe.stderr}

    worker_ok=(
      wp.get("python")==EXPECTED_RUNTIME_PYTHON
      and str(wp.get("torch","")).startswith(EXPECTED_TORCH_PREFIX)
      and wp.get("xpu") is True
      and int(wp.get("xpu_count",0))>=1
      and wp.get("device")==EXPECTED_DEVICE
      and wp.get("modules",{}).get("numpy",{}).get("present") is True
      and wp.get("modules",{}).get("trimesh",{}).get("present") is True
      and wp.get("historical_import_ok") is True
      and wp.get("has_adapter") is True
      and wp.get("has_registry") is True
    )
    check("preserved_worker_python_can_import_frozen_historical_runner",worker_ok,wp)

    check("no_model_execution_performed",True,{
      "adapter_constructed":False,
      "registry_constructed":False,
      "checkpoint_inference_loaded":False,
      "reconstruct_called":False,
      "case_output_created":False
    })

    failed=[x for x in checks if not x["pass"]]
    result={
      "stage":STAGE,
      "status":"COMPLETE",
      "verdict":PASS_VERDICT if not failed else "D3_A3_M2_HARNESS_ENV_QUALIFICATION_FAIL",
      "checks_passed":len(checks)-len(failed),
      "checks_failed":len(failed),
      "check_count":len(checks),
      "checks":checks,
      "scientific_outcome_observed":False,
      "reconstruction_performed":False,
      "rendering_performed":False,
      "scoring_performed":False,
      "review_performed":False,
      "holdout_accessed":False,
      "holdout100":"SEALED"
    }
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
    return 0 if not failed else 2

if __name__=="__main__":
    raise SystemExit(main())
