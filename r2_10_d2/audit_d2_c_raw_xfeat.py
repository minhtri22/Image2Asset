from __future__ import annotations
import argparse,csv,hashlib,json,math
from collections import defaultdict
from pathlib import Path

STAGE="R2.10-D2-C-PAIR-SCORE-AUDIT"
EXPECTED_RESULT_SHA="9334aedf51548c979c8f79240723af8a45aac0cc88978478ca8b78d77235c7be"
EXPECTED_PAIR_CSV_SHA="d9c868f04f560e6c87fc9774c5fa16dd350819c973dc11dbab4de1f27adc2df6"
EXPECTED_DIAG_CSV_SHA="ba0b46b70fa60d3459d06aa176607389304bf2d808d979e9144c1b6f3048072a"
EXPECTED_SCORE_CSV_SHA="473b29fb8757771f6327021ed1c21b7e1ff9750209175692cdb4e700c9aef16b"
EXPECTED_PROV_SHA="03177c0b343e04c79251a27223b1ec82887480c18cc1d1d1a543b4991572f2da"
EXPECTED_PAIR_SET_SHA="29027c8699a757b5f396a60413d143f62b5a63bdbe82cd76cbb322a6f4e80dbe"
EXPECTED_SCORE_SET_SHA="6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82"
EXPECTED_C0_SHA="8ef6dbbc70aa5ffaff322bf2e2d795407cbc39536cd621af5930361cc571f8e1"
EXPECTED_ADAPTER_BLOB="7b7468f2ca03aa1cd333907d73887c76533cfc5e"
EXPECTED_RENDER_SET_SHA="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_ARTIFACT_SET_SHA="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0"
EXPECTED_DINO_SET_SHA="e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88"
EXPECTED_XFEAT_COMMIT="e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
EXPECTED_XFEAT_WEIGHT="9da942e9c7406b8add3746bf98d4b1840233cd92"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
EXPECTED_PAIRS=2600
EXPECTED_LOW_MATCH_CASES=12
TOL=2e-15
VIEW_IDS={f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1)
          if not (x==0 and y==0 and z==0)}

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def require(x:bool,msg:str):
    if not x: raise RuntimeError(msg)

def pair_set_digest(rows:list[dict])->str:
    keys=["case_id","view_id","source_keypoints","render_keypoints","mutual_matches","median_match_cosine"]
    payload="".join("\0".join(str(r[k]) for k in keys)+"\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def score_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['score']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def coverage_sym(nm:int,ns:int,nr:int)->float:
    if nm<=0 or ns<=0 or nr<=0: return 0.0
    return float(nm)/math.sqrt(float(ns)*float(nr))

def view_score(nm:int,ns:int,nr:int,med:float)->float:
    if nm<=0: return 0.0
    return coverage_sym(nm,ns,nr)*med

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--result",default=str(root/"r2_10_d2_c_xfeat_result.json"))
    ap.add_argument("--pair-csv",default=str(root/"r2_10_d2_c_xfeat_pairs.csv"))
    ap.add_argument("--diagnostic-csv",default=str(root/"r2_10_d2_c_xfeat_pair_scores.csv"))
    ap.add_argument("--score-csv",default=str(root/"r2_10_d2_c_xfeat_raw_scores.csv"))
    ap.add_argument("--provenance",default=str(root/"r2_10_d2_c_xfeat_raw_scores.csv.provenance.json"))
    ap.add_argument("--fresh-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_c_xfeat_authorization.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_c_xfeat_integrity_audit.json"))
    a=ap.parse_args()

    resultp=Path(a.result).resolve(); pairp=Path(a.pair_csv).resolve()
    diagp=Path(a.diagnostic_csv).resolve(); scorep=Path(a.score_csv).resolve()
    provp=Path(a.provenance).resolve(); manifestp=Path(a.fresh_manifest).resolve()
    authp=Path(a.authorization).resolve(); out=Path(a.out).resolve()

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
        require(resultp.exists(),"D2-C result missing")
        require(sha256_file(resultp)==EXPECTED_RESULT_SHA,"D2-C result SHA mismatch")
        r=read_json(resultp)
        require(r.get("stage")=="R2.10-D2-C" and r.get("status")=="COMPLETE","D2-C result stage/status mismatch")
        require(r.get("verdict")=="D2_C_RAW_XFEAT_SCORING_PASS","D2-C verdict mismatch")
        require(r.get("case_count")==EXPECTED_CASES and r.get("views_per_case")==EXPECTED_VIEWS and r.get("pair_rows")==EXPECTED_PAIRS,"D2-C scope mismatch")
        require(r.get("c0_report_sha256")==EXPECTED_C0_SHA,"C0 binding mismatch")
        require(r.get("qualified_adapter_git_blob_sha")==EXPECTED_ADAPTER_BLOB,"adapter binding mismatch")
        require(r.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"render binding mismatch")
        require(r.get("fresh_manifest_sha256")==EXPECTED_MANIFEST_SHA,"manifest binding mismatch")
        require(r.get("artifact_set_sha256")==EXPECTED_ARTIFACT_SET_SHA,"artifact binding mismatch")
        require(r.get("raw_dino_score_set_sha256")==EXPECTED_DINO_SET_SHA,"DINO-plane binding mismatch")
        require(r.get("pair_csv_sha256")==EXPECTED_PAIR_CSV_SHA and r.get("diagnostic_csv_sha256")==EXPECTED_DIAG_CSV_SHA,"pair artifact field mismatch")
        require(r.get("raw_score_csv_sha256")==EXPECTED_SCORE_CSV_SHA and r.get("provenance_json_sha256")==EXPECTED_PROV_SHA,"score artifact field mismatch")
        require(r.get("raw_pair_set_sha256")==EXPECTED_PAIR_SET_SHA,"pair-set field mismatch")
        require(r.get("raw_xfeat_score_set_sha256")==EXPECTED_SCORE_SET_SHA,"score-set field mismatch")
        require(r.get("low_match_case_count")==EXPECTED_LOW_MATCH_CASES,"low-match count field mismatch")
        require(r.get("rank_transform_authorized") is False and r.get("joint_score_authorized") is False and r.get("label_evaluation_authorized") is False,"downstream unexpectedly authorized")
        g=r.get("governance",{})
        for k in ["case_censoring","selective_retry","ecdf_applied","xfeat_rank_computed","dino_rank_computed",
                  "joint_score_computed","review_labels","gt_utility","threshold_selection","holdout_accessed"]:
            require(g.get(k) is False,f"governance violation: {k}")
        return r
    result=ck("d2_c_result_identity",result_identity)

    def auth_consumed():
        require(authp.exists(),"D2-C authorization missing")
        q=read_json(authp)
        require(q.get("status")=="CONSUMED_PASS_PENDING_AUDIT","D2-C authorization not consumed")
        require(q.get("authorized") is False,"D2-C authorization still active")
        c=q.get("consumed",{})
        require(c.get("result_report_sha256")==EXPECTED_RESULT_SHA,"consumed result SHA mismatch")
        require(c.get("raw_pair_set_sha256")==EXPECTED_PAIR_SET_SHA,"consumed pair-set SHA mismatch")
        require(c.get("raw_xfeat_score_set_sha256")==EXPECTED_SCORE_SET_SHA,"consumed score-set SHA mismatch")
        require(c.get("further_xfeat_scoring_authorized") is False,"further XFeat scoring remains authorized")
        return q.get("status")
    ck("d2_c_authorization_consumed",auth_consumed)

    def artifact_identity():
        for p,h,label in [
            (pairp,EXPECTED_PAIR_CSV_SHA,"pair CSV"),(diagp,EXPECTED_DIAG_CSV_SHA,"diagnostic CSV"),
            (scorep,EXPECTED_SCORE_CSV_SHA,"score CSV"),(provp,EXPECTED_PROV_SHA,"provenance")]:
            require(p.exists(),f"{label} missing")
            require(sha256_file(p)==h,f"{label} SHA mismatch")
        return {"pair_csv":EXPECTED_PAIR_CSV_SHA,"diagnostic_csv":EXPECTED_DIAG_CSV_SHA,
                "score_csv":EXPECTED_SCORE_CSV_SHA,"provenance":EXPECTED_PROV_SHA}
    ck("raw_artifact_hashes",artifact_identity)

    def manifest_identity():
        require(manifestp.exists(),"fresh manifest missing")
        require(sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest SHA mismatch")
        m=read_json(manifestp); cases=m.get("cases",[])
        require(len(cases)==EXPECTED_CASES and len({c["id"] for c in cases})==EXPECTED_CASES,"fresh manifest scope mismatch")
        return m
    manifest=ck("fresh_manifest_identity",manifest_identity)

    pair_rows=diag_rows=score_rows=None
    try:
        with pairp.open(encoding="utf-8-sig",newline="") as f: pair_rows=list(csv.DictReader(f))
        with diagp.open(encoding="utf-8-sig",newline="") as f: diag_rows=list(csv.DictReader(f))
        with scorep.open(encoding="utf-8-sig",newline="") as f: score_rows=list(csv.DictReader(f))
    except Exception as e:
        checks.append({"check":"csv_parse","status":"FAIL","error":str(e)})

    recomputed_scores=[]
    low_match_count=None
    max_cov_diff=max_view_diff=None
    case_score_diff=None
    best_view_mismatch=metadata_mismatch=0
    if pair_rows is not None and diag_rows is not None and score_rows is not None and manifest:
        def pair_and_formula_integrity():
            nonlocal recomputed_scores,low_match_count,max_cov_diff,max_view_diff,case_score_diff,best_view_mismatch,metadata_mismatch
            cases=manifest["cases"]; case_ids=[c["id"] for c in cases]
            require(len(pair_rows)==EXPECTED_PAIRS,"pair row count mismatch")
            require(len(diag_rows)==EXPECTED_PAIRS,"diagnostic row count mismatch")
            require(len(score_rows)==EXPECTED_CASES,"score row count mismatch")
            require(len({(r["case_id"],r["view_id"]) for r in pair_rows})==EXPECTED_PAIRS,"duplicate pair key")
            require(len({r["case_id"] for r in pair_rows})==EXPECTED_CASES,"pair case count mismatch")
            require([r["case_id"] for r in score_rows]==case_ids,"score case order mismatch")

            diag_by={(r["case_id"],r["view_id"]):r for r in diag_rows}
            require(len(diag_by)==EXPECTED_PAIRS,"duplicate diagnostic key")
            by=defaultdict(list)
            max_cov_diff=0.0; max_view_diff=0.0
            for r in pair_rows:
                cid=r["case_id"]; vid=r["view_id"]
                require(cid in set(case_ids),"unexpected pair case")
                require(vid in VIEW_IDS,f"unexpected view: {cid}/{vid}")
                ns=int(r["source_keypoints"]); nr=int(r["render_keypoints"]); nm=int(r["mutual_matches"])
                require(min(ns,nr,nm)>=0,f"negative count: {cid}/{vid}")
                require(nm<=min(ns,nr),f"mutual matches exceeds keypoints: {cid}/{vid}")
                if nm>0:
                    require(r["median_match_cosine"] not in ("",None),f"missing median: {cid}/{vid}")
                    med=float(r["median_match_cosine"])
                    require(math.isfinite(med) and -1.000001<=med<=1.000001,f"invalid median: {cid}/{vid}")
                else:
                    med=0.0
                cov=coverage_sym(nm,ns,nr); vs=view_score(nm,ns,nr,med)
                d=diag_by.get((cid,vid)); require(d is not None,f"missing diagnostic: {cid}/{vid}")
                require(d["review_id"]==r["review_id"] and d["object_id"]==r["object_id"],f"diagnostic metadata mismatch: {cid}/{vid}")
                dc=abs(float(d["coverage_sym"])-cov); dv=abs(float(d["view_score"])-vs)
                max_cov_diff=max(max_cov_diff,dc); max_view_diff=max(max_view_diff,dv)
                by[cid].append({"review_id":r["review_id"],"case_id":cid,"object_id":r["object_id"],
                                "view_id":vid,"source_keypoints":ns,"render_keypoints":nr,
                                "mutual_matches":nm,"median_match_cosine":med,
                                "coverage_sym":cov,"view_score":vs})
            require(max_cov_diff<=TOL,f"coverage recompute diff exceeded: {max_cov_diff}")
            require(max_view_diff<=TOL,f"view-score recompute diff exceeded: {max_view_diff}")

            low=0; recomputed_scores=[]; best_view_mismatch=0; metadata_mismatch=0; diffs=[]
            score_by={r["case_id"]:r for r in score_rows}
            require(len(score_by)==EXPECTED_CASES,"duplicate score case")
            obj_by={c["id"]:c["object_id"] for c in cases}
            for cid in case_ids:
                rr=by.get(cid,[])
                require(len(rr)==EXPECTED_VIEWS and {x["view_id"] for x in rr}==VIEW_IDS,f"{cid}: exact 26-view set mismatch")
                require(len({x["review_id"] for x in rr})==1 and len({x["object_id"] for x in rr})==1,f"{cid}: inconsistent pair metadata")
                best=sorted(rr,key=lambda x:(-x["view_score"],-x["mutual_matches"],-x["median_match_cosine"],x["view_id"]))[0]
                if max(x["mutual_matches"] for x in rr)<8: low+=1
                got=score_by[cid]
                if got["review_id"]!=cid or got["object_id"]!=obj_by[cid] or got["outer_fold"]!=obj_by[cid]:
                    metadata_mismatch+=1
                if got["best_view"]!=best["view_id"]: best_view_mismatch+=1
                diffs.append(abs(float(got["score"])-best["view_score"]))
                recomputed_scores.append({"case_id":cid,"score":got["score"],"recomputed_score":best["view_score"],"best_view":best["view_id"]})
            case_score_diff=max(diffs) if diffs else 0.0
            low_match_count=low
            require(case_score_diff<=TOL,f"case-score recompute diff exceeded: {case_score_diff}")
            require(best_view_mismatch==0,f"best-view mismatches: {best_view_mismatch}")
            require(metadata_mismatch==0,f"metadata mismatches: {metadata_mismatch}")
            require(low_match_count==EXPECTED_LOW_MATCH_CASES,f"low-match case count mismatch: {low_match_count}")
            require(len(recomputed_scores)==EXPECTED_CASES,"recomputed case count mismatch")
            return {"pair_rows":len(pair_rows),"case_rows":len(score_rows),"max_coverage_diff":max_cov_diff,
                    "max_view_score_diff":max_view_diff,"max_case_score_diff":case_score_diff,
                    "best_view_mismatches":best_view_mismatch,"metadata_mismatches":metadata_mismatch,
                    "low_match_case_count":low_match_count}
        ck("independent_pair_formula_case_recompute",pair_and_formula_integrity)

        def digests():
            pd=pair_set_digest(pair_rows); sd=score_set_digest(score_rows)
            require(pd==EXPECTED_PAIR_SET_SHA,f"pair-set digest mismatch: {pd}")
            require(sd==EXPECTED_SCORE_SET_SHA,f"score-set digest mismatch: {sd}")
            return {"raw_pair_set_sha256":pd,"raw_xfeat_score_set_sha256":sd}
        ck("raw_pair_and_score_digests",digests)

        def score_range():
            vals=[float(r["score"]) for r in score_rows]
            require(all(math.isfinite(v) for v in vals),"non-finite case score")
            require(min(vals)==result.get("score_min"),"score_min mismatch")
            require(max(vals)==result.get("score_max"),"score_max mismatch")
            return {"score_min":min(vals),"score_max":max(vals)}
        ck("raw_score_range",score_range)

    def provenance_integrity():
        p=read_json(provp)
        require(p.get("stage")=="R2.10-D2-C","provenance stage mismatch")
        require(p.get("candidate_id")=="PO-XFEAT-MVC-v1","candidate mismatch")
        require(p.get("c0_report_sha256")==EXPECTED_C0_SHA,"provenance C0 mismatch")
        require(p.get("qualified_adapter_git_blob_sha")==EXPECTED_ADAPTER_BLOB,"provenance adapter mismatch")
        require(p.get("fresh_manifest_sha256")==EXPECTED_MANIFEST_SHA,"provenance manifest mismatch")
        require(p.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"provenance render mismatch")
        require(p.get("raw_dino_score_set_sha256")==EXPECTED_DINO_SET_SHA,"provenance DINO binding mismatch")
        require(p.get("xfeat_repo_commit")==EXPECTED_XFEAT_COMMIT,"XFeat commit mismatch")
        require(p.get("xfeat_weight_git_blob_sha1")==EXPECTED_XFEAT_WEIGHT,"XFeat weight mismatch")
        require(p.get("top_k")==1024 and p.get("detection_threshold")==0.05 and p.get("device")=="cpu","XFeat settings mismatch")
        require(p.get("cases")==EXPECTED_CASES and p.get("views_per_case")==EXPECTED_VIEWS and p.get("pair_rows")==EXPECTED_PAIRS,"provenance scope mismatch")
        require(p.get("low_match_ge8_rule_role")=="diagnostic_only_no_censoring","low-match governance mismatch")
        require(p.get("low_match_case_count")==EXPECTED_LOW_MATCH_CASES,"provenance low-match count mismatch")
        require(p.get("labels_accessed_during_scoring") is False and p.get("gt_mesh_metrics_accessed") is False and p.get("holdout_accessed") is False,"forbidden data access in provenance")
        require(p.get("ecdf_applied") is False and p.get("rank_computed") is False and p.get("joint_score_computed") is False,"composition in provenance")
        require(p.get("pair_csv_sha256")==EXPECTED_PAIR_CSV_SHA and p.get("diagnostic_csv_sha256")==EXPECTED_DIAG_CSV_SHA and p.get("raw_score_csv_sha256")==EXPECTED_SCORE_CSV_SHA,"provenance artifact hashes mismatch")
        require(p.get("raw_pair_set_sha256")==EXPECTED_PAIR_SET_SHA and p.get("raw_xfeat_score_set_sha256")==EXPECTED_SCORE_SET_SHA,"provenance set hashes mismatch")
        return {"commit":p.get("xfeat_repo_commit"),"weight":p.get("xfeat_weight_git_blob_sha1"),
                "top_k":p.get("top_k"),"threshold":p.get("detection_threshold"),"device":p.get("device")}
    ck("xfeat_provenance",provenance_integrity)

    failed=[x for x in checks if x.get("status")!="PASS"]
    verdict="D2_C_INDEPENDENT_RAW_XFEAT_PAIR_SCORE_AUDIT_PASS" if not failed else "D2_C_INDEPENDENT_RAW_XFEAT_PAIR_SCORE_AUDIT_FAIL"
    report={
      "stage":STAGE,"status":"COMPLETE","verdict":verdict,
      "d2_c_result_sha256":EXPECTED_RESULT_SHA,
      "pair_csv_sha256":EXPECTED_PAIR_CSV_SHA,"diagnostic_csv_sha256":EXPECTED_DIAG_CSV_SHA,
      "raw_score_csv_sha256":EXPECTED_SCORE_CSV_SHA,"provenance_json_sha256":EXPECTED_PROV_SHA,
      "raw_pair_set_sha256":EXPECTED_PAIR_SET_SHA if verdict.endswith("_PASS") else None,
      "raw_xfeat_score_set_sha256":EXPECTED_SCORE_SET_SHA if verdict.endswith("_PASS") else None,
      "case_count_expected":EXPECTED_CASES,"case_count_verified":len(score_rows) if score_rows is not None else 0,
      "pair_rows_expected":EXPECTED_PAIRS,"pair_rows_verified":len(pair_rows) if pair_rows is not None else 0,
      "low_match_case_count_verified":low_match_count,
      "max_coverage_formula_abs_diff":max_cov_diff,
      "max_view_score_formula_abs_diff":max_view_diff,
      "max_case_score_abs_diff":case_score_diff,
      "best_view_mismatches":best_view_mismatch,
      "metadata_mismatches":metadata_mismatch,
      "checks_passed":sum(x.get("status")=="PASS" for x in checks),"checks_failed":len(failed),
      "failed_checks":failed,
      "governance":{"model_loaded":False,"xfeat_extraction_performed":False,"xfeat_scoring_performed":False,
                    "qualified_adapter_imported":False,"case_censoring":False,"selective_retry":False,
                    "ecdf_applied":False,"xfeat_rank_computed":False,"dino_rank_computed":False,
                    "joint_score_computed":False,"review_labels":False,"gt_utility":False,
                    "threshold_selection":False,"holdout_accessed":False},
      "d2_c_close_eligible":verdict=="D2_C_INDEPENDENT_RAW_XFEAT_PAIR_SCORE_AUDIT_PASS",
      "rank_transform_authorized":False,"joint_score_authorized":False,"label_evaluation_authorized":False
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,
                      "case_count_verified":report["case_count_verified"],"pair_rows_verified":report["pair_rows_verified"],
                      "low_match_case_count_verified":report["low_match_case_count_verified"],
                      "raw_pair_set_sha256":report["raw_pair_set_sha256"],
                      "raw_xfeat_score_set_sha256":report["raw_xfeat_score_set_sha256"],
                      "checks_failed":report["checks_failed"],"report":str(out),"report_sha256":sha256_file(out),
                      "d2_c_close_eligible":report["d2_c_close_eligible"],
                      "rank_transform_authorized":False,"joint_score_authorized":False},indent=2))
    return 0 if report["d2_c_close_eligible"] else 3

if __name__=="__main__":
    raise SystemExit(main())
