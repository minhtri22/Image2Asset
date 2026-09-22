from __future__ import annotations
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"build_d3_a3_review_package.py"
spec=importlib.util.spec_from_file_location("m4",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity():
    assert m.STAGE=="R2.10-D3-A3-M4-REVIEW-PACKAGE"
    assert m.PASS_VERDICT=="D3_A3_REVIEW_PACKAGE_MATERIALIZATION_PASS"
    assert m.EXPECTED_M3_RESULT_SHA=="2db3da5c6138e30567a60e0fda4e325476f5c8cdc28c932c6282d688ab226bee"
    assert m.EXPECTED_M3_INVENTORY_SHA=="8c1b446956a25f84ef6025136915b0ca9189024c29b0af9becb257daeae1f33f"
    assert m.EXPECTED_RENDER_SET_SHA=="e55dc72dd3ced67580bc363df18cd13bdc772b4008a6fd2a39f70dd1ff14aa4d"

def test_exact_view_set():
    assert len(m.VIEW_IDS)==26
    assert len(set(m.VIEW_IDS))==26
    assert "d+0+0+0" not in m.VIEW_IDS

def test_blinding_requires_secret_seed():
    assert m.blind_key(b"x"*32,"case") != m.blind_key(b"y"*32,"case")

def test_materializer_does_not_generate_labels():
    src=TARGET.read_text(encoding="utf-8")
    assert '"labels_materialized":False' in src
    assert '"review_performed":False' in src
