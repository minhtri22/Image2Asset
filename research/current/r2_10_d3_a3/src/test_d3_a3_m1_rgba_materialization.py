from __future__ import annotations
import importlib.util
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
TARGET = HERE / "materialize_d3_a3_m1_rgba.py"
spec = importlib.util.spec_from_file_location("m1", TARGET)
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

def test_frozen_constants():
    assert mod.STAGE == "R2.10-D3-A3-M1"
    assert mod.PASS_VERDICT == "D3_A3_M1_RGBA_MATERIALIZATION_PASS"
    assert mod.EXPECTED_SOURCE_MANIFEST_SHA == "b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a"

def test_compose_rgba_exact_semantics():
    rgb = np.array([[[1,2,3],[4,5,6]],[[7,8,9],[10,11,12]]], dtype=np.uint8)
    mask = np.array([[255,0],[128,255]], dtype=np.uint8)
    rgba, frac = mod.compose_rgba(rgb, mask)
    assert np.array_equal(rgba[:,:,:3], rgb)
    assert np.array_equal(rgba[:,:,3], np.array([[0,255],[255,0]], dtype=np.uint8))
    assert frac == 0.5

def test_compose_rgba_rejects_degenerate_masks():
    rgb = np.zeros((2,2,3), dtype=np.uint8)
    for mask in (np.full((2,2),255,dtype=np.uint8), np.zeros((2,2),dtype=np.uint8)):
        try:
            mod.compose_rgba(rgb, mask)
        except RuntimeError:
            pass
        else:
            raise AssertionError("degenerate mask accepted")

def test_no_forbidden_science_in_runner_source():
    src = TARGET.read_text(encoding="utf-8")
    assert "TripoSR" not in src and "BlenderAdapter(" not in src and "DINO" not in src and "XFeat" not in src
