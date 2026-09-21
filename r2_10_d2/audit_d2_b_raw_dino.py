from __future__ import annotations
import argparse,csv,hashlib,json,math
from pathlib import Path

STAGE="R2.10-D2-B-SCORE-PLANE-AUDIT"
EXPECTED_RESULT_SHA="a21540780faf898862cfb41d6cdc41b09baf14beb8bd722833b2ee52a4920cd3"
EXPECTED_CSV_SHA="9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93"
EXPECTED_PROV_SHA="04c17e39579f3bff12dd295b4cce4ddaabfe1a682af1ba374cb216418745f8e9"
EXPECTED_SCORE_SET_SHA="e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_D2A_AUDIT_SHA="60bb4ce6694ec8ac82eff03c62f404ca11a53ee1131df18d836411e4483c907d"
EXPECTED_RENDER_SET_SHA="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e"
EXPECTED_ARTIFACT_SET_SHA="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0"
EXPECTED_DINO_REV="f010b0593df30cda23c40c5fb62811f21e53f5ec"
EXPECTED_DINO_SHA="a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e"
EXPECTED_CASES=100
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

def score_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['score']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--result",default=str(root/"r2_10_d2_b_dino_result.json"))
    ap.add_argument("--fresh-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_b_dino_authorization.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_b_dino_integrity_audit.json"))
    a=ap.parse_args()

    resultp=Path(a.result).resolve(); manifestp=Path(a.fresh_manifest).resolve()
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
        require(resultp.exists(),"D2-B result missing")
        got=sha256_file(resultp)
        require(got==EXPECTED_RESULT_SHA,f"result SHA mismatch: {got}")
        r=read_json(resultp)
        require(r.get("stage")=="R2.10-D2-B","stage mismatch")
        require(r.get("status")=="COMPLETE","status not COMPLETE")
        require(r.get("verdict")=="D2_B_RAW_DINO_SCORING_PASS","verdict mismatch")
        require(r.get("case_count")==EXPECTED_CASES and r.get("views_per_case")==26,"scope mismatch")
        require(r.get("d2_a_integrity_audit_sha256")==EXPECTED_D2A_AUDIT_SHA,"D2-A audit binding mismatch")
        require(r.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"render-set binding mismatch")
        require(r.get("fresh_manifest_sha256")==EXPECTED_MANIFEST_SHA,"manifest binding mismatch")
        require(r.get("artifact_set_sha256")==EXPECTED_ARTIFACT_SET_SHA,"artifact-set binding mismatch")
        require(r.get("raw_score_csv_sha256")==EXPECTED_CSV_SHA,"CSV SHA field mismatch")
        require(r.get("provenance_json_sha256")==EXPECTED_PROV_SHA,"provenance SHA field mismatch")
        require(r.get("raw_dino_score_set_sha256")==EXPECTED_SCORE_SET_SHA,"score-set field mismatch")
        require(r.get("d2_c_authorized") is False,"D2-C unexpectedly authorized")
        require(r.get("rank_transform_authorized") is False,"rank unexpectedly authorized")
        require(r.get("joint_score_authorized") is False,"joint unexpectedly authorized")
        require(r.get("label_evaluation_authorized") is False,"labels unexpectedly authorized")
        g=r.get("governance",{})
        for k in ["xfeat_model_loaded","xfeat_scoring","ecdf_applied","dino_rank_computed",
                  "joint_score_computed","review_labels","gt_utility","threshold_selection","holdout_accessed"]:
            require(g.get(k) is False,f"governance violation: {k}")
        return r
    result=ck("d2_b_result_identity",result_identity)

    def auth_consumed():
        require(authp.exists(),"D2-B authorization missing")
        q=read_json(authp)
        require(q.get("status")=="CONSUMED_PASS_PENDING_AUDIT","D2-B authorization not consumed")
        require(q.get("authorized") is False,"D2-B authorization still active")
        c=q.get("consumed",{})
        require(c.get("result_report_sha256")==EXPECTED_RESULT_SHA,"consumed result SHA mismatch")
        require(c.get("raw_score_csv_sha256")==EXPECTED_CSV_SHA,"consumed CSV SHA mismatch")
        require(c.get("provenance_json_sha256")==EXPECTED_PROV_SHA,"consumed provenance SHA mismatch")
        require(c.get("raw_dino_score_set_sha256")==EXPECTED_SCORE_SET_SHA,"consumed score-set SHA mismatch")
        require(c.get("further_dino_scoring_authorized") is False,"further DINO scoring remains authorized")
        return q.get("status")
    ck("d2_b_authorization_consumed",auth_consumed)

    def manifest_identity():
        require(manifestp.exists(),"fresh manifest missing")
        require(sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest SHA mismatch")
        m=read_json(manifestp)
        cases=m.get("cases",[])
        require(len(cases)==EXPECTED_CASES,"fresh manifest count mismatch")
        require(len({x["id"] for x in cases})==EXPECTED_CASES,"fresh manifest duplicate IDs")
        return m
    manifest=ck("fresh_manifest_identity",manifest_identity)

    rows=None; prov=None
    if result:
        def artifacts_identity():
            nonlocal rows,prov
            csvp=Path(result["raw_score_csv"]).resolve()
            provp=Path(result["provenance_json"]).resolve()
            require(csvp.exists(),"raw score CSV missing")
            require(provp.exists(),"provenance JSON missing")
            require(sha256_file(csvp)==EXPECTED_CSV_SHA,"raw score CSV SHA mismatch")
            require(sha256_file(provp)==EXPECTED_PROV_SHA,"provenance JSON SHA mismatch")
            with csvp.open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            prov=read_json(provp)
            return {"csv":str(csvp),"provenance":str(provp),"rows":len(rows)}
        ck("raw_artifact_identity",artifacts_identity)

    if rows is not None and manifest:
        def row_integrity():
            cases=manifest["cases"]
            require(len(rows)==EXPECTED_CASES,"raw score row count mismatch")
            require(len({r["case_id"] for r in rows})==EXPECTED_CASES,"duplicate raw score case ID")
            require([r["case_id"] for r in rows]==[c["id"] for c in cases],"raw score case order mismatch")
            scores=[]
            required={"review_id","case_id","object_id","score","outer_fold","best_view"}
            require(required.issubset(rows[0].keys()),f"raw score columns missing: {sorted(required-set(rows[0].keys()))}")
            for r,c in zip(rows,cases):
                require(r["review_id"]==c["id"],f"review_id mismatch: {c['id']}")
                require(r["object_id"]==c["object_id"],f"object_id mismatch: {c['id']}")
                require(r["outer_fold"]==c["object_id"],f"outer_fold mismatch: {c['id']}")
                require(r["best_view"] in VIEW_IDS,f"invalid best_view: {c['id']}")
                s=float(r["score"])
                require(math.isfinite(s),f"non-finite score: {c['id']}")
                scores.append(s)
            require(min(scores)==result.get("score_min"),"score_min mismatch")
            require(max(scores)==result.get("score_max"),"score_max mismatch")
            return {"rows":len(rows),"score_min":min(scores),"score_max":max(scores)}
        ck("raw_score_rows",row_integrity)

        def digest_integrity():
            d=score_set_digest(rows)
            require(d==EXPECTED_SCORE_SET_SHA,f"raw score-set digest mismatch: {d}")
            require(d==result.get("raw_dino_score_set_sha256"),"result/digest mismatch")
            return d
        ck("raw_score_set_digest",digest_integrity)

    if prov is not None:
        def provenance_integrity():
            require(prov.get("candidate")=="PO-DINO-MVC-v1","historical candidate identity mismatch")
            require(prov.get("model")=="facebook/dino-vitb16","DINO model mismatch")
            require(prov.get("requested_revision")==EXPECTED_DINO_REV,"DINO revision mismatch")
            require(prov.get("model_load_mode")=="local_verified_snapshot","model load mode mismatch")
            require(prov.get("pytorch_model_sha256")==EXPECTED_DINO_SHA,"DINO weight SHA mismatch")
            require(prov.get("device")=="xpu","DINO device mismatch")
            require(prov.get("cases")==EXPECTED_CASES,"provenance case count mismatch")
            require(prov.get("labels_accessed_during_scoring") is False,"labels accessed in provenance")
            require(prov.get("holdout_accessed") is False,"holdout accessed in provenance")
            return {"model":prov.get("model"),"revision":prov.get("requested_revision"),
                    "weights":prov.get("pytorch_model_sha256"),"device":prov.get("device")}
        ck("dino_provenance",provenance_integrity)

    failed=[x for x in checks if x.get("status")!="PASS"]
    verdict="D2_B_INDEPENDENT_RAW_DINO_SCORE_PLANE_AUDIT_PASS" if not failed else "D2_B_INDEPENDENT_RAW_DINO_SCORE_PLANE_AUDIT_FAIL"
    report={
      "stage":STAGE,"status":"COMPLETE","verdict":verdict,
      "d2_b_result_sha256":EXPECTED_RESULT_SHA,
      "raw_score_csv_sha256":EXPECTED_CSV_SHA,
      "provenance_json_sha256":EXPECTED_PROV_SHA,
      "raw_dino_score_set_sha256":EXPECTED_SCORE_SET_SHA if verdict.endswith("_PASS") else None,
      "case_count_expected":EXPECTED_CASES,
      "case_count_verified":len(rows) if rows is not None else 0,
      "checks_passed":sum(x.get("status")=="PASS" for x in checks),
      "checks_failed":len(failed),
      "failed_checks":failed,
      "governance":{"model_loaded":False,"dino_scoring_performed":False,
                    "xfeat_model_loaded":False,"xfeat_scoring":False,
                    "ecdf_applied":False,"dino_rank_computed":False,
                    "joint_score_computed":False,"review_labels":False,
                    "gt_utility":False,"threshold_selection":False,"holdout_accessed":False},
      "d2_b_close_eligible":verdict=="D2_B_INDEPENDENT_RAW_DINO_SCORE_PLANE_AUDIT_PASS",
      "d2_c_authorized":False,
      "rank_transform_authorized":False,
      "joint_score_authorized":False,
      "label_evaluation_authorized":False
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":verdict,
                      "case_count_verified":report["case_count_verified"],
                      "raw_dino_score_set_sha256":report["raw_dino_score_set_sha256"],
                      "checks_failed":len(failed),
                      "report":str(out),"report_sha256":sha256_file(out),
                      "d2_b_close_eligible":report["d2_b_close_eligible"],
                      "d2_c_authorized":False},indent=2))
    return 0 if report["d2_b_close_eligible"] else 3

if __name__=="__main__":
    raise SystemExit(main())
