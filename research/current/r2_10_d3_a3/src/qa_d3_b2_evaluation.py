from __future__ import annotations
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
TEST_FILE=HERE/"test_d3_b2_evaluation.py"
TESTS=[
"test_ordinal_concordance_direction_ties_and_relations",
"test_duplicate_cluster_bootstrap_uses_original_identity_weights",
"test_paired_bootstrap_is_deterministic_and_fast_matrix_semantics",
"test_percentile_ci_linear",
"test_mapping_join_uses_opaque_id_mapping_not_row_order",
"test_inactive_authorization_fails_before_data_access",
"test_gates_and_selection",
"test_secondary_metrics_not_in_gate_evaluator_source",
"test_cli_prints_full_output_path",
]
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()
def load():
    spec=importlib.util.spec_from_file_location("d3b2_eval_tests",TEST_FILE)
    m=importlib.util.module_from_spec(spec); assert spec.loader is not None
    sys.modules["d3b2_eval_tests"]=m; spec.loader.exec_module(m); return m
def run_once():
    m=load(); out=[]
    for name in TESTS:
        try:
            getattr(m,name)(); out.append({"test":name,"result":"PASS"})
        except Exception as e:
            out.append({"test":name,"result":"FAIL","error":f"{type(e).__name__}: {e}"})
    return out
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--out",required=True); a=ap.parse_args()
    first=run_once(); second=run_once(); repeat=canon(first)==canon(second)
    failed=sum(x["result"]!="PASS" for x in first)
    report={
      "stage":"R2.10-D3-B2-SPENT-DEVELOPMENT-EVALUATOR-ZERO-SCIENCE-QA",
      "evaluator_sha256":sha(HERE/"run_d3_b2_evaluation.py"),
      "tests_sha256":sha(TEST_FILE),
      "test_groups":first,
      "test_groups_passed":len(first)-failed,
      "test_groups_failed":failed,
      "repeat_byte_identical":repeat,
      "synthetic_only":True,
      "real_score_planes_opened":False,
      "real_spent_labels_read":False,
      "real_private_mapping_read":False,
      "real_metrics_computed":False,
      "fresh_validation_performed":False,
      "threshold_product_risk_performed":False,
      "holdout100":"SEALED",
      "verdict":"D3_B2_EVALUATOR_ZERO_SCIENCE_QA_PASS" if failed==0 and repeat else "D3_B2_EVALUATOR_ZERO_SCIENCE_QA_FAIL",
    }
    p=Path(a.out); p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(report,indent=2,sort_keys=True))
    print(f"PRIMARY ARTIFACT : {p.resolve()}")
    print(f"UPLOAD THIS FILE : {p.resolve()}")
    if failed or not repeat: raise SystemExit(1)
if __name__=="__main__": main()
