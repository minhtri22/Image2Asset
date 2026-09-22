from __future__ import annotations
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"audit_d3_a3_m2_reconstruction_evidence.py"
spec=importlib.util.spec_from_file_location("m2ia",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity():
    assert m.STAGE=="R2.10-D3-A3-M2-INTEGRITY"
    assert m.PASS_VERDICT=="D3_A3_M2_RECONSTRUCTION_EVIDENCE_AUDIT_PASS"
    assert m.EXPECTED_RESULT_SHA=="e6c1905cf48e7b4707bfaa6cfa01286409b8b4de89525d7acb3d9d306e92e2ef"
    assert m.EXPECTED_AUTH_TOKEN=="R2.10-D3-A3-M2-E-5c89c79e"

def test_hex64():
    assert m.is_hex64("0"*64)
    assert not m.is_hex64("0"*63)
    assert not m.is_hex64("g"*64)

def test_is_within():
    base=Path("x").resolve()
    assert m.is_within(base/"a"/"b",base)
    assert not m.is_within(base.parent/"outside",base)

def test_auditor_contains_no_science_execution():
    src=TARGET.read_text(encoding="utf-8")
    assert ".reconstruct(" not in src
    assert "ProcessReconstructionAdapter(" not in src
    assert "BlenderAdapter(" not in src
    assert "score_observable(" not in src
    assert "trimesh.load" not in src
