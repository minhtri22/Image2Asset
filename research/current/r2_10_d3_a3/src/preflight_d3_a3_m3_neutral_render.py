from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

STAGE="R2.10-D3-A3-M3-P0"
PASS_VERDICT="D3_A3_M3_ZERO_RENDER_PREFLIGHT_PASS"
EXPECTED_M2_AUDIT_SHA="9f4c0b28394645015b1c22c43a86bafa75d447b3d1153d8223d1238ae97ace67"
EXPECTED_M2_INVENTORY_SHA="e1d94fd896dabf7cfbd0701d644af955d0bc88a5a2971d559262cbc6c3ecf684"
EXPECTED_M2_RESULT_SHA="e6c1905cf48e7b4707bfaa6cfa01286409b8b4de89525d7acb3d9d306e92e2ef"
EXPECTED_RENDERER_BLOB="0fb056cd1982769720e7a8f085e19f424858d2f5"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
EXPECTED_PNGS=2600
EXPECTED_DISK_FLOOR=5*1024*1024*1024

VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def is_within(child:Path,parent:Path)->bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--contract",required=True)
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--m2-contract",required=True)
    ap.add_argument("--m2-audit",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_integrity_audit.json")
    ap.add_argument("--m2-inventory",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_artifact_inventory.json")
    ap.add_argument("--m2-root",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction")
    ap.add_argument("--renderer",default=r"research\archive\r2_4_b\blender\render_neutral_multiview.py")
    ap.add_argument("--blender",default=r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
    ap.add_argument("--planned-output-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--out",default=r"D:\I2A\r2_10_d3_a3_m3\preflight_result.json")
    a=ap.parse_args()

    contract_path=Path(a.contract).resolve()
    auth_path=Path(a.authorization).resolve()
    m2_contract_path=Path(a.m2_contract).resolve()
    audit_path=Path(a.m2_audit).resolve()
    inventory_path=Path(a.m2_inventory).resolve()
    m2_root=Path(a.m2_root).resolve()
    renderer=Path(a.renderer).resolve()
    blender=Path(a.blender).resolve()
    planned=Path(a.planned_output_root).resolve()
    out=Path(a.out).resolve()

    checks=[]
    def check(name,ok,detail):
        checks.append({"name":name,"pass":bool(ok),"detail":detail})

    contract=read_json(contract_path)
    auth=read_json(auth_path)
    m2_contract=read_json(m2_contract_path)

    check("m3_contract_execution_closed",
          contract.get("stage")=="R2.10-D3-A3-M3"
          and contract.get("scientific_boundary",{}).get("rendering_authorized") is False,
          {"stage":contract.get("stage"),"rendering_authorized":contract.get("scientific_boundary",{}).get("rendering_authorized")})

    check("preflight_authorization_exact",
          auth.get("status")=="AUTHORIZED_ZERO_RENDER_PREFLIGHT_ONLY"
          and auth.get("authorized") is True
          and auth.get("authorization_token")=="R2.10-D3-A3-M3-P0-9f4c0b28"
          and auth.get("rendering_authorized") is False
          and auth.get("holdout100")=="SEALED",
          {"status":auth.get("status"),"token":auth.get("authorization_token"),
           "rendering_authorized":auth.get("rendering_authorized"),"holdout100":auth.get("holdout100")})

    audit_sha=sha256_file(audit_path) if audit_path.is_file() else None
    inventory_sha=sha256_file(inventory_path) if inventory_path.is_file() else None
    check("m2_audit_and_inventory_sha_exact",
          audit_sha==EXPECTED_M2_AUDIT_SHA and inventory_sha==EXPECTED_M2_INVENTORY_SHA,
          {"audit_expected":EXPECTED_M2_AUDIT_SHA,"audit_actual":audit_sha,
           "inventory_expected":EXPECTED_M2_INVENTORY_SHA,"inventory_actual":inventory_sha})

    audit=read_json(audit_path) if audit_path.is_file() else {}
    check("m2_integrity_audit_pass_exact",
          audit.get("verdict")=="D3_A3_M2_RECONSTRUCTION_EVIDENCE_AUDIT_PASS"
          and audit.get("checks_passed")==11 and audit.get("checks_failed")==0
          and audit.get("verified_cases")==100
          and audit.get("aggregate_result_sha256")==EXPECTED_M2_RESULT_SHA
          and audit.get("artifact_inventory_sha256")==EXPECTED_M2_INVENTORY_SHA
          and audit.get("holdout100")=="SEALED",
          {"verdict":audit.get("verdict"),"checks_passed":audit.get("checks_passed"),
           "checks_failed":audit.get("checks_failed"),"verified_cases":audit.get("verified_cases"),
           "aggregate_result_sha256":audit.get("aggregate_result_sha256"),
           "artifact_inventory_sha256":audit.get("artifact_inventory_sha256"),
           "holdout100":audit.get("holdout100")})

    inventory=read_json(inventory_path) if inventory_path.is_file() else {}
    inv_rows=inventory.get("artifacts",[])
    expected_ids=[x["id"] for x in m2_contract.get("inputs",{}).get("cases",[])]
    inv_ids=[x.get("case_id") for x in inv_rows]
    inventory_header_ok=(
      inventory.get("stage")=="R2.10-D3-A3-M2-ARTIFACT-INVENTORY"
      and inventory.get("aggregate_result_sha256")==EXPECTED_M2_RESULT_SHA
      and inventory.get("case_count")==EXPECTED_CASES
      and inventory.get("holdout100")=="SEALED"
      and len(inv_rows)==EXPECTED_CASES
      and inv_ids==expected_ids
    )
    check("m2_inventory_exact100_ordered_identity",inventory_header_ok,{
      "stage":inventory.get("stage"),"case_count":inventory.get("case_count"),
      "row_count":len(inv_rows),"same_order":inv_ids==expected_ids
    })

    failures=[]
    total_bytes=0
    for row in inv_rows:
        rel=row.get("artifact_relative_path")
        p=(m2_root/rel).resolve() if rel else None
        reasons=[]
        if p is None or not p.is_file():
            reasons.append("missing")
            actual_sha=None
            actual_bytes=None
        else:
            if not is_within(p,m2_root): reasons.append("outside_m2_root")
            actual_sha=sha256_file(p)
            actual_bytes=p.stat().st_size
            total_bytes+=actual_bytes
            if actual_sha!=row.get("artifact_sha256"): reasons.append("sha256")
            if actual_bytes!=row.get("artifact_bytes"): reasons.append("bytes")
        if reasons:
            failures.append({"case_id":row.get("case_id"),"reasons":reasons,
                             "actual_sha256":actual_sha,"actual_bytes":actual_bytes})
    check("exact100_reconstruction_artifacts_rehashed",
          len(inv_rows)==EXPECTED_CASES and not failures,
          {"verified":len(inv_rows)-len(failures),"failure_count":len(failures),
           "failures":failures[:20],"total_artifact_bytes":total_bytes})

    git_blob=None
    try:
        git_blob=subprocess.run(["git","hash-object",str(renderer)],capture_output=True,text=True,check=True,timeout=30).stdout.strip()
    except Exception as e:
        git_blob=f"ERROR:{type(e).__name__}:{e}"
    check("historical_renderer_blob_exact",git_blob==EXPECTED_RENDERER_BLOB,{
      "renderer":str(renderer),"expected":EXPECTED_RENDERER_BLOB,"actual":git_blob})

    blender_ver=None
    try:
        q=subprocess.run([str(blender),"--version"],capture_output=True,text=True,check=True,timeout=30)
        blender_ver=(q.stdout.strip().splitlines() or [""])[0]
    except Exception as e:
        blender_ver=f"ERROR:{type(e).__name__}:{e}"
    check("blender_family_exact",isinstance(blender_ver,str) and blender_ver.startswith("Blender 5.2"),{
      "blender":str(blender),"version_line":blender_ver,"required_prefix":"Blender 5.2"})

    check("frozen_view_set_exact",
          len(VIEW_IDS)==EXPECTED_VIEWS and len(set(VIEW_IDS))==EXPECTED_VIEWS
          and VIEW_IDS==[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)],
          {"views":VIEW_IDS,"count":len(VIEW_IDS),"expected_pngs":EXPECTED_PNGS})

    existing=[]
    if planned.exists():
        existing=[str(p) for p in planned.rglob("*") if p.is_file() or p.is_dir()][:20]
    check("planned_render_output_root_empty",not existing,{"path":str(planned),"existing":existing})

    disk_target=planned if planned.exists() else planned.parent
    free=shutil.disk_usage(disk_target).free
    check("free_disk_floor",free>=EXPECTED_DISK_FLOOR,{
      "path":str(disk_target),"free_bytes":free,"floor_bytes":EXPECTED_DISK_FLOOR})

    check("governance_boundaries_closed",
          auth.get("rendering_authorized") is False
          and auth.get("scoring_authorized") is False
          and auth.get("review_authorized") is False
          and auth.get("d3_b_authorized") is False
          and auth.get("holdout100")=="SEALED",
          {"rendering_authorized":auth.get("rendering_authorized"),
           "scoring_authorized":auth.get("scoring_authorized"),
           "review_authorized":auth.get("review_authorized"),
           "d3_b_authorized":auth.get("d3_b_authorized"),
           "holdout100":auth.get("holdout100")})

    failed=[x for x in checks if not x["pass"]]
    result={
      "stage":STAGE,
      "status":"COMPLETE",
      "verdict":PASS_VERDICT if not failed else "D3_A3_M3_ZERO_RENDER_PREFLIGHT_FAIL",
      "checks_passed":len(checks)-len(failed),
      "checks_failed":len(failed),
      "check_count":len(checks),
      "checks":checks,
      "case_count":EXPECTED_CASES,
      "views_per_case":EXPECTED_VIEWS,
      "expected_png_count":EXPECTED_PNGS,
      "rendering_performed":False,
      "geometry_inspection_performed":False,
      "scoring_performed":False,
      "review_performed":False,
      "holdout_accessed":False,
      "holdout100":"SEALED"
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
    return 0 if not failed else 2

if __name__=="__main__":
    raise SystemExit(main())
