from __future__ import annotations
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"audit_d3_a3_m3_timeout_forensics.py"
spec=importlib.util.spec_from_file_location("m3f0",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity():
    assert m.STAGE=="R2.10-D3-A3-M3-F0"
    assert m.PASS_VERDICT=="D3_A3_M3_TIMEOUT_FORENSIC_AUDIT_PASS"
    assert m.EXPECTED_RESULT_SHA=="84e8fdfdce66ecde34e4a4377598453db6e6b4b2084647c79f001508166cb7d1"
    assert m.EXPECTED_EXEC_TOKEN=="R2.10-D3-A3-M3-E-c663aeb0"

def test_view_set_exact():
    assert len(m.VIEW_IDS)==26
    assert len(set(m.VIEW_IDS))==26
    assert "d+0+0+0" not in m.VIEW_IDS

def test_forensic_has_no_render_invocation_or_mutation():
    src=TARGET.read_text(encoding="utf-8")
    assert '"--background"' not in src
    assert '"--python"' not in src
    assert "bpy" not in src
    assert "unlink(" not in src
    assert "rmtree(" not in src
    assert "replace(" in src  # path normalization only, not file replacement
    assert "rename(" not in src

def test_png_parser_exists():
    assert callable(m.png_ihdr)
