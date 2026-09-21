from __future__ import annotations
import argparse,csv,hashlib,json,math,shutil,subprocess,time
from pathlib import Path
import xfeat_fresh_adapter as xa

STAGE="R2.10-D2-C"
AUTH_TOKEN="R2.10-D2-C-8ef6dbbc"
EXPECTED_C0_SHA="8ef6dbbc70aa5ffaff322bf2e2d795407cbc39536cd621af5930361cc571f8e1"
EXPECTED_ADAPTER_BLOB="7b7468f2ca03aa1cd333907d73887c76533cfc5e"
EXPECTED_D2_CONTRACT_SHA="e6e4bd1baf4c6a72007bbaaed989a284699e78b0893e4a697009e6e9de5e5bc4"
EXPECTED_D2A_AUDIT_SHA="60bb4ce6694ec8ac82eff03c62f404ca11a53ee1131df18d836411e4483c907d"
EXPECTED_RENDER_RESULT_SHA="02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62"
EXPECTED_RENDER_SET_SHA="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_ARTIFACT_SET_SHA="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0"
EXPECTED_DINO_SET_SHA="e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88"
EXPECTED_XFEAT_COMMIT="e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
EXPECTED_XFEAT_WEIGHT="9da942e9c7406b8add3746bf98d4b1840233cd92"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
EXPECTED_PAIRS=2600

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path)->dict:
    return json.loads(p.read_text(encoding="utf-8"))

def require(x:bool,msg:str):
    if not x: raise RuntimeError(msg)

def run(cmd,timeout=None):
    q=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=timeout)
    if q.returncode!=0:
        raise RuntimeError(f"command failed rc={q.returncode}: {' '.join(map(str,cmd))}\nSTDOUT:\n{q.stdout[-5000:]}\nSTDERR:\n{q.stderr[-5000:]}")
    return q.stdout.strip()

def write_csv(p:Path,rows:list[dict]):
    require(bool(rows),f"cannot write empty CSV: {p}")
    with p.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

def score_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['score']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def pair_set_digest(rows:list[dict])->str:
    keys=["case_id","view_id","source_keypoints","render_keypoints","mutual_matches","median_match_cosine"]
    payload="".join("\0".join(str(r[k]) for k in keys)+"\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def render_set_digest(rows:list[dict])->str:
    payload="".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main()->int:
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",default=str(root/"contracts/r2_10_d2_c_xfeat_authorization.json"))
    ap.add_argument("--c0-result",default=str(root/"r2_10_d2_c0_compatibility_result.json"))
    ap.add_argument("--d2-contract",default=str(root/"contracts/r2_10_d2_label_free_scoring_freeze.json"))
    ap.add_argument("--d2-a-audit",default=str(root/"r2_10_d2_a_integrity_audit.json"))
    ap.add_argument("--d2-a-result",default=str(root/"r2_10_d2_a_render_result.json"))
    ap.add_argument("--fresh-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--render-root",default=r"D:\I2A\r2_10_d2_neutral_renders")
    ap.add_argument("--xfeat-repo",required=True)
    ap.add_argument("--staging-root",default=r"D:\I2A\r2_10_d2_c_xfeat_staging")
    ap.add_argument("--pair-out",default=str(root/"r2_10_d2_c_xfeat_pairs.csv"))
    ap.add_argument("--diagnostic-out",default=str(root/"r2_10_d2_c_xfeat_pair_scores.csv"))
    ap.add_argument("--score-out",default=str(root/"r2_10_d2_c_xfeat_raw_scores.csv"))
    ap.add_argument("--provenance-out",default=str(root/"r2_10_d2_c_xfeat_raw_scores.csv.provenance.json"))
    ap.add_argument("--out",default=str(root/"r2_10_d2_c_xfeat_result.json"))
    a=ap.parse_args()

    authp=Path(a.authorization).resolve(); c0p=Path(a.c0_result).resolve()
    contractp=Path(a.d2_contract).resolve(); auditp=Path(a.d2_a_audit).resolve()
    render_resultp=Path(a.d2_a_result).resolve(); manifestp=Path(a.fresh_manifest).resolve()
    renderroot=Path(a.render_root).resolve(); xrepo=Path(a.xfeat_repo).resolve()
    staging=Path(a.staging_root).resolve(); pairout=Path(a.pair_out).resolve()
    diagout=Path(a.diagnostic_out).resolve(); scoreout=Path(a.score_out).resolve()
    provout=Path(a.provenance_out).resolve(); out=Path(a.out).resolve()
    marker=staging.parent/"r2_10_d2_c_attempt_started.json"
    datasetroot=staging/"dataset"; staged_images=datasetroot/"staged500/images"
    casecsv=staging/"case_manifest.csv"
    adapter=(root/"r2_10_d2/xfeat_fresh_adapter.py").resolve()

    auth=read_json(authp)
    require(auth.get("status")=="AUTHORIZED_ONE_SHOT" and auth.get("authorized") is True,"D2-C authorization inactive")
    require(auth.get("authorization_token")==AUTH_TOKEN,"D2-C token mismatch")
    require(auth.get("c0_report_sha256")==EXPECTED_C0_SHA,"authorization C0 SHA mismatch")
    require(auth.get("qualified_adapter_git_blob_sha")==EXPECTED_ADAPTER_BLOB,"authorization adapter blob mismatch")

    require(c0p.exists() and sha256_file(c0p)==EXPECTED_C0_SHA,"C0 result identity mismatch")
    c0=read_json(c0p)
    require(c0.get("verdict")=="D2_C0_XFEAT_COMPATIBILITY_QUALIFICATION_PASS","C0 not PASS")
    require(c0.get("adapter_git_blob_sha")==EXPECTED_ADAPTER_BLOB,"C0 adapter blob mismatch")
    require(c0.get("fresh_d2_c_authorized") is False,"C0 unexpectedly self-authorized fresh D2-C")

    require(contractp.exists() and sha256_file(contractp)==EXPECTED_D2_CONTRACT_SHA,"D2 contract identity mismatch")
    dc=read_json(contractp)
    require(dc.get("stage")=="R2.10-D2" and dc["composition"]["d2_scope"]=="RAW_SPECIALIST_SCORES_ONLY","D2 contract scope drift")

    require(auditp.exists() and sha256_file(auditp)==EXPECTED_D2A_AUDIT_SHA,"D2-A audit identity mismatch")
    da=read_json(auditp)
    require(da.get("verdict")=="D2_A_INDEPENDENT_RENDER_INTEGRITY_AUDIT_PASS","D2-A audit not PASS")
    require(da.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA,"D2-A audited render-set mismatch")

    require(render_resultp.exists() and sha256_file(render_resultp)==EXPECTED_RENDER_RESULT_SHA,"D2-A result identity mismatch")
    rr=read_json(render_resultp)
    require(rr.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA and rr.get("png_count")==EXPECTED_PAIRS,"D2-A render result mismatch")

    require(manifestp.exists() and sha256_file(manifestp)==EXPECTED_MANIFEST_SHA,"fresh manifest identity mismatch")
    fm=read_json(manifestp); cases=fm.get("cases",[])
    require(len(cases)==EXPECTED_CASES and len({c["id"] for c in cases})==EXPECTED_CASES,"fresh cohort identity mismatch")

    blob=run(["git","-C",root,"hash-object",adapter],timeout=30)
    require(blob==EXPECTED_ADAPTER_BLOB,f"qualified adapter drift: {blob}")

    xr,head,wblob=xa.verify_xfeat_repo(xrepo)
    require(head==EXPECTED_XFEAT_COMMIT and wblob==EXPECTED_XFEAT_WEIGHT,"XFeat repo identity mismatch")

    # Re-verify the audited render corpus before any model load.
    rrows=rr.get("renders",[])
    require(len(rrows)==EXPECTED_PAIRS,"render result row count mismatch")
    verified_renders=[]
    for r in rrows:
        p=renderroot/r["case_id"]/f"{r['view_id']}.png"
        require(p.exists(),f"render missing: {r['case_id']}/{r['view_id']}")
        h=sha256_file(p)
        require(h==r["png_sha256"],f"render SHA drift: {r['case_id']}/{r['view_id']}")
        require(p.stat().st_size==r["bytes"],f"render byte drift: {r['case_id']}/{r['view_id']}")
        verified_renders.append({"case_id":r["case_id"],"view_id":r["view_id"],"png_sha256":h})
    require(render_set_digest(verified_renders)==EXPECTED_RENDER_SET_SHA,"current render-set digest drift")

    require(not marker.exists(),"D2-C one-shot attempt marker already exists")
    if staging.exists(): require(not any(staging.rglob("*")),"D2-C staging root is not empty")
    for p in [pairout,diagout,scoreout,provout,out]:
        require(not p.exists(),f"D2-C output already exists: {p}")

    # Byte-identical fresh source staging.
    staged_images.mkdir(parents=True,exist_ok=True)
    case_rows=[]
    for c in cases:
        cid=c["id"]; src=manifestp.parent/c["input_png"]
        require(src.exists(),f"source missing: {cid}")
        require(sha256_file(src)==c["png_sha256"],f"source SHA drift: {cid}")
        dst=staged_images/f"{cid}.png"
        shutil.copyfile(src,dst)
        require(sha256_file(dst)==c["png_sha256"],f"staged source byte drift: {cid}")
        case_rows.append({"review_id":cid,"case_id":cid,"object_id":c["object_id"]})
    write_csv(casecsv,case_rows)

    # One-shot scientific execution begins here, before XFeat model load.
    marker.write_text(json.dumps({
      "stage":STAGE,"authorization_token":AUTH_TOKEN,"started_unix":time.time(),
      "c0_report_sha256":EXPECTED_C0_SHA,"adapter_git_blob_sha":EXPECTED_ADAPTER_BLOB,
      "render_set_sha256":EXPECTED_RENDER_SET_SHA,"fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,
      "case_manifest_sha256":sha256_file(casecsv),"xfeat_repo_commit":head,"xfeat_weight_git_blob_sha1":wblob
    },indent=2)+"\n",encoding="utf-8")

    started=time.time()
    try:
        pairs,xprov=xa.extract_pair_rows(case_rows,datasetroot,renderroot,xr)
        require(len(pairs)==EXPECTED_PAIRS,"fresh XFeat pair count mismatch")
        require(xprov["cases"]==EXPECTED_CASES and xprov["pairs"]==EXPECTED_PAIRS,"fresh XFeat provenance scope mismatch")

        scores,diagnostic=xa.score_pair_rows(pairs,case_rows)
        require(len(scores)==EXPECTED_CASES and len(diagnostic)==EXPECTED_PAIRS,"fresh XFeat scoring cardinality mismatch")
        require([r["case_id"] for r in scores]==[c["id"] for c in cases],"fresh XFeat score order mismatch")

        for r,c in zip(scores,cases):
            require(r["review_id"]==c["id"] and r["object_id"]==c["object_id"],f"fresh XFeat metadata mismatch: {c['id']}")
            s=float(r["score"]); require(math.isfinite(s),f"non-finite XFeat score: {c['id']}")
            require(r["best_view"] in xa.expected_view_ids(),f"invalid best view: {c['id']}")

        write_csv(pairout,pairs); write_csv(diagout,diagnostic); write_csv(scoreout,scores)

        # Digest exact serialized score strings from the written artifact.
        with scoreout.open(encoding="utf-8-sig",newline="") as f:
            score_rows=list(csv.DictReader(f))
        with pairout.open(encoding="utf-8-sig",newline="") as f:
            pair_rows=list(csv.DictReader(f))
        require(len(score_rows)==EXPECTED_CASES and len(pair_rows)==EXPECTED_PAIRS,"serialized output cardinality mismatch")

        score_digest=score_set_digest(score_rows)
        pair_digest=pair_set_digest(pair_rows)
        max_matches={}
        for r in pair_rows:
            max_matches[r["case_id"]]=max(max_matches.get(r["case_id"],0),int(r["mutual_matches"]))
        low_match_cases=sorted([cid for cid,mx in max_matches.items() if mx<8])
        require(len(max_matches)==EXPECTED_CASES,"pair evidence missing cases")

        provenance={
          "stage":STAGE,"candidate_id":"PO-XFEAT-MVC-v1","purpose":"fresh100_raw_xfeat_scoring_label_free",
          "c0_report_sha256":EXPECTED_C0_SHA,"qualified_adapter_git_blob_sha":EXPECTED_ADAPTER_BLOB,
          "fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,"artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA,
          "render_set_sha256":EXPECTED_RENDER_SET_SHA,"raw_dino_score_set_sha256":EXPECTED_DINO_SET_SHA,
          "xfeat_repo_commit":xprov["xfeat_repo_commit"],"xfeat_weight_git_blob_sha1":xprov["xfeat_weight_git_blob_sha1"],
          "top_k":xprov["top_k"],"detection_threshold":xprov["detection_threshold"],"device":xprov["device"],
          "cases":EXPECTED_CASES,"views_per_case":EXPECTED_VIEWS,"pair_rows":EXPECTED_PAIRS,
          "score_formula":"max_26_views((mutual_matches/sqrt(source_keypoints*render_keypoints))*median_match_cosine)",
          "low_match_ge8_rule_role":"diagnostic_only_no_censoring",
          "low_match_case_count":len(low_match_cases),"low_match_case_ids":low_match_cases,
          "labels_accessed_during_scoring":False,"gt_mesh_metrics_accessed":False,"holdout_accessed":False,
          "ecdf_applied":False,"rank_computed":False,"joint_score_computed":False,
          "pair_csv_sha256":sha256_file(pairout),"diagnostic_csv_sha256":sha256_file(diagout),
          "raw_score_csv_sha256":sha256_file(scoreout),"raw_pair_set_sha256":pair_digest,
          "raw_xfeat_score_set_sha256":score_digest,
          "score_min":min(float(r["score"]) for r in score_rows),
          "score_max":max(float(r["score"]) for r in score_rows)
        }
        provout.write_text(json.dumps(provenance,indent=2)+"\n",encoding="utf-8")

        result={
          "stage":STAGE,"status":"COMPLETE","verdict":"D2_C_RAW_XFEAT_SCORING_PASS",
          "authorization_token":AUTH_TOKEN,
          "c0_report_sha256":EXPECTED_C0_SHA,"qualified_adapter_git_blob_sha":EXPECTED_ADAPTER_BLOB,
          "d2_a_integrity_audit_sha256":EXPECTED_D2A_AUDIT_SHA,
          "render_set_sha256":EXPECTED_RENDER_SET_SHA,"fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,
          "artifact_set_sha256":EXPECTED_ARTIFACT_SET_SHA,"raw_dino_score_set_sha256":EXPECTED_DINO_SET_SHA,
          "case_count":EXPECTED_CASES,"views_per_case":EXPECTED_VIEWS,"pair_rows":EXPECTED_PAIRS,
          "pair_csv_sha256":sha256_file(pairout),"diagnostic_csv_sha256":sha256_file(diagout),
          "raw_score_csv_sha256":sha256_file(scoreout),"provenance_json_sha256":sha256_file(provout),
          "raw_pair_set_sha256":pair_digest,"raw_xfeat_score_set_sha256":score_digest,
          "score_min":provenance["score_min"],"score_max":provenance["score_max"],
          "low_match_case_count":len(low_match_cases),
          "elapsed_s":time.time()-started,
          "governance":{"case_censoring":False,"selective_retry":False,"ecdf_applied":False,
                        "xfeat_rank_computed":False,"dino_rank_computed":False,"joint_score_computed":False,
                        "review_labels":False,"gt_utility":False,"threshold_selection":False,"holdout_accessed":False},
          "rank_transform_authorized":False,"joint_score_authorized":False,"label_evaluation_authorized":False
        }
        out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":result["verdict"],"case_count":EXPECTED_CASES,
                          "pair_rows":EXPECTED_PAIRS,"low_match_case_count":len(low_match_cases),
                          "raw_xfeat_score_set_sha256":score_digest,"raw_pair_set_sha256":pair_digest,
                          "report":str(out),"report_sha256":sha256_file(out),
                          "rank_transform_authorized":False,"joint_score_authorized":False},indent=2))
        return 0
    except Exception as e:
        fail={
          "stage":STAGE,"status":"FAILED","verdict":"D2_C_RAW_XFEAT_SCORING_STOPPED",
          "authorization_token":AUTH_TOKEN,"error":str(e),"elapsed_s":time.time()-started,
          "retry_authorized":False,
          "governance":{"case_censoring":False,"selective_retry":False,"ecdf_applied":False,
                        "xfeat_rank_computed":False,"dino_rank_computed":False,"joint_score_computed":False,
                        "review_labels":False,"gt_utility":False,"threshold_selection":False,"holdout_accessed":False}
        }
        out.write_text(json.dumps(fail,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"stage":STAGE,"verdict":fail["verdict"],"error":str(e),
                          "report":str(out),"report_sha256":sha256_file(out),"retry_authorized":False},indent=2))
        return 3

if __name__=="__main__":
    raise SystemExit(main())
