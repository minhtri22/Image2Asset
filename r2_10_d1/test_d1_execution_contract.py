from __future__ import annotations
import importlib.util,tempfile,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d1_reconstruction.py"
spec=importlib.util.spec_from_file_location("d1e",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D1-EXECUTION","stage")
ok(m.EXPECTED_CONTRACT_SHA=="256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d","contract")
ok(m.EXPECTED_PREFLIGHT_SHA=="be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e","preflight")
ok(m.EXPECTED_AUTH_TOKEN=="R2.10-D1-AUTH-be8c7ed1-256d55c1-100","auth")
ok(m.EXPECTED_TRIPOSR_COMMIT=="4feebafc0d09fb7006deec09d25a978b03e793de","commit")
ok(m.EXPECTED_CKPT_SHA=="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee","checkpoint")
ok(m.normalize_marker("\ufeff"+m.EXPECTED_TRIPOSR_COMMIT+"\r\n")==m.EXPECTED_TRIPOSR_COMMIT,"bom")
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"artifact.glb"; p.write_bytes(b"abc")
    ev=Path(td)/"D1_CASE.json"
    ev.write_text(json.dumps({"status":"SUCCESS","input_sha256":"x","contract_sha256":m.EXPECTED_CONTRACT_SHA,
      "preflight_report_sha256":m.EXPECTED_PREFLIGHT_SHA,"authorization_token":m.EXPECTED_AUTH_TOKEN,
      "artifact_path":str(p),"artifact_sha256":m.sha256_file(p)}),encoding="utf-8")
    ok(m.valid_resume(ev,"x"),"resume valid")
    ok(not m.valid_resume(ev,"y"),"resume rejects input drift")
src=TARGET.read_text(encoding="utf-8")
ok("ProcessReconstructionAdapter([" in src,"exact historical adapter construction")
ok("histmod.registry(EXPECTED_CKPT_SHA)" in src,"historical registry")
ok('"normalized_uri":f"ycb://{cid}"' in src,"historical payload")
ok('"I2A_TRIPOSR_DEVICE"]="xpu"' in src,"xpu frozen")
ok('"I2A_TRIPOSR_MC_RESOLUTION"]="256"' in src,"mc frozen")
ok('"I2A_TRIPOSR_CHUNK_SIZE"]="4096"' in src,"chunk frozen")
ok("BlenderAdapter(" not in src,"no blender execution")
ok("score_observable(" not in src and "DINO" not in src and "XFeat" not in src,"no scoring")
print(f"{n}/{n} R2.10-D1 execution contract tests PASS")
