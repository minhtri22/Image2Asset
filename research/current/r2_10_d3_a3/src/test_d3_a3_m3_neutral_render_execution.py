from __future__ import annotations
import hashlib, importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d3_a3_m3_neutral_render.py"
spec=importlib.util.spec_from_file_location("m3exec",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_execution_identity():
    assert m.STAGE=="R2.10-D3-A3-M3-EXECUTION"
    assert m.PASS_VERDICT=="D3_A3_M3_NEUTRAL_RENDER_MATERIALIZATION_PASS"
    assert m.AUTH_TOKEN=="R2.10-D3-A3-M3-E-c663aeb0"
    assert m.EXPECTED_PREFLIGHT_SHA=="c663aeb061e7f0d28eee96023afd710e637865bcb6bb3140fc2f261072929c3f"
    assert m.EXPECTED_RENDERER_BLOB=="0fb056cd1982769720e7a8f085e19f424858d2f5"

def test_exact_view_set():
    assert len(m.VIEW_IDS)==26
    assert len(set(m.VIEW_IDS))==26
    assert "d+0+0+0" not in m.VIEW_IDS

def test_render_set_digest_contract():
    rows=[{"case_id":"a","view_id":"v1","png_sha256":"1"},{"case_id":"a","view_id":"v2","png_sha256":"2"}]
    expected=hashlib.sha256(b"a\x00v1\x001\na\x00v2\x002\n").hexdigest()
    assert m.render_set_digest(rows)==expected

def test_png_parser_symbolic():
    assert callable(m.png_ihdr)

def test_no_scoring_or_review_execution():
    src=TARGET.read_text(encoding="utf-8")
    assert "AutoModel" not in src
    assert "XFeat(" not in src
    assert "score_observable(" not in src
    assert "review_labels_accessed" in src
    assert '"review_labels_accessed":False' in src
