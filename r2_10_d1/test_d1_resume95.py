from __future__ import annotations
import importlib.util,tempfile,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d1_resume95.py"
spec=importlib.util.spec_from_file_location("r",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D1-RESUME95","stage")
ok(m.AUTH_TOKEN=="R2.10-D1-RESUME95-fe2a56a3","token")
ok(len(m.RESOLVED_CASES)==5 and m.REPLAY_CASE in m.RESOLVED_CASES,"resolved five")
ok(m.EXPECTED_REPLAY_SHA=="fe2a56a3c387432f156fd5192576dbde0e664f3137c6f875830e7388953ce07d","replay report")
ok(m.EXPECTED_REPLAY_ARTIFACT_SHA=="7358fd634a1840145fb2e3bbeac7bd2fe039b07840576530b294b0fcfb919e87","replay artifact")
ok(m.EXPECTED_RUNTIME_RUN_SHA=="9ed62b3e863bd1479282348407f4185f6d77a464abf8bf6883a6663e21298abe","runtime run")
with tempfile.TemporaryDirectory() as td:
    art=Path(td)/"a.glb"; art.write_bytes(b"a")
    ev=Path(td)/"D1_RESUME_CASE.json"
    ev.write_text(json.dumps({"status":"SUCCESS","input_sha256":"x","authorization_token":m.AUTH_TOKEN,
      "contract_sha256":m.EXPECTED_CONTRACT_SHA,"preflight_report_sha256":m.EXPECTED_PREFLIGHT_SHA,
      "artifact_path":str(art),"artifact_sha256":m.sha256_file(art)}),encoding="utf-8")
    ok(m.valid_resume(ev,"x"),"resume success valid")
    ok(not m.valid_resume(ev,"y"),"resume rejects input drift")
src=TARGET.read_text(encoding="utf-8")
ok("remaining=[c for c in contract[\"inputs\"][\"cases\"] if c[\"id\"] not in RESOLVED_CASES]" in src,"resolved cases excluded")
ok('require(len(remaining)==95' in src,"exact 95")
ok("prior failed resume evidence exists" in src,"failed case cannot retry")
ok("ProcessReconstructionAdapter([" in src,"historical adapter")
ok('"I2A_TRIPOSR_DEVICE"]="xpu"' in src,"xpu frozen")
ok('"REPLAY_RESOLVED_SUCCESS"' in src,"replay represented")
ok("BlenderAdapter(" not in src and "score_observable(" not in src,"no downstream")
print(f"{n}/{n} R2.10-D1 resume95 contract tests PASS")
