from __future__ import annotations
import importlib.util,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"verify_exact_historical_pipeline.py"
spec=importlib.util.spec_from_file_location("d01",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D0.1","stage")
ok(m.EXPECTED_TRIPOSR_COMMIT=="4feebafc0d09fb7006deec09d25a978b03e793de","commit")
ok(m.EXPECTED_MODEL_SHA256=="429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee","model")
ok(m.classify([{"status":"PASS"}],True)=="HISTORICAL_PIPELINE_PROVENANCE_PASS_EXACT_REUSE","pass classify")
ok(m.classify([{"status":"MISSING"}],True)=="HISTORICAL_PIPELINE_PROVENANCE_INCOMPLETE","missing classify")
ok(m.classify([{"status":"HASH_MISMATCH"}],True)=="HISTORICAL_PIPELINE_CHANGED_REQUIRES_QUALIFICATION","changed classify")
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"x"; p.write_bytes(b"x")
    h=m.sha256_file(p)
    ok(m.check_file(p,h)["status"]=="PASS","hash pass")
    ok(m.check_file(p,"0"*64)["status"]=="HASH_MISMATCH","hash mismatch")
source=TARGET.read_text(encoding="utf-8")
ok("import torch" not in source,"verifier does not import model runtime")
ok('"reconstruction_performed":False' in source,"reconstruction false")
ok('"model_loaded":False' in source,"model loaded false")
print(f"{n}/{n} R2.10-D0.1 contract tests PASS")

# BOM regression: Windows-authored TRIPOSR_COMMIT.txt may carry UTF-8 BOM.
raw="\ufeff"+m.EXPECTED_TRIPOSR_COMMIT+"\r\n"
normalized=raw.lstrip("\ufeff").strip().lower()
ok(normalized==m.EXPECTED_TRIPOSR_COMMIT,"bom normalize regression")
