from __future__ import annotations
import hashlib, importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"m3_lean_recover_finalize.py"
spec=importlib.util.spec_from_file_location("m3lean",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity_and_counts():
    assert m.STAGE=="R2.10-D3-A3-M3-LEAN-FINALIZE"
    assert m.PASS_VERDICT=="D3_A3_M3_LEAN_RECOVERY_FINALIZE_PASS"
    assert m.EXPECTED_F2_FAILURE_SHA=="0afe32b91e40d2995112da3699bf096c20785327a8ae55bbe2bd82dab7b5eec2"
    assert (m.EXPECTED_EXISTING,m.EXPECTED_TEMP,m.EXPECTED_ADMIT,m.EXPECTED_FINAL)==(2420,182,180,2600)

def test_overlap_rule_is_predeclared_and_conservative():
    assert m.MAX_VISIBLE_RGB_DELTA==1

def test_view_set_exact():
    assert len(m.VIEW_IDS)==26
    assert len(set(m.VIEW_IDS))==26
    assert "d+0+0+0" not in m.VIEW_IDS

def test_no_render_execution():
    src=TARGET.read_text(encoding="utf-8")
    assert '"--background"' not in src
    assert '"--python"' not in src
    assert "bpy" not in src

def test_resume_copy_is_no_overwrite_semantics():
    src=TARGET.read_text(encoding="utf-8")
    assert 'pending.open("xb")' in src
    assert "os.rename(pending,dst)" in src
    assert "os.replace" not in src
