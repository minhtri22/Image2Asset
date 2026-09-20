from __future__ import annotations
import argparse, hashlib, json, struct
from pathlib import Path

STAGE="R2.10-D1-EVIDENCE-AUDIT"
EXPECTED_AGG_SHA="613e24f284fa24a2a327674bfdb005088c5849f6d33d98fe297ee74867b31178"
EXPECTED_CONTRACT_SHA="256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d"
EXPECTED_PREFLIGHT_SHA="be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e"
EXPECTED_PARTIAL_SHA="54a65c66db5fd9720d8ac20b6946e44838c3537ce430850fed7a54bd7dd97a6b"
EXPECTED_F1_SHA="38b1600bca022d427f5eb3e9ccba06dc09a83bc908c98c746fab887fbce2a7df"
EXPECTED_REPLAY_SHA="fe2a56a3c387432f156fd5192576dbde0e664f3137c6f875830e7388953ce07d"
EXPECTED_REPLAY_ARTIFACT_SHA="7358fd634a1840145fb2e3bbeac7bd2fe039b07840576530b294b0fcfb919e87"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
AUTH_TOKEN="R2.10-D1-RESUME95-fe2a56a3"
EXPECTED_TRIPOSR_COMMIT="4feebafc0d09fb7006deec09d25a978b03e793de"
EXPECTED_TORCH="2.13.0+xpu"
EXPECTED_DEVICE="Intel(R) Arc(TM) 140V GPU (16GB)"
RESOLVED_ORIGINAL=[
 "022_windex_bottle__v00","022_windex_bottle__v02",
 "022_windex_bottle__v04","022_windex_bottle__v06"
]
REPLAY_CASE="022_windex_bottle__v08"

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

def glb_header(p:Path)->dict:
    with p.open("rb") as f:
        h=f.read(12)
    require(len(h)==12,f"GLB header short: {p}")
    magic,version,declared=struct.unpack("<4sII",h)
    actual=p.stat().st_size
    require(magic==b"glTF",f"GLB magic invalid: {p}")
    require(version==2,f"GLB version invalid: {p}: {version}")
    require(declared==actual,f"GLB declared length mismatch: {p}: {declared}!={actual}")
    return {"version":version,"bytes":actual}

def validate_resume_runtime(ev:dict,cid:str):
    pre=ev.get("pre_resume_runtime_probe",{})
    require(pre.get("python")=="3.12.10",f"pre runtime Python drift: {cid}")
    require(pre.get("torch")==EXPECTED_TORCH,f"pre runtime Torch drift: {cid}")
    require(pre.get("xpu_available") is True and pre.get("xpu_count",0)>=1,f"pre runtime XPU unavailable: {cid}")
    require(pre.get("xpu_name")==EXPECTED_DEVICE,f"pre runtime device drift: {cid}")
    wr=ev.get("worker_result_runtime",{})
    require(wr.get("device_requested")=="xpu",f"worker device drift: {cid}")
    require(wr.get("mc_resolution")==256,f"mc resolution drift: {cid}")
    require(wr.get("chunk_size")==4096,f"chunk size drift: {cid}")
    require(wr.get("repo_head")==EXPECTED_TRIPOSR_COMMIT,f"TripoSR commit drift: {cid}")
    require(wr.get("torch")==EXPECTED_TORCH,f"worker Torch drift: {cid}")
    require(wr.get("xpu_available") is True,f"worker XPU unavailable: {cid}")
    require(wr.get("device_name")==EXPECTED_DEVICE,f"worker device drift: {cid}")

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--aggregate",default=str(root/"r2_10_d1_resume95_result.json"))
    ap.add_argument("--contract",default=str(root/"contracts/r2_10_d1_reconstruction_execution.json"))
    ap.add_argument("--manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--partial",default=str(root/"r2_10_d1_reconstruction_result.json"))
    ap.add_argument("--f1-report",default=str(root/"r2_10_d1_f1_failure_forensics.json"))
    ap.add_argument("--replay-report",default=str(root/"r2_10_d1_f1_replay_result.json"))
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d1_resume95_authorization.json"))
    ap.add_argument("--output-root",default=r"D:\I2A\r2_10_d1_reconstruction")
    ap.add_argument("--replay-output-root",default=r"D:\I2A\r2_10_d1_f1_retry")
    ap.add_argument("--out",default=str(root/"r2_10_d1_complete_evidence_audit.json"))
    a=ap.parse_args()

    aggregate=Path(a.aggregate).resolve(); contractp=Path(a.contract).resolve()
    manifestp=Path(a.manifest).resolve(); partial=Path(a.partial).resolve()
    f1=Path(a.f1_report).resolve(); replayp=Path(a.replay_report).resolve()
    authp=Path(a.authorization).resolve(); outroot=Path(a.output_root).resolve()
    replayroot=Path(a.replay_output_root).resolve(); out=Path(a.out).resolve()

    checks=[]
    def ck(name,fn):
        try:
            val=fn()
            checks.append({"check":name,"status":"PASS","detail":val})
            return val
        except Exception as e:
            checks.append({"check":name,"status":"FAIL","error":str(e)})
            return None

    ck("aggregate_sha",lambda: (verify_hash(aggregate,EXPECTED_AGG_SHA,"aggregate") or EXPECTED_AGG_SHA))
    agg=read_json(aggregate)
    def aggregate_contract():
        require(agg.get("stage")=="R2.10-D1-RESUME95","aggregate stage mismatch")
        require(agg.get("status")=="COMPLETE","aggregate not COMPLETE")
        require(agg.get("verdict")=="D1_RECONSTRUCTION_COMPLETE_100_OF_100","aggregate verdict mismatch")
        require(agg.get("case_count_expected")==100 and agg.get("success_count")==100 and agg.get("failed_count")==0,"aggregate counts mismatch")
        require(agg.get("resolved_prior_count")==5 and agg.get("resume_target_count")==95,"aggregate split mismatch")
        require(agg.get("contract_sha256")==EXPECTED_CONTRACT_SHA,"aggregate contract SHA mismatch")
        require(agg.get("preflight_report_sha256")==EXPECTED_PREFLIGHT_SHA,"aggregate preflight SHA mismatch")
        require(agg.get("original_partial_aggregate_sha256")==EXPECTED_PARTIAL_SHA,"aggregate partial SHA mismatch")
        require(agg.get("f1_report_sha256")==EXPECTED_F1_SHA,"aggregate F1 SHA mismatch")
        require(agg.get("replay_report_sha256")==EXPECTED_REPLAY_SHA,"aggregate replay SHA mismatch")
        require(agg.get("authorization_token")==AUTH_TOKEN,"aggregate token mismatch")
        g=agg.get("governance",{})
        require(all(g.get(k) is False for k in [
          "blender_processing_performed","dino_scoring_performed","xfeat_scoring_performed",
          "review_labels_accessed","gt_utility_metrics_accessed",
          "threshold_selection_performed","holdout_accessed"
        ]),"aggregate governance violation")
        return {"success_count":100,"failed_count":0}
    ck("aggregate_contract",aggregate_contract)

    ck("contract_sha",lambda: (verify_hash(contractp,EXPECTED_CONTRACT_SHA,"contract") or EXPECTED_CONTRACT_SHA))
    ck("manifest_sha",lambda: (verify_hash(manifestp,EXPECTED_MANIFEST_SHA,"manifest") or EXPECTED_MANIFEST_SHA))
    ck("partial_sha",lambda: (verify_hash(partial,EXPECTED_PARTIAL_SHA,"partial") or EXPECTED_PARTIAL_SHA))
    ck("f1_sha",lambda: (verify_hash(f1,EXPECTED_F1_SHA,"F1 report") or EXPECTED_F1_SHA))
    ck("replay_sha",lambda: (verify_hash(replayp,EXPECTED_REPLAY_SHA,"replay report") or EXPECTED_REPLAY_SHA))

    contract=read_json(contractp); manifest=read_json(manifestp); replay=read_json(replayp); auth=read_json(authp)
    cases=contract["inputs"]["cases"]
    ordered_ids=[c["id"] for c in cases]
    expected_map={c["id"]:c for c in cases}
    manifest_map={c["id"]:c for c in manifest.get("cases",[])}
    agg_rows=agg.get("cases",[])
    agg_map={r["case_id"]:r for r in agg_rows}

    def set_identity():
        require(len(cases)==100 and len(ordered_ids)==len(set(ordered_ids)),"contract IDs invalid")
        require(len(manifest_map)==100,"manifest case count invalid")
        require([r["case_id"] for r in agg_rows]==ordered_ids,"aggregate order/IDs mismatch")
        require(len(agg_map)==100,"aggregate IDs not unique")
        for cid in ordered_ids:
            require(cid in manifest_map,f"manifest missing {cid}")
            c=expected_map[cid]; m=manifest_map[cid]
            require(c["input_png"]==m["input_png"] and c["png_sha256"]==m["png_sha256"],f"manifest identity mismatch: {cid}")
        return {"case_count":100}
    ck("case_set_identity",set_identity)

    def auth_consumed():
        require(auth.get("status")=="CONSUMED_COMPLETE_PENDING_AUDIT","resume auth not consumed")
        require(auth.get("authorized") is False,"resume auth still active")
        c=auth.get("consumed",{})
        require(c.get("aggregate_report_sha256")==EXPECTED_AGG_SHA,"consumed aggregate SHA mismatch")
        require(c.get("further_execution_authorized") is False,"further execution remains authorized")
        return auth.get("status")
    ck("resume_authorization_consumed",auth_consumed)

    artifacts=[]; total_bytes=0
    # Source input identity for all 100.
    for cid in ordered_ids:
        c=expected_map[cid]
        inp=(manifestp.parent/c["input_png"]).resolve()
        try:
            verify_hash(inp,c["png_sha256"],f"input {cid}")
        except Exception as e:
            checks.append({"check":f"input:{cid}","status":"FAIL","error":str(e)})
            continue
        checks.append({"check":f"input:{cid}","status":"PASS"})

    # Four original successes.
    for cid in RESOLVED_ORIGINAL:
        try:
            row=agg_map[cid]
            require(row.get("status")=="ORIGINAL_SUCCESS",f"aggregate original status mismatch: {cid}")
            evp=outroot/cid/"D1_CASE.json"; ev=read_json(evp)
            require(ev.get("status")=="SUCCESS",f"original evidence not SUCCESS: {cid}")
            require(ev.get("input_sha256")==expected_map[cid]["png_sha256"],f"original input SHA mismatch: {cid}")
            art=Path(ev["artifact_path"]).resolve()
            ah=sha256_file(art)
            require(ah==ev.get("artifact_sha256")==row.get("artifact_sha256"),f"original artifact SHA mismatch: {cid}")
            hdr=glb_header(art); total_bytes+=hdr["bytes"]
            artifacts.append({"case_id":cid,"artifact_sha256":ah,"bytes":hdr["bytes"],"provenance":"ORIGINAL_SUCCESS"})
            checks.append({"check":f"artifact:{cid}","status":"PASS"})
        except Exception as e:
            checks.append({"check":f"artifact:{cid}","status":"FAIL","error":str(e)})

    # Replay-resolved success.
    try:
        row=agg_map[REPLAY_CASE]
        require(row.get("status")=="REPLAY_RESOLVED_SUCCESS" and row.get("attempt_number")==2,"aggregate replay row invalid")
        require(replay.get("status")=="SUCCESS" and replay.get("case_id")==REPLAY_CASE and replay.get("attempt_number")==2,"replay report invalid")
        require(replay.get("input_sha256")==expected_map[REPLAY_CASE]["png_sha256"],"replay input mismatch")
        require(replay.get("artifact_sha256")==EXPECTED_REPLAY_ARTIFACT_SHA,"replay artifact SHA record mismatch")
        art=Path(replay["artifact_path"]).resolve()
        require(art.is_relative_to(replayroot),"replay artifact outside replay root")
        verify_hash(art,EXPECTED_REPLAY_ARTIFACT_SHA,"replay artifact")
        hdr=glb_header(art); total_bytes+=hdr["bytes"]
        require(row.get("artifact_sha256")==EXPECTED_REPLAY_ARTIFACT_SHA,"aggregate replay artifact mismatch")
        artifacts.append({"case_id":REPLAY_CASE,"artifact_sha256":EXPECTED_REPLAY_ARTIFACT_SHA,"bytes":hdr["bytes"],"provenance":"REPLAY_RESOLVED_SUCCESS"})
        checks.append({"check":f"artifact:{REPLAY_CASE}","status":"PASS"})
    except Exception as e:
        checks.append({"check":f"artifact:{REPLAY_CASE}","status":"FAIL","error":str(e)})

    # 95 resume cases.
    resume_ids=[cid for cid in ordered_ids if cid not in RESOLVED_ORIGINAL+[REPLAY_CASE]]
    require(len(resume_ids)==95,"resume ID count internal error")
    for cid in resume_ids:
        try:
            row=agg_map[cid]
            require(row.get("status")=="RESUMED_SUCCESS",f"aggregate resume status mismatch: {cid}")
            evp=outroot/cid/"D1_RESUME_CASE.json"; ev=read_json(evp)
            require(ev.get("status")=="SUCCESS",f"resume evidence not SUCCESS: {cid}")
            require(ev.get("input_sha256")==expected_map[cid]["png_sha256"],f"resume input SHA mismatch: {cid}")
            require(ev.get("authorization_token")==AUTH_TOKEN,f"resume token mismatch: {cid}")
            require(ev.get("contract_sha256")==EXPECTED_CONTRACT_SHA,f"resume contract mismatch: {cid}")
            require(ev.get("preflight_report_sha256")==EXPECTED_PREFLIGHT_SHA,f"resume preflight mismatch: {cid}")
            validate_resume_runtime(ev,cid)
            art=Path(ev["artifact_path"]).resolve()
            ah=sha256_file(art)
            require(ah==ev.get("artifact_sha256")==row.get("artifact_sha256"),f"resume artifact SHA mismatch: {cid}")
            hdr=glb_header(art); total_bytes+=hdr["bytes"]
            artifacts.append({"case_id":cid,"artifact_sha256":ah,"bytes":hdr["bytes"],"provenance":"RESUME_SUCCESS"})
            checks.append({"check":f"artifact:{cid}","status":"PASS"})
        except Exception as e:
            checks.append({"check":f"artifact:{cid}","status":"FAIL","error":str(e)})

    # Canonical ordered artifact set digest.
    artmap={x["case_id"]:x for x in artifacts}
    artifact_set_sha=None
    if len(artmap)==100:
        payload="".join(f"{cid}\0{artmap[cid]['artifact_sha256']}\n" for cid in ordered_ids).encode("utf-8")
        artifact_set_sha=hashlib.sha256(payload).hexdigest()

    failed=[x for x in checks if x.get("status")!="PASS"]
    verdict="D1_RECONSTRUCTION_EVIDENCE_AUDIT_PASS" if not failed and len(artmap)==100 else "D1_RECONSTRUCTION_EVIDENCE_AUDIT_FAIL"
    report={
      "stage":STAGE,
      "status":"COMPLETE",
      "verdict":verdict,
      "aggregate_report_sha256":EXPECTED_AGG_SHA,
      "case_count_expected":100,
      "artifact_count_verified":len(artmap),
      "artifact_hash_unique_count":len({x["artifact_sha256"] for x in artifacts}),
      "artifact_total_bytes":total_bytes,
      "artifact_set_sha256":artifact_set_sha,
      "checks_passed":sum(1 for x in checks if x.get("status")=="PASS"),
      "checks_failed":len(failed),
      "failed_checks":failed,
      "artifacts":artifacts,
      "governance":{"model_loaded":False,"reconstruction_performed":False,"blender":False,
                    "dino_scoring":False,"xfeat_scoring":False,"review_labels":False,
                    "gt_utility":False,"threshold_selection":False,"holdout_accessed":False},
      "d1_close_eligible":verdict=="D1_RECONSTRUCTION_EVIDENCE_AUDIT_PASS",
      "downstream_scoring_authorized":False
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,
                      "artifact_count_verified":len(artmap),
                      "artifact_set_sha256":artifact_set_sha,
                      "checks_failed":len(failed),
                      "report":str(out),"report_sha256":sha256_file(out),
                      "d1_close_eligible":report["d1_close_eligible"],
                      "downstream_scoring_authorized":False},indent=2))
    return 0 if report["d1_close_eligible"] else 3

if __name__=="__main__":
    raise SystemExit(main())
