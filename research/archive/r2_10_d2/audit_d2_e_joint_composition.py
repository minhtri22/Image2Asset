from __future__ import annotations
import argparse,csv,hashlib,json,math
from pathlib import Path

STAGE="R2.10-D2-E-JOINT-AUDIT"
EXPECTED_RESULT_SHA="781f64cd8e98f5e0de2eec64adab42b62dce9414d3b07730d6fa8ddd1cab9cde"
EXPECTED_JOINT_CSV_SHA="4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66"
EXPECTED_JOINT_SCORE_SET_SHA="1eecdb59755745cda65bc015028367828b03a97538e769c4dcb67b0c2cef3831"
EXPECTED_JOINT_PLANE_SHA="cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520"
EXPECTED_PROV_SHA="32b9e29e5d25422931c647247c24416663e3aa07de1c1c4f5a9d1afb6db5b58a"
EXPECTED_D2D_AUDIT_SHA="5b3068b6cab1c8c870ea02d63a6b3ba4877496019daa2bc9881a4657e96bfbed"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_DINO_CSV_SHA="462d72ffe84bcd5fe10a7300827633c773b7efe180e087af0f93f7500da552d0"
EXPECTED_DINO_SET_SHA="2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212"
EXPECTED_XFEAT_CSV_SHA="c33bb6d713ee72b5ef32f60d56dd51e47e3622264c49359ee8af90fc18025a2e"
EXPECTED_XFEAT_SET_SHA="a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3"
EXPECTED_CASES=100
EXPECTED_JOINT_MIN=0.0
EXPECTED_JOINT_MAX=0.9333333333333333
EXPECTED_BOTTLENECK={"DINO":92,"XFEAT":7,"BOTH":1}
CANDIDATE_ID="PO-DINO-XFEAT-CONJ-v1"
COMPOSITION_RULE="joint_score=min(dino_rank,xfeat_rank)"

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def require(x:bool,msg:str):
    if not x: raise RuntimeError(msg)

def load_csv(p:Path)->list[dict]:
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def rank_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['ecdf_rank']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def joint_score_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['joint_score']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def joint_plane_digest(rows:list[dict])->str:
    payload="".join(
        f"{r['case_id']}\0{r['dino_rank']}\0{r['xfeat_rank']}\0{r['joint_score']}\0{r['bottleneck']}\n"
        for r in rows
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def independent_compose(dino_rank_str:str,xfeat_rank_str:str):
    d=float(dino_rank_str); x=float(xfeat_rank_str)
    require(math.isfinite(d) and 0.0<=d<=1.0,"DINO rank invalid")
    require(math.isfinite(x) and 0.0<=x<=1.0,"XFeat rank invalid")
    if d<x: return dino_rank_str,"DINO"
    if x<d: return xfeat_rank_str,"XFEAT"
    require(dino_rank_str==xfeat_rank_str,"equal numeric ranks have non-identical frozen strings")
    return dino_rank_str,"BOTH"

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--result",default=str(root/"r2_10_d2_e_joint_result.json"))
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_e_joint_authorization.json"))
    ap.add_argument("--d2-d-audit",default=str(root/"r2_10_d2_d_ecdf_integrity_audit.json"))
    ap.add_argument("--fresh-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--dino-rank",default=str(root/"r2_10_d2_d_dino_rank.csv"))
    ap.add_argument("--xfeat-rank",default=str(root/"r2_10_d2_d_xfeat_rank.csv"))
    ap.add_argument("--joint-csv",default=str(root/"r2_10_d2_e_joint_scores.csv"))
    ap.add_argument("--provenance",default=str(root/"r2_10_d2_e_joint_provenance.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_e_joint_integrity_audit.json"))
    a=ap.parse_args()

    resultp=Path(a.result).resolve(); authp=Path(a.authorization).resolve(); auditp=Path(a.d2_d_audit).resolve()
    manifestp=Path(a.fresh_manifest).resolve(); dinop=Path(a.dino_rank).resolve(); xfeatp=Path(a.xfeat_rank).resolve()
    jointp=Path(a.joint_csv).resolve(); provp=Path(a.provenance).resolve(); out=Path(a.out).resolve()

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
        require(resultp.exists() and sha256_file(resultp)==EXPECTED_RESULT_SHA,"D2-E result identity mismatch")
        r=read_json(resultp)
        require(r.get("stage")=="R2.10-D2-E" and r.get("status")=="COMPLETE","D2-E result stage/status mismatch")
        require(r.get("verdict")=="D2_E_DETERMINISTIC_CONJUNCTIVE_COMPOSITION_PASS","D2-E verdict mismatch")
        require(r.get("candidate_id")==CANDIDATE_ID and r.get("composition_rule")==COMPOSITION_RULE,"candidate/composition mismatch")
        require(r.get("d2_d_audit_sha256")==EXPECTED_D2D_AUDIT_SHA,"D2-D audit binding mismatch")
        require(r.get("case_count")==EXPECTED_CASES,"case count mismatch")
        require(r.get("dino_rank_set_sha256")==EXPECTED_DINO_SET_SHA and r.get("xfeat_rank_set_sha256")==EXPECTED_XFEAT_SET_SHA,"rank-set binding mismatch")
        require(r.get("joint_csv_sha256")==EXPECTED_JOINT_CSV_SHA,"joint CSV field mismatch")
        require(r.get("joint_score_set_sha256")==EXPECTED_JOINT_SCORE_SET_SHA,"joint score-set field mismatch")
        require(r.get("joint_plane_sha256")==EXPECTED_JOINT_PLANE_SHA,"joint-plane field mismatch")
        require(r.get("provenance_json_sha256")==EXPECTED_PROV_SHA,"provenance field mismatch")
        require(r.get("joint_score_min")==EXPECTED_JOINT_MIN and r.get("joint_score_max")==EXPECTED_JOINT_MAX,"joint range mismatch")
        require(r.get("bottleneck_counts")==EXPECTED_BOTTLENECK,"bottleneck counts mismatch")
        require(r.get("label_evaluation_authorized") is False and r.get("threshold_selection_authorized") is False and r.get("risk_budget_evaluation_authorized") is False,"downstream unexpectedly authorized")
        g=r.get("governance",{})
        for k in ["model_loaded","specialist_scoring_performed","ecdf_recomputed","alternate_fusion_searched",
                  "review_labels","gt_utility","threshold_selection","risk_budget_evaluation","holdout_accessed"]:
            require(g.get(k) is False,f"governance violation: {k}")
        return r
    result=ck("d2_e_result_identity",result_identity)

    def auth_consumed():
        require(authp.exists(),"D2-E authorization missing")
        q=read_json(authp)
        require(q.get("status")=="CONSUMED_PASS_PENDING_AUDIT","D2-E authorization not consumed")
        require(q.get("authorized") is False,"D2-E authorization still active")
        c=q.get("consumed",{})
        require(c.get("result_report_sha256")==EXPECTED_RESULT_SHA,"consumed result SHA mismatch")
        require(c.get("joint_score_set_sha256")==EXPECTED_JOINT_SCORE_SET_SHA,"consumed joint score-set mismatch")
        require(c.get("joint_plane_sha256")==EXPECTED_JOINT_PLANE_SHA,"consumed joint-plane mismatch")
        require(c.get("further_joint_composition_authorized") is False,"further composition remains authorized")
        return q.get("status")
    ck("d2_e_authorization_consumed",auth_consumed)

    def upstream_identity():
        require(auditp.exists() and sha256_file(auditp)==EXPECTED_D2D_AUDIT_SHA,"D2-D audit identity mismatch")
        a=read_json(auditp)
        require(a.get("verdict")=="D2_D_INDEPENDENT_FROZEN_ECDF_NORMALIZATION_AUDIT_PASS","D2-D audit not PASS")
        require(a.get("d2_d_close_eligible") is True,"D2-D not close eligible")
        return EXPECTED_D2D_AUDIT_SHA
    ck("d2_d_independent_audit",upstream_identity)

    def artifact_hashes():
        for p,h,label in [
          (dinop,EXPECTED_DINO_CSV_SHA,"DINO rank CSV"),(xfeatp,EXPECTED_XFEAT_CSV_SHA,"XFeat rank CSV"),
          (jointp,EXPECTED_JOINT_CSV_SHA,"joint CSV"),(provp,EXPECTED_PROV_SHA,"joint provenance")]:
            require(p.exists(),f"{label} missing")
            require(sha256_file(p)==h,f"{label} SHA mismatch")
        return True
    ck("joint_artifact_hashes",artifact_hashes)

    def manifest_identity():
        require(manifestp.exists() and sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest identity mismatch")
        m=read_json(manifestp); cases=m.get("cases",[])
        require(len(cases)==EXPECTED_CASES and len({c["id"] for c in cases})==EXPECTED_CASES,"fresh manifest scope mismatch")
        return m
    manifest=ck("fresh_manifest_identity",manifest_identity)

    drows=xrows=jrows=None
    try:
        drows=load_csv(dinop); xrows=load_csv(xfeatp); jrows=load_csv(jointp)
    except Exception as e:
        checks.append({"check":"csv_parse","status":"FAIL","error":str(e)})

    max_score_diff=None
    bottleneck_counts=None
    if all(v is not None for v in [drows,xrows,jrows,manifest]):
        def independent_joint_recompute():
            nonlocal max_score_diff,bottleneck_counts
            cases=manifest["cases"]; ids=[c["id"] for c in cases]
            require(len(drows)==len(xrows)==len(jrows)==EXPECTED_CASES,"plane row count mismatch")
            require(rank_set_digest(drows)==EXPECTED_DINO_SET_SHA,"DINO rank-set digest mismatch")
            require(rank_set_digest(xrows)==EXPECTED_XFEAT_SET_SHA,"XFeat rank-set digest mismatch")
            require([r["case_id"] for r in drows]==ids,"DINO order mismatch")
            require([r["case_id"] for r in xrows]==ids,"XFeat order mismatch")
            require([r["case_id"] for r in jrows]==ids,"joint order mismatch")
            require(set(jrows[0].keys())=={"review_id","case_id","object_id","dino_rank","xfeat_rank","joint_score","bottleneck","outer_fold"},"joint schema mismatch")

            counts={"DINO":0,"XFEAT":0,"BOTH":0}; diffs=[]
            for d,x,j,c in zip(drows,xrows,jrows,cases):
                cid=c["id"]
                require(d["case_id"]==x["case_id"]==j["case_id"]==cid,f"case mismatch: {cid}")
                require(d["review_id"]==x["review_id"]==j["review_id"]==cid,f"review mismatch: {cid}")
                require(d["object_id"]==x["object_id"]==j["object_id"]==c["object_id"],f"object mismatch: {cid}")
                require(d["outer_fold"]==x["outer_fold"]==j["outer_fold"]==c["object_id"],f"outer-fold mismatch: {cid}")
                require(j["dino_rank"]==d["ecdf_rank"],f"DINO rank string drift: {cid}")
                require(j["xfeat_rank"]==x["ecdf_rank"],f"XFeat rank string drift: {cid}")
                expected_score,expected_bottleneck=independent_compose(d["ecdf_rank"],x["ecdf_rank"])
                require(j["joint_score"]==expected_score,f"joint score string mismatch: {cid}")
                require(j["bottleneck"]==expected_bottleneck,f"bottleneck mismatch: {cid}")
                counts[expected_bottleneck]+=1
                diffs.append(abs(float(j["joint_score"])-min(float(d["ecdf_rank"]),float(x["ecdf_rank"]))))
            max_score_diff=max(diffs) if diffs else 0.0
            bottleneck_counts=counts
            require(max_score_diff==0.0,f"joint numeric recompute diff: {max_score_diff}")
            require(counts==EXPECTED_BOTTLENECK,f"bottleneck counts mismatch: {counts}")
            require(joint_score_set_digest(jrows)==EXPECTED_JOINT_SCORE_SET_SHA,"joint score-set digest mismatch")
            require(joint_plane_digest(jrows)==EXPECTED_JOINT_PLANE_SHA,"joint-plane digest mismatch")
            vals=[float(r["joint_score"]) for r in jrows]
            require(min(vals)==EXPECTED_JOINT_MIN and max(vals)==EXPECTED_JOINT_MAX,"joint range mismatch")
            return {"case_count":len(jrows),"max_joint_score_abs_diff":max_score_diff,
                    "bottleneck_counts":counts,"joint_score_min":min(vals),"joint_score_max":max(vals)}
        ck("independent_100_joint_recompute",independent_joint_recompute)

    def provenance_integrity():
        p=read_json(provp)
        require(p.get("stage")=="R2.10-D2-E" and p.get("purpose")=="deterministic_conjunctive_composition_only","provenance stage/purpose mismatch")
        require(p.get("candidate_id")==CANDIDATE_ID and p.get("composition_rule")==COMPOSITION_RULE,"provenance candidate/rule mismatch")
        require(p.get("fresh_manifest_sha256")==EXPECTED_MANIFEST_SHA and p.get("d2_d_audit_sha256")==EXPECTED_D2D_AUDIT_SHA,"provenance upstream mismatch")
        require(p.get("dino_rank_csv_sha256")==EXPECTED_DINO_CSV_SHA and p.get("dino_rank_set_sha256")==EXPECTED_DINO_SET_SHA,"DINO provenance binding mismatch")
        require(p.get("xfeat_rank_csv_sha256")==EXPECTED_XFEAT_CSV_SHA and p.get("xfeat_rank_set_sha256")==EXPECTED_XFEAT_SET_SHA,"XFeat provenance binding mismatch")
        require(p.get("joint_csv_sha256")==EXPECTED_JOINT_CSV_SHA and p.get("joint_score_set_sha256")==EXPECTED_JOINT_SCORE_SET_SHA and p.get("joint_plane_sha256")==EXPECTED_JOINT_PLANE_SHA,"joint provenance hash mismatch")
        require(p.get("case_count")==EXPECTED_CASES and p.get("joint_score_min")==EXPECTED_JOINT_MIN and p.get("joint_score_max")==EXPECTED_JOINT_MAX,"provenance scope/range mismatch")
        require(p.get("bottleneck_counts")==EXPECTED_BOTTLENECK,"provenance bottleneck mismatch")
        for k in ["model_loaded","specialist_scoring_performed","ecdf_recomputed","alternate_fusion_searched",
                  "labels_accessed","gt_utility_accessed","threshold_selection","risk_budget_evaluation","holdout_accessed"]:
            require(p.get(k) is False,f"provenance governance violation: {k}")
        return True
    ck("joint_provenance",provenance_integrity)

    failed=[x for x in checks if x.get("status")!="PASS"]
    verdict="D2_E_INDEPENDENT_CONJUNCTIVE_JOINT_AUDIT_PASS" if not failed else "D2_E_INDEPENDENT_CONJUNCTIVE_JOINT_AUDIT_FAIL"
    report={
      "stage":STAGE,"status":"COMPLETE","verdict":verdict,
      "d2_e_result_sha256":EXPECTED_RESULT_SHA,"case_count_expected":EXPECTED_CASES,
      "case_count_verified":len(jrows) if jrows is not None else 0,
      "joint_csv_sha256":EXPECTED_JOINT_CSV_SHA,
      "joint_score_set_sha256":EXPECTED_JOINT_SCORE_SET_SHA if verdict.endswith("_PASS") else None,
      "joint_plane_sha256":EXPECTED_JOINT_PLANE_SHA if verdict.endswith("_PASS") else None,
      "max_joint_score_abs_diff":max_score_diff,
      "bottleneck_counts_verified":bottleneck_counts,
      "checks_passed":sum(x.get("status")=="PASS" for x in checks),"checks_failed":len(failed),
      "failed_checks":failed,
      "governance":{"model_loaded":False,"specialist_scoring_performed":False,
                    "ecdf_recomputed":False,"d2_e_runner_imported":False,
                    "alternate_fusion_searched":False,"review_labels":False,"gt_utility":False,
                    "threshold_selection":False,"risk_budget_evaluation":False,"holdout_accessed":False},
      "d2_e_close_eligible":verdict=="D2_E_INDEPENDENT_CONJUNCTIVE_JOINT_AUDIT_PASS",
      "label_evaluation_authorized":False,"threshold_selection_authorized":False,
      "risk_budget_evaluation_authorized":False
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,"case_count_verified":report["case_count_verified"],
                      "joint_score_set_sha256":report["joint_score_set_sha256"],
                      "joint_plane_sha256":report["joint_plane_sha256"],
                      "max_joint_score_abs_diff":max_score_diff,
                      "bottleneck_counts_verified":bottleneck_counts,
                      "checks_failed":report["checks_failed"],"report":str(out),"report_sha256":sha256_file(out),
                      "d2_e_close_eligible":report["d2_e_close_eligible"],
                      "label_evaluation_authorized":False},indent=2))
    return 0 if report["d2_e_close_eligible"] else 3

if __name__=="__main__":
    raise SystemExit(main())
