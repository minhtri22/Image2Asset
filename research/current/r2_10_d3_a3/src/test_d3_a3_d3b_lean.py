from __future__ import annotations
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d3_a3_d3b_lean.py"
spec=importlib.util.spec_from_file_location("d3b",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity():
    assert m.STAGE=="R2.10-D3-A3-D3B-LEAN"
    assert m.AUTH_TOKEN=="R2.10-D3-A3-D3B-LEAN-v1"
    assert m.EXPECTED_LABELS_SHA=="9e8e65271ae3b4e142ad2d1ced4eab5d25ff3b8b03998350fc27b18e2b97bb6d"
    assert m.EXPECTED_LABELSET_SHA=="0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e"
    assert m.EXPECTED_CASE_DIGEST=="03cb37fd9319aa68a7406a6ce592d164d5d79d6c3b932481fe8b04eee991f5ac"

def test_frozen_candidate_semantics():
    assert m.DINO_REV=="f010b0593df30cda23c40c5fb62811f21e53f5ec"
    assert m.XFEAT_COMMIT=="e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
    assert m.ECDF_REF_BLOB=="3459bf51b8c0656e831902909ea5e7d86f9647e2"
    assert m.LABEL_UTILITY=={"reject":0,"borderline":1,"accept":2}

def test_preregistered_discrimination_resampling():
    assert m.BOOTSTRAP_RESAMPLES==10000
    assert m.BOOTSTRAP_SEED==20260922
    assert m.PERMUTATION_RESAMPLES==10000
    assert m.PERMUTATION_SEED==20260923

def test_score_freeze_precedes_mapping_join():
    src=TARGET.read_text(encoding="utf-8")
    assert src.index("candidate_score_freeze.json") < src.index("mappingp=Path(a.private_mapping)")

def test_no_threshold_or_holdout_execution():
    src=TARGET.read_text(encoding="utf-8")
    assert '"threshold_selection_performed":False' in src
    assert '"risk_budget_evaluation_performed":False' in src
    assert '"holdout_accessed":False' in src
