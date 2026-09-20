from __future__ import annotations
import importlib.util,tempfile,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"preflight_d1_execution.py"
spec=importlib.util.spec_from_file_location("d1p",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D1-PREFLIGHT","stage")
ok(m.EXPECTED_D01_SHA=="8ca5d0cb9762faccd341d8a1ce3c3f6a8e598b64ec794351d1f047ac0a468fcf","d01 hash")
ok(m.EXPECTED_MANIFEST_SHA=="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7","manifest hash")
ok(m.EXPECTED_TRIPOSR_COMMIT=="4feebafc0d09fb7006deec09d25a978b03e793de","commit")
ok(m.EXPECTED_CKPT_SHA=="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee","checkpoint")
ok(m.normalize_marker("\ufeff"+m.EXPECTED_TRIPOSR_COMMIT+"\r\n")==m.EXPECTED_TRIPOSR_COMMIT,"bom")
ok(m.fail_status([{"status":"PASS"}])=="D1_PREFLIGHT_PASS","pass classify")
ok(m.fail_status([{"status":"MISSING"}])=="D1_PREFLIGHT_INCOMPLETE","missing classify")
ok(m.fail_status([{"status":"HASH_MISMATCH"}])=="D1_PREFLIGHT_FAIL_IDENTITY_MISMATCH","changed classify")
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"x"; p.write_bytes(b"x"); h=m.sha256_file(p)
    ok(m.check_hash(p,h,"x")["status"]=="PASS","hash pass")
    ok(m.check_hash(p,"0"*64,"x")["status"]=="HASH_MISMATCH","hash mismatch")
src=TARGET.read_text(encoding="utf-8")
ok("ProcessReconstructionAdapter(" not in src,"preflight must not invoke reconstruction adapter")
ok("request.json" not in src and "ProcessReconstructionAdapter([" not in src,"preflight must not invoke worker CLI")
ok('"model_loaded":False' in src and '"reconstruction_performed":False' in src,"zero reconstruction governance")
print(f"{n}/{n} R2.10-D1 preflight contract tests PASS")
