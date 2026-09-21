from __future__ import annotations
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"qa_d3_a3_m1_zero_materialization.py"
spec=importlib.util.spec_from_file_location("m1qa",TARGET)
mod=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

def clean(scan):
    return (
        not scan["forbidden_imports"]
        and not scan["forbidden_symbols"]
        and not scan["forbidden_review_literals"]
        and not scan["network_literals"]
    )

def test_negative_governance_review_key_is_allowed():
    scan=mod.scan_runner_source('result={"review_labels_accessed": False}')
    assert clean(scan)
    assert scan["allowed_negative_governance_key_present"] is True

def test_review_artifact_reference_is_rejected():
    scan=mod.scan_runner_source('p="review_labels.csv"')
    assert scan["forbidden_review_literals"] == ["review_labels.csv"]

def test_network_import_is_rejected():
    scan=mod.scan_runner_source("import requests\nrequests.get('x')")
    assert scan["forbidden_imports"] == ["requests"]

def test_downstream_symbol_is_rejected():
    scan=mod.scan_runner_source("BlenderAdapter()")
    assert scan["forbidden_symbols"] == ["BlenderAdapter"]

def test_frozen_m1_runner_passes_semantic_scanner():
    runner=(HERE/"materialize_d3_a3_m1_rgba.py").read_text(encoding="utf-8")
    scan=mod.scan_runner_source(runner)
    assert clean(scan), scan
