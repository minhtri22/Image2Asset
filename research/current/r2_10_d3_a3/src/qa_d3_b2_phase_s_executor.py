from __future__ import annotations
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path

STAGE="R2.10-D3-B2-PHASE-S-EXECUTOR-QA"
HERE=Path(__file__).resolve().parent
TEST_FILE=HERE/"test_d3_b2_phase_s_executor.py"

TESTS=[
"test_bulk_resolver_and_20_fold_loocv",
"test_resolver_hash_fail_closed",
"test_runtime_guard_exact_and_mismatch",
"test_inactive_authorization_blocks_before_science",
"test_control_recovery_identity_and_no_fake_best_view",
"test_output_schema_and_score_freeze",
"test_score_freeze_rejects_downstream_fields_and_fake_view",
"test_cluster_cache_identity_binds_inputs_and_provenance",
"test_cli_has_no_label_or_mapping_inputs_and_science_is_not_default_qa",
"test_prelock_and_reserved_token_constants",
]

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_tests():
    spec=importlib.util.spec_from_file_location("phase_s_tests",TEST_FILE)
    m=importlib.util.module_from_spec(spec); assert spec.loader is not None
    sys.modules["phase_s_tests"]=m; spec.loader.exec_module(m); return m

def run_once():
    m=load_tests(); out=[]
    for name in TESTS:
        try:
            getattr(m,name)(); out.append({"test":name,"result":"PASS"})
        except Exception as e:
            out.append({"test":name,"result":"FAIL","error":f"{type(e).__name__}: {e}"})
    return out

def canon(v): return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--out",required=True); a=ap.parse_args()
    first=run_once(); second=run_once(); repeat=canon(first)==canon(second)
    failed=sum(x["result"]!="PASS" for x in first)
    report={
      "stage":STAGE,
      "executor_sha256":sha(HERE/"run_d3_b2_phase_s.py"),
      "tests_sha256":sha(TEST_FILE),
      "test_groups":first,
      "test_groups_passed":len(first)-failed,
      "test_groups_failed":failed,
      "repeat_byte_identical":repeat,
      "synthetic_only":True,
      "scientific_manifest_opened":False,
      "scientific_feature_extraction_performed":False,
      "scientific_case_scoring_performed":False,
      "spent_labels_read":False,
      "private_mapping_read":False,
      "fresh_validation_performed":False,
      "holdout100":"SEALED",
      "verdict":"D3_B2_PHASE_S_EXECUTOR_QA_PASS" if failed==0 and repeat else "D3_B2_PHASE_S_EXECUTOR_QA_FAIL",
    }
    p=Path(a.out); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2,sort_keys=True))
    if report["verdict"].endswith("FAIL"): raise SystemExit(1)
if __name__=="__main__": main()
