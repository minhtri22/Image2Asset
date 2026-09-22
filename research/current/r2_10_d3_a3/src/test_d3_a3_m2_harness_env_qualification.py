from __future__ import annotations
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"qualify_d3_a3_m2_harness_env.py"
spec=importlib.util.spec_from_file_location("m2e0",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_stage_and_expected_historical_hashes():
    assert m.STAGE=="R2.10-D3-A3-M2-E0"
    assert m.PASS_VERDICT=="D3_A3_M2_HARNESS_ENV_QUALIFICATION_PASS"
    assert m.EXPECTED_HIST_RUNNER_SHA=="c95fb2ab87ce24505d4512e3ec9029d1acef6ec9e5a078e65a1b20695e0f2bb4"
    assert m.EXPECTED_WORKER_SHA=="6f2f6bdaee5bb1d0e0377f361e6c5159ce2ac2f01b0d2ed45d2c28b2cab44810"

def test_probe_contains_no_reconstruction_invocation():
    src=TARGET.read_text(encoding="utf-8")
    assert ".reconstruct(" not in src
    assert "ProcessReconstructionAdapter([" not in src
    assert "BlenderAdapter(" not in src
    assert "score_observable(" not in src

def test_probe_is_import_only():
    src=TARGET.read_text(encoding="utf-8")
    assert "spec.loader.exec_module(mod)" in src
    assert '"has_adapter":hasattr(mod,"ProcessReconstructionAdapter")' in src
    assert '"has_registry":hasattr(mod,"registry")' in src
