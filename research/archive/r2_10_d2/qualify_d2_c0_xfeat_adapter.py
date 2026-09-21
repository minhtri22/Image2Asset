from __future__ import annotations
import argparse,csv,hashlib,json,subprocess
from pathlib import Path
import xfeat_fresh_adapter as a

STAGE="R2.10-D2-C0"
EXPECTED_PAIR_BLOB="997f1f9e2a320ee1ea99d945ce4147a25c894d38"
EXPECTED_SCORE_BLOB="ccfb907b534c30c7c391f542de4396ecd24188b1"
EXPECTED_XF0_BLOB=a.EXPECTED_XF0_BLOB
EXPECTED_XFEAT_LIB_BLOB=a.EXPECTED_XFEAT_LIB_BLOB
EXPECTED_HIST_SCORE_BLOB=a.EXPECTED_SCORE_BLOB
EXPECTED_ROWS=3120
EXPECTED_CASES=120
TOL=2e-15

def sha256_file(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def run(cmd):
    q=subprocess.run([str(x) for x in cmd],capture_output=True,text=True)
    if q.returncode: raise RuntimeError(q.stderr)
    return q.stdout.strip()

def require(x,msg):
    if not x: raise RuntimeError(msg)

def main():
    repo=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",default=str(repo/"r2_10_d2_c0_compatibility_result.json"))
    z=ap.parse_args(); out=Path(z.out).resolve()

    sources={
      "r2_6_xf0/run_xf0.py":EXPECTED_XF0_BLOB,
      "r2_6_xf0/xfeat_lib.py":EXPECTED_XFEAT_LIB_BLOB,
      "r2_7_a/score_from_xf0.py":EXPECTED_HIST_SCORE_BLOB,
      "evidence/r2_7_a/po_xfeat_pair_scores_unlabeled.csv":EXPECTED_PAIR_BLOB,
      "evidence/r2_7_a/po_xfeat_scores_unlabeled.csv":EXPECTED_SCORE_BLOB,
    }
    for rel,expected in sources.items():
        p=repo/rel; require(p.exists(),f"missing {rel}")
        got=run(["git","-C",repo,"hash-object",p])
        require(got==expected,f"blob drift {rel}: {got}")

    pairp=repo/"evidence/r2_7_a/po_xfeat_pair_scores_unlabeled.csv"
    scorep=repo/"evidence/r2_7_a/po_xfeat_scores_unlabeled.csv"
    with pairp.open(encoding="utf-8-sig",newline="") as f: pairs=list(csv.DictReader(f))
    with scorep.open(encoding="utf-8-sig",newline="") as f: historical=list(csv.DictReader(f))
    require(len(pairs)==EXPECTED_ROWS,"historical pair row count mismatch")
    require(len(historical)==EXPECTED_CASES,"historical score row count mismatch")
    require(len({(r["review_id"],r["view_id"]) for r in pairs})==EXPECTED_ROWS,"duplicate historical pair key")
    require(len({r["review_id"] for r in pairs})==EXPECTED_CASES,"historical review count mismatch")

    order=[{"review_id":r["review_id"],"case_id":r["case_id"],"object_id":r["object_id"]} for r in historical]
    scores,diag=a.score_pair_rows(pairs,order)
    require(len(scores)==EXPECTED_CASES and len(diag)==EXPECTED_ROWS,"adapter output cardinality mismatch")

    max_cov=max(abs(float(src["coverage_sym"])-float(dst["coverage_sym"])) for src,dst in zip(pairs,diag))
    max_view=max(abs(float(src["view_score"])-float(dst["view_score"])) for src,dst in zip(pairs,diag))
    score_mismatch=0; view_mismatch=0; meta_mismatch=0
    for got,exp in zip(scores,historical):
        if got["review_id"]!=exp["review_id"] or got["case_id"]!=exp["case_id"] or got["object_id"]!=exp["object_id"] or got["outer_fold"]!=exp["outer_fold"]:
            meta_mismatch+=1
        if float(got["score"])!=float(exp["score"]): score_mismatch+=1
        if got["best_view"]!=exp["best_view"]: view_mismatch+=1

    require(max_cov<=TOL,f"coverage parity exceeded: {max_cov}")
    require(max_view<=TOL,f"view-score parity exceeded: {max_view}")
    require(score_mismatch==0,f"case score mismatches: {score_mismatch}")
    require(view_mismatch==0,f"best-view mismatches: {view_mismatch}")
    require(meta_mismatch==0,f"metadata mismatches: {meta_mismatch}")

    src=(repo/"r2_10_d2/xfeat_fresh_adapter.py").read_text(encoding="utf-8")
    require("review_labels" not in src and "gt_utility" not in src and "holdout" not in src,"forbidden data path in adapter")
    require("ECDF_REFERENCE" not in src and "joint_score" not in src,"composition path in adapter")
    require("mechanically_matchable" not in src and ">=8" not in src,"historical feasibility censoring leaked into adapter")
    require("import torch" in src and src.index("import torch") > src.index("def extract_pair_rows"),"torch must be lazy/fresh-execution only")

    report={
      "stage":STAGE,"status":"COMPLETE","verdict":"D2_C0_XFEAT_COMPATIBILITY_QUALIFICATION_PASS",
      "historical_pair_rows":len(pairs),"historical_cases":len(historical),"views_per_case":26,
      "max_coverage_formula_abs_diff":max_cov,"max_view_score_formula_abs_diff":max_view,
      "case_score_mismatches":score_mismatch,"best_view_mismatches":view_mismatch,"metadata_mismatches":meta_mismatch,
      "historical_blobs":sources,
      "adapter_git_blob_sha":run(["git","-C",repo,"hash-object",repo/"r2_10_d2/xfeat_fresh_adapter.py"]),
      "governance":{"fresh100_accessed":False,"model_loaded":False,"xfeat_extraction_performed":False,
                    "labels_accessed":False,"gt_accessed":False,"ecdf_applied":False,
                    "joint_score_computed":False,"holdout_accessed":False},
      "fresh_d2_c_authorized":False
    }
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({**{k:report[k] for k in ["stage","verdict","historical_pair_rows","historical_cases",
                    "max_coverage_formula_abs_diff","max_view_score_formula_abs_diff","case_score_mismatches",
                    "best_view_mismatches","fresh_d2_c_authorized"]},
                    "report":str(out),"report_sha256":sha256_file(out)},indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
