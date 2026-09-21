from __future__ import annotations
import argparse,bisect,csv,hashlib,json,math,subprocess
from pathlib import Path

STAGE="R2.10-D2-D-NORMALIZATION-AUDIT"
EXPECTED_RESULT_SHA="3a014da7344231a01959df4fbd4cf7bc579f3c969ef8bb545b7bd80d08fab9f5"
EXPECTED_DINO_RANK_CSV_SHA="462d72ffe84bcd5fe10a7300827633c773b7efe180e087af0f93f7500da552d0"
EXPECTED_DINO_RANK_SET_SHA="2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212"
EXPECTED_XFEAT_RANK_CSV_SHA="c33bb6d713ee72b5ef32f60d56dd51e47e3622264c49359ee8af90fc18025a2e"
EXPECTED_XFEAT_RANK_SET_SHA="a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3"
EXPECTED_PROV_SHA="5c01dfceb4e4341b7a9598b20fb6f6732be33ecd25daad2efa3024d6c2d52ab2"
EXPECTED_D2B_AUDIT_SHA="491e893e9d9ec4e07d4d15e1cc38b7976c30c2b53b46bde281db28c524285660"
EXPECTED_D2C_AUDIT_SHA="d97a7c93cf60b6b3f9c2ace9b6f1785bcfbc24efa5a4718f7742033094d3da6d"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_DINO_RAW_CSV_SHA="9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93"
EXPECTED_DINO_RAW_SET_SHA="e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88"
EXPECTED_XFEAT_RAW_CSV_SHA="473b29fb8757771f6327021ed1c21b7e1ff9750209175692cdb4e700c9aef16b"
EXPECTED_XFEAT_RAW_SET_SHA="6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82"
EXPECTED_ECDF_BLOB="3459bf51b8c0656e831902909ea5e7d86f9647e2"
EXPECTED_CASES=100
EXPECTED_REF_ROWS=120
EXPECTED_DINO_MIN=0.0
EXPECTED_DINO_MAX=0.975
EXPECTED_XFEAT_MIN=0.0
EXPECTED_XFEAT_MAX=1.0

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def require(x:bool,msg:str):
    if not x: raise RuntimeError(msg)

def git_blob(repo:Path,p:Path)->str:
    q=subprocess.run(["git","-C",str(repo),"hash-object",str(p)],capture_output=True,text=True)
    if q.returncode!=0: raise RuntimeError(q.stderr)
    return q.stdout.strip()

def raw_score_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['score']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def rank_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['ecdf_rank']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def independent_midrank(ref:list[float],s:float)->float:
    if not math.isfinite(s): raise ValueError("non-finite score")
    lower=bisect.bisect_left(ref,s)
    upper=bisect.bisect_right(ref,s)
    return (lower + 0.5*(upper-lower))/len(ref)

def load_csv(p:Path)->list[dict]:
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--result",default=str(root/"r2_10_d2_d_ecdf_result.json"))
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_d_ecdf_authorization.json"))
    ap.add_argument("--d2-b-audit",default=str(root/"r2_10_d2_b_dino_integrity_audit.json"))
    ap.add_argument("--d2-c-audit",default=str(root/"r2_10_d2_c_xfeat_integrity_audit.json"))
    ap.add_argument("--fresh-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--dino-raw",default=str(root/"r2_10_d2_b_dino_raw_scores.csv"))
    ap.add_argument("--xfeat-raw",default=str(root/"r2_10_d2_c_xfeat_raw_scores.csv"))
    ap.add_argument("--ecdf-reference",default=str(root/"evidence/r2_10_a/ECDF_REFERENCE.json"))
    ap.add_argument("--dino-rank",default=str(root/"r2_10_d2_d_dino_rank.csv"))
    ap.add_argument("--xfeat-rank",default=str(root/"r2_10_d2_d_xfeat_rank.csv"))
    ap.add_argument("--provenance",default=str(root/"r2_10_d2_d_ecdf_provenance.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_d_ecdf_integrity_audit.json"))
    a=ap.parse_args()

    resultp=Path(a.result).resolve(); authp=Path(a.authorization).resolve()
    bAudit=Path(a.d2_b_audit).resolve(); cAudit=Path(a.d2_c_audit).resolve()
    manifestp=Path(a.fresh_manifest).resolve(); dinorawp=Path(a.dino_raw).resolve(); xrawp=Path(a.xfeat_raw).resolve()
    refp=Path(a.ecdf_reference).resolve(); drankp=Path(a.dino_rank).resolve(); xrankp=Path(a.xfeat_rank).resolve()
    provp=Path(a.provenance).resolve(); out=Path(a.out).resolve()

    checks=[]
    def ck(name,fn):
        try:
            detail=fn()
            checks.append({"check":name,"status":"PASS","detail":detail})
            return detail
        except Exception as e:
            checks.append({"check":name,"status":"FAIL","error":str(e)})
            return None

    def result_identity():
        require(resultp.exists() and sha256_file(resultp)==EXPECTED_RESULT_SHA,"D2-D result identity mismatch")
        r=read_json(resultp)
        require(r.get("stage")=="R2.10-D2-D" and r.get("status")=="COMPLETE","D2-D result stage/status mismatch")
        require(r.get("verdict")=="D2_D_FROZEN_ECDF_NORMALIZATION_PASS","D2-D verdict mismatch")
        require(r.get("case_count")==EXPECTED_CASES,"D2-D case count mismatch")
        require(r.get("d2_b_audit_sha256")==EXPECTED_D2B_AUDIT_SHA and r.get("d2_c_audit_sha256")==EXPECTED_D2C_AUDIT_SHA,"upstream audit binding mismatch")
        require(r.get("ecdf_reference_git_blob_sha")==EXPECTED_ECDF_BLOB,"ECDF blob field mismatch")
        require(r.get("dino_rank_csv_sha256")==EXPECTED_DINO_RANK_CSV_SHA and r.get("dino_rank_set_sha256")==EXPECTED_DINO_RANK_SET_SHA,"DINO rank artifact field mismatch")
        require(r.get("xfeat_rank_csv_sha256")==EXPECTED_XFEAT_RANK_CSV_SHA and r.get("xfeat_rank_set_sha256")==EXPECTED_XFEAT_RANK_SET_SHA,"XFeat rank artifact field mismatch")
        require(r.get("provenance_json_sha256")==EXPECTED_PROV_SHA,"provenance field mismatch")
        require(r.get("dino_rank_min")==EXPECTED_DINO_MIN and r.get("dino_rank_max")==EXPECTED_DINO_MAX,"DINO range field mismatch")
        require(r.get("xfeat_rank_min")==EXPECTED_XFEAT_MIN and r.get("xfeat_rank_max")==EXPECTED_XFEAT_MAX,"XFeat range field mismatch")
        require(r.get("joint_score_authorized") is False and r.get("label_evaluation_authorized") is False,"downstream unexpectedly authorized")
        g=r.get("governance",{})
        for k in ["ecdf_refit","joint_score_computed","combined_rank_table_created","review_labels","gt_utility","threshold_selection","holdout_accessed"]:
            require(g.get(k) is False,f"governance violation: {k}")
        return r
    result=ck("d2_d_result_identity",result_identity)

    def auth_consumed():
        require(authp.exists(),"D2-D authorization missing")
        q=read_json(authp)
        require(q.get("status")=="CONSUMED_PASS_PENDING_AUDIT","D2-D authorization not consumed")
        require(q.get("authorized") is False,"D2-D authorization still active")
        c=q.get("consumed",{})
        require(c.get("result_report_sha256")==EXPECTED_RESULT_SHA,"consumed result SHA mismatch")
        require(c.get("dino_rank_set_sha256")==EXPECTED_DINO_RANK_SET_SHA,"consumed DINO rank-set mismatch")
        require(c.get("xfeat_rank_set_sha256")==EXPECTED_XFEAT_RANK_SET_SHA,"consumed XFeat rank-set mismatch")
        require(c.get("further_rank_transform_authorized") is False,"further normalization still authorized")
        return q.get("status")
    ck("d2_d_authorization_consumed",auth_consumed)

    def upstream_audits():
        require(bAudit.exists() and sha256_file(bAudit)==EXPECTED_D2B_AUDIT_SHA,"D2-B audit identity mismatch")
        require(cAudit.exists() and sha256_file(cAudit)==EXPECTED_D2C_AUDIT_SHA,"D2-C audit identity mismatch")
        require(read_json(bAudit).get("verdict")=="D2_B_INDEPENDENT_RAW_DINO_SCORE_PLANE_AUDIT_PASS","D2-B audit not PASS")
        require(read_json(cAudit).get("verdict")=="D2_C_INDEPENDENT_RAW_XFEAT_PAIR_SCORE_AUDIT_PASS","D2-C audit not PASS")
        return {"d2_b":EXPECTED_D2B_AUDIT_SHA,"d2_c":EXPECTED_D2C_AUDIT_SHA}
    ck("upstream_independent_audits",upstream_audits)

    def artifact_hashes():
        for p,h,label in [
          (dinorawp,EXPECTED_DINO_RAW_CSV_SHA,"DINO raw CSV"),(xrawp,EXPECTED_XFEAT_RAW_CSV_SHA,"XFeat raw CSV"),
          (drankp,EXPECTED_DINO_RANK_CSV_SHA,"DINO rank CSV"),(xrankp,EXPECTED_XFEAT_RANK_CSV_SHA,"XFeat rank CSV"),
          (provp,EXPECTED_PROV_SHA,"D2-D provenance")]:
            require(p.exists(),f"{label} missing")
            require(sha256_file(p)==h,f"{label} SHA mismatch")
        return True
    ck("normalization_artifact_hashes",artifact_hashes)

    def manifest_identity():
        require(manifestp.exists() and sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest identity mismatch")
        m=read_json(manifestp); cases=m.get("cases",[])
        require(len(cases)==EXPECTED_CASES and len({c["id"] for c in cases})==EXPECTED_CASES,"fresh manifest scope mismatch")
        return m
    manifest=ck("fresh_manifest_identity",manifest_identity)

    def reference_identity():
        require(refp.exists(),"ECDF reference missing")
        require(git_blob(root,refp)==EXPECTED_ECDF_BLOB,"ECDF reference Git blob mismatch")
        r=read_json(refp)
        require(r.get("stage")=="R2.10-A" and r.get("candidate_id")=="PO-DINO-XFEAT-CONJ-v1","ECDF semantic identity mismatch")
        require(r.get("cdf_definition")=="(count(ref < s) + 0.5*count(ref == s))/120","ECDF definition mismatch")
        require(r.get("rows")==EXPECTED_REF_ROWS,"ECDF row field mismatch")
        require(r.get("labels_accessed") is False and r.get("holdout_accessed") is False and r.get("weights_fitted") is False and r.get("fresh_data_accessed") is False,"ECDF provenance governance mismatch")
        d=[float(x) for x in r["dino_reference_sorted"]]; x=[float(x) for x in r["xfeat_reference_sorted"]]
        for name,v in [("DINO",d),("XFeat",x)]:
            require(len(v)==EXPECTED_REF_ROWS,f"{name} reference length mismatch")
            require(all(math.isfinite(z) for z in v),f"{name} non-finite reference")
            require(v==sorted(v),f"{name} reference unsorted")
        require(independent_midrank(d,d[0]-1.0)==0.0,"below-min guard mismatch")
        require(independent_midrank(d,d[-1]+1.0)==1.0,"above-max guard mismatch")
        idx=EXPECTED_REF_ROWS//2; lo=bisect.bisect_left(d,d[idx]); hi=bisect.bisect_right(d,d[idx])
        require(independent_midrank(d,d[idx])==(lo+0.5*(hi-lo))/EXPECTED_REF_ROWS,"exact reference tie guard mismatch")
        synth=[0.0,1.0,1.0,1.0,2.0]
        require(independent_midrank(synth,1.0)==0.5,"synthetic duplicate tie mismatch")
        return {"json":r,"dino":d,"xfeat":x}
    refs=ck("frozen_ecdf_reference_and_math_guards",reference_identity)

    dino_raw=xfeat_raw=dino_rank=xfeat_rank=None
    try:
        dino_raw=load_csv(dinorawp); xfeat_raw=load_csv(xrawp); dino_rank=load_csv(drankp); xfeat_rank=load_csv(xrankp)
    except Exception as e:
        checks.append({"check":"csv_parse","status":"FAIL","error":str(e)})

    dino_max_diff=xfeat_max_diff=None
    if all(v is not None for v in [dino_raw,xfeat_raw,dino_rank,xfeat_rank,manifest,refs]):
        def plane_integrity(name,raw,rank,ref,expected_raw_set,expected_rank_set):
            require(len(raw)==EXPECTED_CASES and len(rank)==EXPECTED_CASES,f"{name} row count mismatch")
            cases=manifest["cases"]; ids=[c["id"] for c in cases]
            require([r["case_id"] for r in raw]==ids,f"{name} raw case order mismatch")
            require([r["case_id"] for r in rank]==ids,f"{name} rank case order mismatch")
            require(raw_score_digest(raw)==expected_raw_set,f"{name} raw score-set digest mismatch")
            require(rank_set_digest(rank)==expected_rank_set,f"{name} rank-set digest mismatch")
            required={"review_id","case_id","object_id","raw_score","ecdf_rank","outer_fold","best_view"}
            require(set(rank[0].keys())==required,f"{name} rank schema mismatch: {rank[0].keys()}")
            diffs=[]
            for rr,qr,c in zip(raw,rank,cases):
                cid=c["id"]
                require(rr["case_id"]==cid and qr["case_id"]==cid,f"{name} case mismatch: {cid}")
                require(qr["review_id"]==rr["review_id"]==cid,f"{name} review_id mismatch: {cid}")
                require(qr["object_id"]==rr["object_id"]==c["object_id"],f"{name} object mismatch: {cid}")
                require(qr["outer_fold"]==rr["outer_fold"]==c["object_id"],f"{name} outer_fold mismatch: {cid}")
                require(qr["best_view"]==rr["best_view"],f"{name} best_view mismatch: {cid}")
                require(qr["raw_score"]==rr["score"],f"{name} raw score string mismatch: {cid}")
                s=float(rr["score"]); require(math.isfinite(s),f"{name} non-finite raw score: {cid}")
                expected=independent_midrank(ref,s)
                require(qr["ecdf_rank"]==repr(expected),f"{name} exact rank string mismatch: {cid}")
                got=float(qr["ecdf_rank"]); require(math.isfinite(got) and 0.0<=got<=1.0,f"{name} rank out of bounds: {cid}")
                diffs.append(abs(got-expected))
            return {"max_abs_diff":max(diffs) if diffs else 0.0,
                    "rank_min":min(float(r["ecdf_rank"]) for r in rank),
                    "rank_max":max(float(r["ecdf_rank"]) for r in rank),
                    "rank_set_sha256":rank_set_digest(rank)}
        dres=plane_integrity("DINO",dino_raw,dino_rank,refs["dino"],EXPECTED_DINO_RAW_SET_SHA,EXPECTED_DINO_RANK_SET_SHA)
        xres=plane_integrity("XFeat",xfeat_raw,xfeat_rank,refs["xfeat"],EXPECTED_XFEAT_RAW_SET_SHA,EXPECTED_XFEAT_RANK_SET_SHA)
        dino_max_diff=dres["max_abs_diff"]; xfeat_max_diff=xres["max_abs_diff"]
        def combined_check():
            require(dres["max_abs_diff"]==0.0 and xres["max_abs_diff"]==0.0,"rank recompute mismatch")
            require(dres["rank_min"]==EXPECTED_DINO_MIN and dres["rank_max"]==EXPECTED_DINO_MAX,"DINO recomputed range mismatch")
            require(xres["rank_min"]==EXPECTED_XFEAT_MIN and xres["rank_max"]==EXPECTED_XFEAT_MAX,"XFeat recomputed range mismatch")
            return {"dino":dres,"xfeat":xres}
        ck("independent_200_rank_recompute",combined_check)

    def provenance():
        p=read_json(provp)
        require(p.get("stage")=="R2.10-D2-D" and p.get("purpose")=="frozen_ecdf_normalization_only","provenance stage/purpose mismatch")
        require(p.get("candidate_id")=="PO-DINO-XFEAT-CONJ-v1","candidate identity mismatch")
        require(p.get("ecdf_reference_git_blob_sha")==EXPECTED_ECDF_BLOB,"provenance ECDF blob mismatch")
        require(p.get("cdf_definition")=="(count(ref < s) + 0.5*count(ref == s))/120","provenance formula mismatch")
        require(p.get("reference_rows_per_specialist")==EXPECTED_REF_ROWS and p.get("case_count")==EXPECTED_CASES,"provenance scope mismatch")
        require(p.get("fresh_manifest_sha256")==EXPECTED_MANIFEST_SHA,"provenance manifest mismatch")
        require(p.get("dino_raw_csv_sha256")==EXPECTED_DINO_RAW_CSV_SHA and p.get("dino_raw_score_set_sha256")==EXPECTED_DINO_RAW_SET_SHA,"DINO provenance binding mismatch")
        require(p.get("xfeat_raw_csv_sha256")==EXPECTED_XFEAT_RAW_CSV_SHA and p.get("xfeat_raw_score_set_sha256")==EXPECTED_XFEAT_RAW_SET_SHA,"XFeat provenance binding mismatch")
        require(p.get("dino_rank_csv_sha256")==EXPECTED_DINO_RANK_CSV_SHA and p.get("dino_rank_set_sha256")==EXPECTED_DINO_RANK_SET_SHA,"DINO rank provenance mismatch")
        require(p.get("xfeat_rank_csv_sha256")==EXPECTED_XFEAT_RANK_CSV_SHA and p.get("xfeat_rank_set_sha256")==EXPECTED_XFEAT_RANK_SET_SHA,"XFeat rank provenance mismatch")
        for k in ["ecdf_refit","joint_score_computed","combined_rank_table_created","labels_accessed","gt_utility_accessed","threshold_selection","holdout_accessed"]:
            require(p.get(k) is False,f"provenance governance violation: {k}")
        return True
    ck("normalization_provenance",provenance)

    failed=[x for x in checks if x.get("status")!="PASS"]
    verdict="D2_D_INDEPENDENT_FROZEN_ECDF_NORMALIZATION_AUDIT_PASS" if not failed else "D2_D_INDEPENDENT_FROZEN_ECDF_NORMALIZATION_AUDIT_FAIL"
    report={
      "stage":STAGE,"status":"COMPLETE","verdict":verdict,
      "d2_d_result_sha256":EXPECTED_RESULT_SHA,
      "ecdf_reference_git_blob_sha":EXPECTED_ECDF_BLOB,
      "case_count_expected":EXPECTED_CASES,
      "dino_case_count_verified":len(dino_rank) if dino_rank is not None else 0,
      "xfeat_case_count_verified":len(xfeat_rank) if xfeat_rank is not None else 0,
      "dino_rank_csv_sha256":EXPECTED_DINO_RANK_CSV_SHA,
      "dino_rank_set_sha256":EXPECTED_DINO_RANK_SET_SHA if verdict.endswith("_PASS") else None,
      "xfeat_rank_csv_sha256":EXPECTED_XFEAT_RANK_CSV_SHA,
      "xfeat_rank_set_sha256":EXPECTED_XFEAT_RANK_SET_SHA if verdict.endswith("_PASS") else None,
      "dino_max_rank_abs_diff":dino_max_diff,
      "xfeat_max_rank_abs_diff":xfeat_max_diff,
      "checks_passed":sum(x.get("status")=="PASS" for x in checks),"checks_failed":len(failed),
      "failed_checks":failed,
      "governance":{"model_loaded":False,"raw_specialist_scoring_performed":False,
                    "d2_d_runner_imported":False,"ecdf_refit":False,
                    "combined_rank_table_created":False,"joint_score_computed":False,
                    "review_labels":False,"gt_utility":False,"threshold_selection":False,"holdout_accessed":False},
      "d2_d_close_eligible":verdict=="D2_D_INDEPENDENT_FROZEN_ECDF_NORMALIZATION_AUDIT_PASS",
      "joint_score_authorized":False,"label_evaluation_authorized":False
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,
                      "dino_case_count_verified":report["dino_case_count_verified"],
                      "xfeat_case_count_verified":report["xfeat_case_count_verified"],
                      "dino_rank_set_sha256":report["dino_rank_set_sha256"],
                      "xfeat_rank_set_sha256":report["xfeat_rank_set_sha256"],
                      "dino_max_rank_abs_diff":dino_max_diff,"xfeat_max_rank_abs_diff":xfeat_max_diff,
                      "checks_failed":report["checks_failed"],"report":str(out),"report_sha256":sha256_file(out),
                      "d2_d_close_eligible":report["d2_d_close_eligible"],
                      "joint_score_authorized":False},indent=2))
    return 0 if report["d2_d_close_eligible"] else 3

if __name__=="__main__":
    raise SystemExit(main())
