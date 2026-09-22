from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path

STAGE="R2.10-D3-A3-M2-INTEGRITY"
PASS_VERDICT="D3_A3_M2_RECONSTRUCTION_EVIDENCE_AUDIT_PASS"
EXPECTED_RESULT_SHA="e6c1905cf48e7b4707bfaa6cfa01286409b8b4de89525d7acb3d9d306e92e2ef"
EXPECTED_PREFLIGHT_SHA="5c89c79e71e86423019eabfcfc135fba69e79bd791e949e8e780ab893337ab77"
EXPECTED_CONTRACT_BLOB="1a3c49749e6339629df3d892bbae1009f73ad19e"
EXPECTED_AUTH_TOKEN="R2.10-D3-A3-M2-E-5c89c79e"
EXPECTED_FIRST_START_HEAD="e4a754760d0bdc8789fc39a809913f79d81da09c"

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def is_hex64(s)->bool:
    return isinstance(s,str) and re.fullmatch(r"[0-9a-f]{64}",s) is not None

def is_within(child:Path,parent:Path)->bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--contract",required=True)
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction")
    ap.add_argument("--out",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_integrity_audit.json")
    ap.add_argument("--inventory-out",default=r"D:\I2A\r2_10_d3_a3_m2_reconstruction\m2_reconstruction_artifact_inventory.json")
    a=ap.parse_args()

    contract_path=Path(a.contract).resolve()
    root=Path(a.output_root).resolve()
    out=Path(a.out).resolve()
    inventory_out=Path(a.inventory_out).resolve()
    result_path=root/"m2_reconstruction_result.json"
    marker_path=root/"attempt_started.json"

    checks=[]
    def check(name,ok,detail):
        checks.append({"name":name,"pass":bool(ok),"detail":detail})

    result_sha=sha256_file(result_path) if result_path.is_file() else None
    check("aggregate_result_sha256_exact",result_sha==EXPECTED_RESULT_SHA,{
      "expected":EXPECTED_RESULT_SHA,"actual":result_sha
    })

    result=read_json(result_path) if result_path.is_file() else {}
    header_ok=(
      result.get("stage")=="R2.10-D3-A3-M2-EXECUTION"
      and result.get("status")=="COMPLETE"
      and result.get("verdict")=="D3_A3_M2_RECONSTRUCTION_COMPLETE_100_OF_100"
      and result.get("case_count_expected")==100
      and result.get("success_count")==100
      and result.get("failed_count")==0
      and result.get("preflight_sha256")==EXPECTED_PREFLIGHT_SHA
      and result.get("m2_contract_git_blob")==EXPECTED_CONTRACT_BLOB
      and result.get("authorization_token")==EXPECTED_AUTH_TOKEN
    )
    check("aggregate_header_counts_and_bindings_exact",header_ok,{
      "stage":result.get("stage"),"status":result.get("status"),"verdict":result.get("verdict"),
      "case_count_expected":result.get("case_count_expected"),"success_count":result.get("success_count"),
      "failed_count":result.get("failed_count"),"preflight_sha256":result.get("preflight_sha256"),
      "m2_contract_git_blob":result.get("m2_contract_git_blob"),"authorization_token":result.get("authorization_token")
    })

    agg_gov=result.get("governance",{})
    agg_closed=all(agg_gov.get(k) is False for k in (
      "blender_processing_performed","rendering_performed","dino_scoring_performed",
      "xfeat_scoring_performed","review_labels_accessed","gt_utility_metrics_accessed",
      "threshold_selection_performed","holdout_accessed"))
    check("aggregate_downstream_boundaries_closed",agg_closed,agg_gov)

    marker=read_json(marker_path) if marker_path.is_file() else {}
    marker_ok=(
      marker.get("stage")=="R2.10-D3-A3-M2-EXECUTION"
      and marker.get("authorization_token")==EXPECTED_AUTH_TOKEN
      and marker.get("preflight_sha256")==EXPECTED_PREFLIGHT_SHA
      and marker.get("m2_contract_git_blob")==EXPECTED_CONTRACT_BLOB
      and marker.get("input_case_count")==100
      and marker.get("repo_head_at_first_start")==EXPECTED_FIRST_START_HEAD
      and marker.get("logical_attempt")==1
      and marker.get("resume_hash_valid_successes_only") is True
      and marker.get("retry_after_explicit_failure_requires_separate_adjudication") is True
    )
    check("same_logical_attempt_marker_exact",marker_ok,{
      "marker_sha256":sha256_file(marker_path) if marker_path.is_file() else None,
      "stage":marker.get("stage"),"authorization_token":marker.get("authorization_token"),
      "preflight_sha256":marker.get("preflight_sha256"),"m2_contract_git_blob":marker.get("m2_contract_git_blob"),
      "input_case_count":marker.get("input_case_count"),"repo_head_at_first_start":marker.get("repo_head_at_first_start"),
      "logical_attempt":marker.get("logical_attempt")
    })

    contract=read_json(contract_path)
    expected_cases=contract.get("inputs",{}).get("cases",[])
    expected_ids=[c["id"] for c in expected_cases]
    expected_by_id={c["id"]:c for c in expected_cases}
    result_cases=result.get("cases",[])
    result_ids=[c.get("case_id") for c in result_cases]
    exact_order=(len(expected_ids)==100 and len(result_ids)==100 and result_ids==expected_ids)
    check("exact100_ordered_case_identity",exact_order,{
      "contract_count":len(expected_ids),"result_count":len(result_ids),
      "same_order":result_ids==expected_ids,
      "missing":sorted(set(expected_ids)-set(result_ids))[:20],
      "extra":sorted(set(result_ids)-set(expected_ids))[:20]
    })

    aggregate_rows_ok=(
      len(result_cases)==100
      and all(c.get("status")=="SUCCESS" for c in result_cases)
      and all(is_hex64(c.get("artifact_sha256")) for c in result_cases)
      and len({c.get("case_id") for c in result_cases})==100
    )
    check("aggregate_exact100_success_rows",aggregate_rows_ok,{
      "rows":len(result_cases),
      "success_rows":sum(1 for c in result_cases if c.get("status")=="SUCCESS"),
      "unique_case_ids":len({c.get("case_id") for c in result_cases}),
      "valid_artifact_hash_rows":sum(1 for c in result_cases if is_hex64(c.get("artifact_sha256")))
    })

    expected_dirs=set(expected_ids)
    actual_dirs={p.name for p in root.iterdir() if p.is_dir()} if root.is_dir() else set()
    check("exact100_case_directory_set",actual_dirs==expected_dirs,{
      "expected_count":len(expected_dirs),"actual_count":len(actual_dirs),
      "missing":sorted(expected_dirs-actual_dirs)[:20],
      "extra":sorted(actual_dirs-expected_dirs)[:20]
    })

    aggregate_by_id={c["case_id"]:c for c in result_cases if c.get("case_id")}
    failures=[]
    inventory=[]
    evidence_success=0
    artifact_success=0
    case_boundary_success=0
    attempt_count_ones=0

    for cid in expected_ids:
        frozen=expected_by_id[cid]
        aggregate_row=aggregate_by_id.get(cid)
        case_root=root/cid
        ev_path=case_root/"M2_CASE.json"
        if aggregate_row is None:
            failures.append({"case_id":cid,"reason":"missing_aggregate_row"})
            continue
        if not ev_path.is_file():
            failures.append({"case_id":cid,"reason":"missing_M2_CASE"})
            continue
        try:
            ev=read_json(ev_path)
        except Exception as e:
            failures.append({"case_id":cid,"reason":"case_evidence_parse","error":str(e)})
            continue

        reasons=[]
        if ev.get("stage")!="R2.10-D3-A3-M2-EXECUTION": reasons.append("stage")
        if ev.get("case_id")!=cid: reasons.append("case_id")
        if ev.get("status")!="SUCCESS": reasons.append("status")
        if ev.get("attempt_count")!=1: reasons.append("attempt_count")
        if ev.get("input_sha256")!=frozen.get("png_sha256"): reasons.append("input_sha256")
        if ev.get("preflight_sha256")!=EXPECTED_PREFLIGHT_SHA: reasons.append("preflight_sha256")
        if ev.get("m2_contract_git_blob")!=EXPECTED_CONTRACT_BLOB: reasons.append("m2_contract_git_blob")
        if ev.get("authorization_token")!=EXPECTED_AUTH_TOKEN: reasons.append("authorization_token")

        art_path=Path(ev.get("artifact_path","")).resolve() if ev.get("artifact_path") else None
        if art_path is None or not art_path.is_file():
            reasons.append("artifact_missing")
            artifact_sha=None
            artifact_bytes=None
        else:
            if not is_within(art_path,case_root):
                reasons.append("artifact_path_outside_case_root")
            artifact_sha=sha256_file(art_path)
            artifact_bytes=art_path.stat().st_size
            if artifact_sha!=ev.get("artifact_sha256"): reasons.append("artifact_vs_case_evidence_sha")
            if artifact_sha!=aggregate_row.get("artifact_sha256"): reasons.append("artifact_vs_aggregate_sha")
            if artifact_bytes<=0: reasons.append("artifact_empty")

        gov=ev.get("governance",{})
        case_closed=all(gov.get(k) is False for k in (
          "blender_processing_performed","rendering_performed","scoring_performed",
          "review_labels_accessed","gt_utility_metrics_accessed","holdout_accessed"))
        if not case_closed: reasons.append("case_governance_boundary")

        if not reasons:
            evidence_success+=1
            artifact_success+=1
            case_boundary_success+=1
            attempt_count_ones+=1
            worker_result=case_root/"reconstruction"/"result.json"
            inventory.append({
              "case_id":cid,
              "input_sha256":ev.get("input_sha256"),
              "attempt_count":ev.get("attempt_count"),
              "case_evidence_relative_path":str(ev_path.relative_to(root)).replace("\\","/"),
              "case_evidence_sha256":sha256_file(ev_path),
              "artifact_relative_path":str(art_path.relative_to(root)).replace("\\","/"),
              "artifact_sha256":artifact_sha,
              "artifact_bytes":artifact_bytes,
              "aggregate_artifact_sha256":aggregate_row.get("artifact_sha256"),
              "worker_result_relative_path":str(worker_result.relative_to(root)).replace("\\","/") if worker_result.is_file() else None,
              "worker_result_sha256":sha256_file(worker_result) if worker_result.is_file() else None,
              "adapter_runtime_ms":ev.get("adapter_runtime_ms"),
              "worker_seed":ev.get("worker_seed"),
              "worker_warnings":ev.get("worker_warnings",[])
            })
        else:
            failures.append({"case_id":cid,"reason":",".join(reasons)})

    check("exact100_case_evidence_success",evidence_success==100 and not failures,{
      "verified":evidence_success,"failure_count":len(failures),"failures":failures[:20]
    })
    check("exact100_artifacts_rehashed",artifact_success==100 and len(inventory)==100,{
      "verified":artifact_success,"inventory_count":len(inventory)
    })
    check("all_case_attempt_counts_equal_one",attempt_count_ones==100,{
      "count":attempt_count_ones,"expected":100
    })
    check("all_case_downstream_boundaries_closed",case_boundary_success==100,{
      "count":case_boundary_success,"expected":100
    })

    inventory_doc={
      "stage":"R2.10-D3-A3-M2-ARTIFACT-INVENTORY",
      "status":"FROZEN_BY_AGGREGATE_RESULT_SHA_AND_INDEPENDENTLY_REHASHED",
      "aggregate_result_sha256":EXPECTED_RESULT_SHA,
      "preflight_sha256":EXPECTED_PREFLIGHT_SHA,
      "m2_contract_git_blob":EXPECTED_CONTRACT_BLOB,
      "authorization_token":EXPECTED_AUTH_TOKEN,
      "case_count":len(inventory),
      "artifacts":inventory,
      "holdout100":"SEALED"
    }
    inventory_out.parent.mkdir(parents=True,exist_ok=True)
    inventory_out.write_text(json.dumps(inventory_doc,indent=2)+"\n",encoding="utf-8")
    inventory_sha=sha256_file(inventory_out)

    failed=[x for x in checks if not x["pass"]]
    verdict=PASS_VERDICT if not failed else "D3_A3_M2_RECONSTRUCTION_EVIDENCE_AUDIT_FAIL"
    report={
      "stage":STAGE,
      "status":"COMPLETE",
      "verdict":verdict,
      "checks_passed":len(checks)-len(failed),
      "checks_failed":len(failed),
      "check_count":len(checks),
      "checks":checks,
      "verified_cases":len(inventory),
      "aggregate_result_sha256":result_sha,
      "attempt_marker_sha256":sha256_file(marker_path) if marker_path.is_file() else None,
      "artifact_inventory":str(inventory_out),
      "artifact_inventory_sha256":inventory_sha,
      "visual_inspection_performed":False,
      "model_inference_performed":False,
      "reconstruction_performed":False,
      "rendering_performed":False,
      "scoring_performed":False,
      "review_performed":False,
      "holdout_accessed":False,
      "holdout100":"SEALED"
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0 if not failed else 2

if __name__=="__main__":
    raise SystemExit(main())
