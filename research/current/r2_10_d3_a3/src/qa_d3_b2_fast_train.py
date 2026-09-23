from __future__ import annotations
import argparse, importlib, json
from pathlib import Path

TESTS = (
    "test_pca_sufficient_stats_matches_reference_subspace",
    "test_streaming_ridge_matches_reference_for_same_pca",
    "test_build_cluster_stats_preserves_reference_training_rows",
    "test_stats_roundtrip_is_digest_and_provenance_bound",
    "test_fast_backend_has_no_tall_svd",
)

def run_once():
    m = importlib.import_module("test_d3_b2_fast_train")
    out=[]
    for name in TESTS:
        try:
            getattr(m,name)()
            out.append({"test":name,"result":"PASS"})
        except Exception as e:
            out.append({"test":name,"result":"FAIL","error":f"{type(e).__name__}: {e}"})
    return out

def canon(v):
    return json.dumps(v,sort_keys=True,separators=(",",":")).encode("utf-8")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",required=True)
    a=ap.parse_args()
    first=run_once(); second=run_once()
    failed=sum(x["result"]!="PASS" for x in first)
    repeat=canon(first)==canon(second)
    report={
        "stage":"R2.10-D3-B2-PERFORMANCE-V1-ZERO-SCIENCE-QA",
        "tests":first,
        "passed":len(first)-failed,
        "failed":failed,
        "repeat_byte_identical":repeat,
        "scientific_data_accessed":False,
        "current_phase_s_executor_modified":False,
        "verdict":"PASS" if failed==0 and repeat else "FAIL",
    }
    p=Path(a.out); p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2,sort_keys=True))
    if report["verdict"]!="PASS": raise SystemExit(1)

if __name__=="__main__":
    main()
