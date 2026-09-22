from __future__ import annotations
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"preflight_d3_a3_m2_reconstruction.py"
spec=importlib.util.spec_from_file_location("m2p0",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_stage_and_hashes():
    assert m.STAGE=="R2.10-D3-A3-M2-P0"
    assert m.PASS_VERDICT=="D3_A3_M2_ZERO_RECONSTRUCTION_PREFLIGHT_PASS"
    assert m.EXPECTED_M1_RESULT_SHA=="03a451c607e1e3465576cb452351a8aeca7bfe337b213a688ebf506712ec1399"
    assert m.EXPECTED_M1_MANIFEST_SHA=="78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a"
    assert m.EXPECTED_M1_MARKER_SHA=="cee81cb2d529d613942f85f07183701e81366d2d85c6c4640f67fa0485d8e689"

def test_historical_runtime_identity_frozen():
    assert m.EXPECTED_TRIPOSR_COMMIT=="4feebafc0d09fb7006deec09d25a978b03e793de"
    assert m.EXPECTED_CKPT_SHA=="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"
    assert m.EXPECTED_DEVICE=="Intel(R) Arc(TM) 140V GPU (16GB)"

def test_preflight_has_no_model_execution_calls():
    src=TARGET.read_text(encoding="utf-8")
    assert "ProcessReconstructionAdapter(" not in src
    assert ".reconstruct(" not in src
    assert "BlenderAdapter(" not in src
    assert "score_observable(" not in src
    assert "TripoSR/run.py" not in src

def test_normalize_marker():
    assert m.normalize_marker("\ufeff"+m.EXPECTED_TRIPOSR_COMMIT+"\r\n")==m.EXPECTED_TRIPOSR_COMMIT
