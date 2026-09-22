from __future__ import annotations
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"preflight_d3_a3_m3_neutral_render.py"
spec=importlib.util.spec_from_file_location("m3p0",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity():
    assert m.STAGE=="R2.10-D3-A3-M3-P0"
    assert m.PASS_VERDICT=="D3_A3_M3_ZERO_RENDER_PREFLIGHT_PASS"
    assert m.EXPECTED_M2_AUDIT_SHA=="9f4c0b28394645015b1c22c43a86bafa75d447b3d1153d8223d1238ae97ace67"
    assert m.EXPECTED_M2_INVENTORY_SHA=="e1d94fd896dabf7cfbd0701d644af955d0bc88a5a2971d559262cbc6c3ecf684"
    assert m.EXPECTED_RENDERER_BLOB=="0fb056cd1982769720e7a8f085e19f424858d2f5"

def test_view_set_exact():
    assert len(m.VIEW_IDS)==26
    assert len(set(m.VIEW_IDS))==26
    assert m.VIEW_IDS[0]=="d-1-1-1"
    assert m.VIEW_IDS[-1]=="d+1+1+1"
    assert "d+0+0+0" not in m.VIEW_IDS

def test_preflight_has_no_render_execution():
    src=TARGET.read_text(encoding="utf-8")
    assert "bpy" not in src
    assert "--background" not in src
    assert "--python" not in src
    assert "render(write_still" not in src
    assert "BlenderAdapter(" not in src

def test_path_containment_helper():
    base=Path("x").resolve()
    assert m.is_within(base/"a"/"b",base)
    assert not m.is_within(base.parent/"outside",base)
