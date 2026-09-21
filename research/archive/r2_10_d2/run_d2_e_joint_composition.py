from __future__ import annotations
import argparse,csv,hashlib,json,math,time
from pathlib import Path

STAGE="R2.10-D2-E"
AUTH_TOKEN="R2.10-D2-E-5b3068b6"
EXPECTED_D2D_AUDIT_SHA="5b3068b6cab1c8c870ea02d63a6b3ba4877496019daa2bc9881a4657e96bfbed"
EXPECTED_D2D_RESULT_SHA="3a014da7344231a01959df4fbd4cf7bc579f3c969ef8bb545b7bd80d08fab9f5"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_DINO_CSV_SHA="462d72ffe84bcd5fe10a7300827633c773b7efe180e087af0f93f7500da552d0"
EXPECTED_DINO_SET_SHA="2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212"
EXPECTED_XFEAT_CSV_SHA="c33bb6d713ee72b5ef32f60d56dd51e47e3622264c49359ee8af90fc18025a2e"
EXPECTED_XFEAT_SET_SHA="a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3"
EXPECTED_CASES=100
CANDIDATE_ID="PO-DINO-XFEAT-CONJ-v1"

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

def compose(dino_rank_str:str,xfeat_rank_str:str):
    d=float(dino_rank_str); x=float(xfeat_rank_str)
    require(math.isfinite(d) and 0.0<=d<=1.0,"DINO rank invalid")
    require(math.isfinite(x) and 0.0<=x<=1.0,"XFeat rank invalid")
    if d < x: return dino_rank_str,"DINO"
    if x < d: return xfeat_rank_str,"XFEAT"
    require(dino_rank_str==xfeat_rank_str,"equal numeric ranks have non-identical frozen serialization")
    return dino_rank_str,"BOTH"

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_e_joint_authorization.json"))
    ap.add_argument("--d2-d-audit",default=str(root/"r2_10_d2_d_ecdf_integrity_audit.json"))
    ap.add_argument("--d2-d-result",default=str(root/"r2_10_d2_d_ecdf_result.json"))
    ap.add_argument("--fresh-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--dino-rank",default=str(root/"r2_10_d2_d_dino_rank.csv"))
    ap.add_argument("--xfeat-rank",default=str(root/"r2_10_d2_d_xfeat_rank.csv"))
    ap.add_argument("--joint-out",default=str(root/"r2_10_d2_e_joint_scores.csv"))
    ap.add_argument("--provenance-out",default=str(root/"r2_10_d2_e_joint_provenance.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_e_joint_result.json"))
    a=ap.parse_args()

    authp=Path(a.authorization).resolve(); auditp=Path(a.d2_d_audit).resolve(); resultp=Path(a.d2_d_result).resolve()
    manifestp=Path(a.fresh_manifest).resolve(); dinop=Path(a.dino_rank).resolve(); xfeatp=Path(a.xfeat_rank).resolve()
    jointp=Path(a.joint_out).resolve(); provp=Path(a.provenance_out).resolve(); out=Path(a.out).resolve()
    marker=root/"r2_10_d2_e_attempt_started.json"

    auth=read_json(authp)
    require(auth.get("status")=="AUTHORIZED_ONE_SHOT" and auth.get("authorized") is True,"D2-E authorization inactive")
    require(auth.get("authorization_token")==AUTH_TOKEN,"D2-E token mismatch")
    require(auth.get("composition_rule")=="joint_score=min(dino_rank,xfeat_rank)","composition rule drift")

    require(auditp.exists() and sha256_file(auditp)==EXPECTED_D2D_AUDIT_SHA,"D2-D audit identity mismatch")
    audit=read_json(auditp)
    require(audit.get("verdict")=="D2_D_INDEPENDENT_FROZEN_ECDF_NORMALIZATION_AUDIT_PASS","D2-D audit not PASS")
    require(audit.get("d2_d_close_eligible") is True,"D2-D not close eligible")
    require(audit.get("joint_score_authorized") is False,"D2-D audit unexpectedly self-authorized composition")

    require(resultp.exists() and sha256_file(resultp)==EXPECTED_D2D_RESULT_SHA,"D2-D result identity mismatch")

    require(manifestp.exists() and sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest identity mismatch")
    fm=read_json(manifestp); cases=fm.get("cases",[])
    require(len(cases)==EXPECTED_CASES and len({c["id"] for c in cases})==EXPECTED_CASES,"fresh manifest scope mismatch")

    require(dinop.exists() and sha256_file(dinop)==EXPECTED_DINO_CSV_SHA,"DINO rank CSV identity mismatch")
    require(xfeatp.exists() and sha256_file(xfeatp)==EXPECTED_XFEAT_CSV_SHA,"XFeat rank CSV identity mismatch")
    drows=load_csv(dinop); xrows=load_csv(xfeatp)
    require(len(drows)==EXPECTED_CASES and len(xrows)==EXPECTED_CASES,"rank plane row count mismatch")
    require(rank_set_digest(drows)==EXPECTED_DINO_SET_SHA,"DINO rank-set digest mismatch")
    require(rank_set_digest(xrows)==EXPECTED_XFEAT_SET_SHA,"XFeat rank-set digest mismatch")

    ids=[c["id"] for c in cases]
    require([r["case_id"] for r in drows]==ids,"DINO rank order mismatch")
    require([r["case_id"] for r in xrows]==ids,"XFeat rank order mismatch")

    require(not marker.exists(),"D2-E one-shot attempt marker already exists")
    for p in [jointp,provp,out]:
        require(not p.exists(),f"D2-E output already exists: {p}")

    marker.write_text(json.dumps({
      "stage":STAGE,"authorization_token":AUTH_TOKEN,"started_unix":time.time(),
      "d2_d_audit_sha256":EXPECTED_D2D_AUDIT_SHA,
      "dino_rank_set_sha256":EXPECTED_DINO_SET_SHA,"xfeat_rank_set_sha256":EXPECTED_XFEAT_SET_SHA
    },indent=2)+"\n",encoding="utf-8")

    started=time.time()
    try:
        joint=[]
        counts={"DINO":0,"XFEAT":0,"BOTH":0}
        for d,x,c in zip(drows,xrows,cases):
            cid=c["id"]
            require(d["case_id"]==x["case_id"]==cid,f"case mismatch: {cid}")
            require(d["review_id"]==x["review_id"]==cid,f"review_id mismatch: {cid}")
            require(d["object_id"]==x["object_id"]==c["object_id"],f"object_id mismatch: {cid}")
            require(d["outer_fold"]==x["outer_fold"]==c["object_id"],f"outer_fold mismatch: {cid}")
            score,bottleneck=compose(d["ecdf_rank"],x["ecdf_rank"])
            counts[bottleneck]+=1
            joint.append({
              "review_id":cid,"case_id":cid,"object_id":c["object_id"],
              "dino_rank":d["ecdf_rank"],"xfeat_rank":x["ecdf_rank"],
              "joint_score":score,"bottleneck":bottleneck,"outer_fold":c["object_id"]
            })

        with jointp.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(joint[0]))
            w.writeheader(); w.writerows(joint)
        emitted=load_csv(jointp)
        require(len(emitted)==EXPECTED_CASES,"serialized joint row count mismatch")
        require([r["case_id"] for r in emitted]==ids,"serialized joint order mismatch")

        score_digest=joint_score_set_digest(emitted)
        plane_digest=joint_plane_digest(emitted)
        vals=[float(r["joint_score"]) for r in emitted]
        provenance={
          "stage":STAGE,"purpose":"deterministic_conjunctive_composition_only","candidate_id":CANDIDATE_ID,
          "composition_rule":"joint_score=min(dino_rank,xfeat_rank)",
          "fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,
          "d2_d_audit_sha256":EXPECTED_D2D_AUDIT_SHA,
          "dino_rank_csv_sha256":EXPECTED_DINO_CSV_SHA,"dino_rank_set_sha256":EXPECTED_DINO_SET_SHA,
          "xfeat_rank_csv_sha256":EXPECTED_XFEAT_CSV_SHA,"xfeat_rank_set_sha256":EXPECTED_XFEAT_SET_SHA,
          "joint_csv_sha256":sha256_file(jointp),"joint_score_set_sha256":score_digest,
          "joint_plane_sha256":plane_digest,"case_count":EXPECTED_CASES,
          "joint_score_min":min(vals),"joint_score_max":max(vals),
          "bottleneck_counts":counts,
          "model_loaded":False,"specialist_scoring_performed":False,"ecdf_recomputed":False,
          "alternate_fusion_searched":False,"labels_accessed":False,"gt_utility_accessed":False,
          "threshold_selection":False,"risk_budget_evaluation":False,"holdout_accessed":False
        }
        provp.write_text(json.dumps(provenance,indent=2)+"\n",encoding="utf-8")

        result={
          "stage":STAGE,"status":"COMPLETE","verdict":"D2_E_DETERMINISTIC_CONJUNCTIVE_COMPOSITION_PASS",
          "authorization_token":AUTH_TOKEN,"candidate_id":CANDIDATE_ID,
          "composition_rule":"joint_score=min(dino_rank,xfeat_rank)",
          "d2_d_audit_sha256":EXPECTED_D2D_AUDIT_SHA,"case_count":EXPECTED_CASES,
          "dino_rank_set_sha256":EXPECTED_DINO_SET_SHA,"xfeat_rank_set_sha256":EXPECTED_XFEAT_SET_SHA,
          "joint_csv_sha256":sha256_file(jointp),"joint_score_set_sha256":score_digest,
          "joint_plane_sha256":plane_digest,"provenance_json_sha256":sha256_file(provp),
          "joint_score_min":min(vals),"joint_score_max":max(vals),"bottleneck_counts":counts,
          "elapsed_s":time.time()-started,
          "governance":{"model_loaded":False,"specialist_scoring_performed":False,"ecdf_recomputed":False,
                        "alternate_fusion_searched":False,"review_labels":False,"gt_utility":False,
                        "threshold_selection":False,"risk_budget_evaluation":False,"holdout_accessed":False},
          "label_evaluation_authorized":False,"threshold_selection_authorized":False,
          "risk_budget_evaluation_authorized":False
        }
        out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":result["verdict"],"case_count":EXPECTED_CASES,
                          "joint_score_set_sha256":score_digest,"joint_plane_sha256":plane_digest,
                          "bottleneck_counts":counts,"report":str(out),"report_sha256":sha256_file(out),
                          "label_evaluation_authorized":False},indent=2))
        return 0
    except Exception as e:
        fail={"stage":STAGE,"status":"FAILED","verdict":"D2_E_CONJUNCTIVE_COMPOSITION_STOPPED",
              "authorization_token":AUTH_TOKEN,"error":str(e),"elapsed_s":time.time()-started,
              "retry_authorized":False,
              "governance":{"model_loaded":False,"specialist_scoring_performed":False,"ecdf_recomputed":False,
                            "alternate_fusion_searched":False,"review_labels":False,"gt_utility":False,
                            "threshold_selection":False,"risk_budget_evaluation":False,"holdout_accessed":False}}
        out.write_text(json.dumps(fail,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":fail["verdict"],"error":str(e),
                          "report":str(out),"report_sha256":sha256_file(out),"retry_authorized":False},indent=2))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
