from __future__ import annotations
import argparse,bisect,csv,hashlib,json,math,subprocess,time
from pathlib import Path

STAGE="R2.10-D2-D"
AUTH_TOKEN="R2.10-D2-D-d97a7c93"
EXPECTED_D2B_AUDIT_SHA="491e893e9d9ec4e07d4d15e1cc38b7976c30c2b53b46bde281db28c524285660"
EXPECTED_D2C_AUDIT_SHA="d97a7c93cf60b6b3f9c2ace9b6f1785bcfbc24efa5a4718f7742033094d3da6d"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_DINO_CSV_SHA="9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93"
EXPECTED_DINO_SET_SHA="e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88"
EXPECTED_XFEAT_CSV_SHA="473b29fb8757771f6327021ed1c21b7e1ff9750209175692cdb4e700c9aef16b"
EXPECTED_XFEAT_SET_SHA="6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82"
EXPECTED_ECDF_BLOB="3459bf51b8c0656e831902909ea5e7d86f9647e2"
EXPECTED_CASES=100
EXPECTED_REF_ROWS=120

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

def midrank_cdf(ref:list[float],s:float)->float:
    if not math.isfinite(s): raise ValueError("non-finite score")
    lo=bisect.bisect_left(ref,s)
    hi=bisect.bisect_right(ref,s)
    return (lo + 0.5*(hi-lo))/len(ref)

def rank_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['ecdf_rank']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def write_rank_csv(p:Path,raw_rows:list[dict],ref:list[float],cases:list[dict]):
    out=[]
    for raw,case in zip(raw_rows,cases):
        require(raw["case_id"]==case["id"],f"case order mismatch: {case['id']}")
        require(raw["review_id"]==case["id"],f"review_id mismatch: {case['id']}")
        require(raw["object_id"]==case["object_id"],f"object_id mismatch: {case['id']}")
        require(raw["outer_fold"]==case["object_id"],f"outer_fold mismatch: {case['id']}")
        s=float(raw["score"]); require(math.isfinite(s),f"non-finite raw score: {case['id']}")
        rank=midrank_cdf(ref,s)
        require(math.isfinite(rank) and 0.0<=rank<=1.0,f"rank out of bounds: {case['id']}")
        out.append({
          "review_id":raw["review_id"],"case_id":raw["case_id"],"object_id":raw["object_id"],
          "raw_score":raw["score"],"ecdf_rank":repr(rank),
          "outer_fold":raw["outer_fold"],"best_view":raw["best_view"]
        })
    with p.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_d_ecdf_authorization.json"))
    ap.add_argument("--d2-b-audit",default=str(root/"r2_10_d2_b_dino_integrity_audit.json"))
    ap.add_argument("--d2-c-audit",default=str(root/"r2_10_d2_c_xfeat_integrity_audit.json"))
    ap.add_argument("--fresh-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--dino-raw",default=str(root/"r2_10_d2_b_dino_raw_scores.csv"))
    ap.add_argument("--xfeat-raw",default=str(root/"r2_10_d2_c_xfeat_raw_scores.csv"))
    ap.add_argument("--ecdf-reference",default=str(root/"evidence/r2_10_a/ECDF_REFERENCE.json"))
    ap.add_argument("--dino-out",default=str(root/"r2_10_d2_d_dino_rank.csv"))
    ap.add_argument("--xfeat-out",default=str(root/"r2_10_d2_d_xfeat_rank.csv"))
    ap.add_argument("--provenance-out",default=str(root/"r2_10_d2_d_ecdf_provenance.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_d_ecdf_result.json"))
    a=ap.parse_args()

    authp=Path(a.authorization).resolve(); bAudit=Path(a.d2_b_audit).resolve(); cAudit=Path(a.d2_c_audit).resolve()
    manifestp=Path(a.fresh_manifest).resolve(); dinop=Path(a.dino_raw).resolve(); xfeatp=Path(a.xfeat_raw).resolve()
    refp=Path(a.ecdf_reference).resolve(); dinoout=Path(a.dino_out).resolve(); xfeatout=Path(a.xfeat_out).resolve()
    provout=Path(a.provenance_out).resolve(); out=Path(a.out).resolve()
    marker=root/"r2_10_d2_d_attempt_started.json"

    auth=read_json(authp)
    require(auth.get("status")=="AUTHORIZED_ONE_SHOT" and auth.get("authorized") is True,"D2-D authorization inactive")
    require(auth.get("authorization_token")==AUTH_TOKEN,"D2-D token mismatch")

    require(bAudit.exists() and sha256_file(bAudit)==EXPECTED_D2B_AUDIT_SHA,"D2-B audit identity mismatch")
    bj=read_json(bAudit); require(bj.get("verdict")=="D2_B_INDEPENDENT_RAW_DINO_SCORE_PLANE_AUDIT_PASS","D2-B audit not PASS")
    require(cAudit.exists() and sha256_file(cAudit)==EXPECTED_D2C_AUDIT_SHA,"D2-C audit identity mismatch")
    cj=read_json(cAudit); require(cj.get("verdict")=="D2_C_INDEPENDENT_RAW_XFEAT_PAIR_SCORE_AUDIT_PASS","D2-C audit not PASS")

    require(manifestp.exists() and sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest identity mismatch")
    fm=read_json(manifestp); cases=fm.get("cases",[])
    require(len(cases)==EXPECTED_CASES and len({c["id"] for c in cases})==EXPECTED_CASES,"fresh manifest scope mismatch")

    require(dinop.exists() and sha256_file(dinop)==EXPECTED_DINO_CSV_SHA,"DINO raw CSV SHA mismatch")
    require(xfeatp.exists() and sha256_file(xfeatp)==EXPECTED_XFEAT_CSV_SHA,"XFeat raw CSV SHA mismatch")
    with dinop.open(encoding="utf-8-sig",newline="") as f: dino_raw=list(csv.DictReader(f))
    with xfeatp.open(encoding="utf-8-sig",newline="") as f: xfeat_raw=list(csv.DictReader(f))
    require(len(dino_raw)==EXPECTED_CASES and len(xfeat_raw)==EXPECTED_CASES,"raw plane row count mismatch")
    require(raw_score_digest(dino_raw)==EXPECTED_DINO_SET_SHA,"DINO raw score-set digest mismatch")
    require(raw_score_digest(xfeat_raw)==EXPECTED_XFEAT_SET_SHA,"XFeat raw score-set digest mismatch")
    require([r["case_id"] for r in dino_raw]==[c["id"] for c in cases],"DINO raw order mismatch")
    require([r["case_id"] for r in xfeat_raw]==[c["id"] for c in cases],"XFeat raw order mismatch")

    require(refp.exists(),"ECDF reference missing")
    require(git_blob(root,refp)==EXPECTED_ECDF_BLOB,"ECDF reference Git blob mismatch")
    ref=read_json(refp)
    require(ref.get("stage")=="R2.10-A" and ref.get("candidate_id")=="PO-DINO-XFEAT-CONJ-v1","ECDF semantic identity mismatch")
    require(ref.get("cdf_definition")=="(count(ref < s) + 0.5*count(ref == s))/120","ECDF definition mismatch")
    require(ref.get("rows")==EXPECTED_REF_ROWS,"ECDF reference row-count field mismatch")
    require(ref.get("labels_accessed") is False and ref.get("holdout_accessed") is False and ref.get("weights_fitted") is False and ref.get("fresh_data_accessed") is False,"ECDF provenance governance mismatch")
    dref=[float(x) for x in ref["dino_reference_sorted"]]; xref=[float(x) for x in ref["xfeat_reference_sorted"]]
    for name,v in [("DINO",dref),("XFeat",xref)]:
        require(len(v)==EXPECTED_REF_ROWS,f"{name} ECDF length mismatch")
        require(all(math.isfinite(x) for x in v),f"{name} ECDF non-finite reference")
        require(v==sorted(v),f"{name} ECDF reference not sorted")

    # Frozen mathematical boundary guards before fresh normalization.
    require(midrank_cdf(dref,dref[0]-1.0)==0.0,"DINO below-min boundary mismatch")
    require(midrank_cdf(dref,dref[-1]+1.0)==1.0,"DINO above-max boundary mismatch")
    i=EXPECTED_REF_ROWS//2
    lo=bisect.bisect_left(dref,dref[i]); hi=bisect.bisect_right(dref,dref[i])
    require(midrank_cdf(dref,dref[i])==(lo+0.5*(hi-lo))/EXPECTED_REF_ROWS,"DINO exact-tie boundary mismatch")
    synth=[0.0,1.0,1.0,1.0,2.0]
    require(midrank_cdf(synth,1.0)==(1+0.5*3)/5,"synthetic duplicate midrank mismatch")

    require(not marker.exists(),"D2-D one-shot attempt marker already exists")
    for p in [dinoout,xfeatout,provout,out]:
        require(not p.exists(),f"D2-D output already exists: {p}")

    marker.write_text(json.dumps({
      "stage":STAGE,"authorization_token":AUTH_TOKEN,"started_unix":time.time(),
      "d2_b_audit_sha256":EXPECTED_D2B_AUDIT_SHA,"d2_c_audit_sha256":EXPECTED_D2C_AUDIT_SHA,
      "dino_raw_score_set_sha256":EXPECTED_DINO_SET_SHA,"xfeat_raw_score_set_sha256":EXPECTED_XFEAT_SET_SHA,
      "ecdf_reference_git_blob_sha":EXPECTED_ECDF_BLOB
    },indent=2)+"\n",encoding="utf-8")

    started=time.time()
    try:
        dino_rank=write_rank_csv(dinoout,dino_raw,dref,cases)
        xfeat_rank=write_rank_csv(xfeatout,xfeat_raw,xref,cases)
        require(len(dino_rank)==EXPECTED_CASES and len(xfeat_rank)==EXPECTED_CASES,"rank output count mismatch")
        require([r["case_id"] for r in dino_rank]==[c["id"] for c in cases],"DINO rank order mismatch")
        require([r["case_id"] for r in xfeat_rank]==[c["id"] for c in cases],"XFeat rank order mismatch")

        dino_digest=rank_set_digest(dino_rank); xfeat_digest=rank_set_digest(xfeat_rank)
        dvals=[float(r["ecdf_rank"]) for r in dino_rank]; xvals=[float(r["ecdf_rank"]) for r in xfeat_rank]

        provenance={
          "stage":STAGE,"purpose":"frozen_ecdf_normalization_only",
          "candidate_id":"PO-DINO-XFEAT-CONJ-v1",
          "ecdf_reference_path":"evidence/r2_10_a/ECDF_REFERENCE.json",
          "ecdf_reference_git_blob_sha":EXPECTED_ECDF_BLOB,
          "cdf_definition":"(count(ref < s) + 0.5*count(ref == s))/120",
          "reference_rows_per_specialist":EXPECTED_REF_ROWS,
          "fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,
          "dino_raw_csv_sha256":EXPECTED_DINO_CSV_SHA,"dino_raw_score_set_sha256":EXPECTED_DINO_SET_SHA,
          "xfeat_raw_csv_sha256":EXPECTED_XFEAT_CSV_SHA,"xfeat_raw_score_set_sha256":EXPECTED_XFEAT_SET_SHA,
          "dino_rank_csv_sha256":sha256_file(dinoout),"dino_rank_set_sha256":dino_digest,
          "xfeat_rank_csv_sha256":sha256_file(xfeatout),"xfeat_rank_set_sha256":xfeat_digest,
          "case_count":EXPECTED_CASES,
          "dino_rank_min":min(dvals),"dino_rank_max":max(dvals),
          "xfeat_rank_min":min(xvals),"xfeat_rank_max":max(xvals),
          "ecdf_refit":False,"joint_score_computed":False,"combined_rank_table_created":False,
          "labels_accessed":False,"gt_utility_accessed":False,"threshold_selection":False,"holdout_accessed":False
        }
        provout.write_text(json.dumps(provenance,indent=2)+"\n",encoding="utf-8")

        result={
          "stage":STAGE,"status":"COMPLETE","verdict":"D2_D_FROZEN_ECDF_NORMALIZATION_PASS",
          "authorization_token":AUTH_TOKEN,
          "d2_b_audit_sha256":EXPECTED_D2B_AUDIT_SHA,"d2_c_audit_sha256":EXPECTED_D2C_AUDIT_SHA,
          "ecdf_reference_git_blob_sha":EXPECTED_ECDF_BLOB,"case_count":EXPECTED_CASES,
          "dino_rank_csv_sha256":sha256_file(dinoout),"dino_rank_set_sha256":dino_digest,
          "xfeat_rank_csv_sha256":sha256_file(xfeatout),"xfeat_rank_set_sha256":xfeat_digest,
          "provenance_json_sha256":sha256_file(provout),
          "dino_rank_min":min(dvals),"dino_rank_max":max(dvals),
          "xfeat_rank_min":min(xvals),"xfeat_rank_max":max(xvals),
          "elapsed_s":time.time()-started,
          "governance":{"ecdf_refit":False,"joint_score_computed":False,"combined_rank_table_created":False,
                        "review_labels":False,"gt_utility":False,"threshold_selection":False,"holdout_accessed":False},
          "joint_score_authorized":False,"label_evaluation_authorized":False
        }
        out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":result["verdict"],"case_count":EXPECTED_CASES,
                          "dino_rank_set_sha256":dino_digest,"xfeat_rank_set_sha256":xfeat_digest,
                          "report":str(out),"report_sha256":sha256_file(out),
                          "joint_score_authorized":False},indent=2))
        return 0
    except Exception as e:
        fail={"stage":STAGE,"status":"FAILED","verdict":"D2_D_FROZEN_ECDF_NORMALIZATION_STOPPED",
              "authorization_token":AUTH_TOKEN,"error":str(e),"elapsed_s":time.time()-started,
              "retry_authorized":False,
              "governance":{"ecdf_refit":False,"joint_score_computed":False,"combined_rank_table_created":False,
                            "review_labels":False,"gt_utility":False,"threshold_selection":False,"holdout_accessed":False}}
        out.write_text(json.dumps(fail,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":fail["verdict"],"error":str(e),
                          "report":str(out),"report_sha256":sha256_file(out),"retry_authorized":False},indent=2))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
