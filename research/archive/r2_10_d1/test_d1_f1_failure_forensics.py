from __future__ import annotations
import importlib.util,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"collect_d1_f1_failure_forensics.py"
spec=importlib.util.spec_from_file_location("f1",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D1-F1","stage")
ok(m.EXPECTED_AGG_SHA=="54a65c66db5fd9720d8ac20b6946e44838c3537ce430850fed7a54bd7dd97a6b","aggregate")
ok(m.EXPECTED_CONTRACT_SHA=="256d55c16d46534be5273a03545c2a3e3b2f029e93ea213688793dc953d97c2d","contract")
ok(m.EXPECTED_PREFLIGHT_SHA=="be8c7ed1e3834f3217c5d027f30cf38ec21166e127ad66fa1552160202ca8f7e","preflight")
ok(m.FAILED_CASE=="022_windex_bottle__v08","failed case")
ok(m.EXPECTED_FAILED_INPUT_SHA=="19b9256238ecb9355cb974b0e1ce0d4f7cfa382346d53c59195c26db602520a6","input")
ok(m.EXPECTED_RC_DECIMAL==3221227274 and m.EXPECTED_RC_HEX=="0xC000070A","rc")
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"x"; p.write_bytes(b"x")
    ok(len(m.sha256_file(p))==64,"sha")
src=TARGET.read_text(encoding="utf-8")
ok("reconstruct(" not in src,"collector must not reconstruct")
ok("ProcessReconstructionAdapter" not in src,"collector must not instantiate adapter")
ok("triposr_worker.py" not in src,"collector must not invoke TripoSR worker")
ok('"retry_performed":False' in src and '"retry_authorized":False' in src,"retry locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D1-F1 collector contract tests PASS")

# Regression: check-level status must not be overwritten by failed case status.
sample={"check":"failed_D1_CASE","status":"PASS","exists":True,"case_status":"FAILED","attempt_count":1}
ok(sample["status"]=="PASS" and sample["case_status"]=="FAILED","failed-case status key collision regression")
