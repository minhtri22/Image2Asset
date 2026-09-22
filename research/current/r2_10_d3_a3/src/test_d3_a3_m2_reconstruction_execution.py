from __future__ import annotations
import importlib.util, json, tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d3_a3_m2_reconstruction.py"
spec=importlib.util.spec_from_file_location("m2exec",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_execution_identity():
    assert m.STAGE=="R2.10-D3-A3-M2-EXECUTION"
    assert m.EXPECTED_AUTH_TOKEN=="R2.10-D3-A3-M2-E-5c89c79e"
    assert m.EXPECTED_PREFLIGHT_SHA=="5c89c79e71e86423019eabfcfc135fba69e79bd791e949e8e780ab893337ab77"
    assert m.EXPECTED_M2_CONTRACT_GIT_BLOB=="1a3c49749e6339629df3d892bbae1009f73ad19e"

def test_historical_pipeline_identity():
    assert m.EXPECTED_TRIPOSR_COMMIT=="4feebafc0d09fb7006deec09d25a978b03e793de"
    assert m.EXPECTED_CKPT_SHA=="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee"
    assert m.EXPECTED_DEVICE=="Intel(R) Arc(TM) 140V GPU (16GB)"

def test_exact_historical_adapter_and_params_present():
    src=TARGET.read_text(encoding="utf-8")
    assert "ProcessReconstructionAdapter([str(worker_python.resolve()),str(worker.resolve())],timeout_s=1200)" in src
    assert "histmod.registry(EXPECTED_CKPT_SHA)" in src
    assert '"I2A_TRIPOSR_DEVICE"]="xpu"' in src
    assert '"I2A_TRIPOSR_MC_RESOLUTION"]="256"' in src
    assert '"I2A_TRIPOSR_CHUNK_SIZE"]="4096"' in src
    assert '"I2A_TRIPOSR_FOREGROUND_RATIO"]="0.85"' in src

def test_no_downstream_execution_in_runner():
    src=TARGET.read_text(encoding="utf-8")
    assert "BlenderAdapter(" not in src
    assert "score_observable(" not in src
    assert "DINO" not in src
    assert "XFeat" not in src

def test_resume_requires_bound_success_artifact():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        art=root/"artifact.glb"
        art.write_bytes(b"abc")
        ev=root/"M2_CASE.json"
        ev.write_text(json.dumps({
          "status":"SUCCESS",
          "input_sha256":"x",
          "authorization_token":m.EXPECTED_AUTH_TOKEN,
          "m2_contract_git_blob":m.EXPECTED_M2_CONTRACT_GIT_BLOB,
          "artifact_path":str(art),
          "artifact_sha256":m.sha256_file(art)
        }),encoding="utf-8")
        assert m.valid_resume(ev,"x")
        assert not m.valid_resume(ev,"y")

def test_normalize_marker():
    assert m.normalize_marker("\ufeff"+m.EXPECTED_TRIPOSR_COMMIT+"\r\n")==m.EXPECTED_TRIPOSR_COMMIT
