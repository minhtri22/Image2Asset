from __future__ import annotations
import hashlib, importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"derive_d3_a3_m3_continuation_plan.py"
spec=importlib.util.spec_from_file_location("m3f1",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity():
    assert m.STAGE=="R2.10-D3-A3-M3-F1"
    assert m.PASS_VERDICT=="D3_A3_M3_CONTINUATION_PLAN_DERIVATION_PASS"
    assert m.EXPECTED_F0_AUDIT_SHA=="43690c07ff18248886abd49182e206063a5413554a585f62d09386fb0d9a5fa2"
    assert m.EXPECTED_PARTIAL_INVENTORY_SHA=="af348857a1faa19d3e03d2c2e7df3628329b0325a0403265b9a9fb6d6b913b4c"

def test_continuation_arithmetic():
    assert m.EXPECTED_EXISTING_PNGS==2420
    assert m.EXPECTED_REMAINING_CANONICAL==180
    assert m.EXPECTED_TEMP_RENDER_PNGS==182
    assert 93*26+2==2420
    assert 24+6*26==180

def test_plan_digest_deterministic():
    x={"b":2,"a":1}
    expected=hashlib.sha256(b'{"a":1,"b":2}').hexdigest()
    assert m.plan_digest(x)==expected

def test_no_render_or_mutation_execution():
    src=TARGET.read_text(encoding="utf-8")
    assert '"--background"' not in src
    assert '"--python"' not in src
    assert "bpy" not in src
    assert "unlink(" not in src
    assert "rmtree(" not in src
    assert "copy2(" not in src
    assert "rename(" not in src
