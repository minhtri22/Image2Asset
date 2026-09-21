from __future__ import annotations
import importlib.util,struct,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"audit_d1_complete_evidence.py"
spec=importlib.util.spec_from_file_location("a",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D1-EVIDENCE-AUDIT","stage")
ok(m.EXPECTED_AGG_SHA=="613e24f284fa24a2a327674bfdb005088c5849f6d33d98fe297ee74867b31178","aggregate")
ok(m.AUTH_TOKEN=="R2.10-D1-RESUME95-fe2a56a3","token")
ok(len(m.RESOLVED_ORIGINAL)==4 and m.REPLAY_CASE=="022_windex_bottle__v08","resolved split")
ok(m.EXPECTED_REPLAY_ARTIFACT_SHA=="7358fd634a1840145fb2e3bbeac7bd2fe039b07840576530b294b0fcfb919e87","replay artifact")
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"x.glb"
    body=b"1234"; total=12+len(body)
    p.write_bytes(struct.pack("<4sII",b"glTF",2,total)+body)
    h=m.glb_header(p)
    ok(h["version"]==2 and h["bytes"]==total,"GLB header")
src=TARGET.read_text(encoding="utf-8")
ok("D1_RESUME_CASE.json" in src,"resume per-case evidence")
ok("D1_CASE.json" in src,"original per-case evidence")
ok("validate_resume_runtime" in src,"runtime evidence")
ok("artifact_set_sha256" in src,"artifact-set digest")
ok("reconstruct(" not in src and "ProcessReconstructionAdapter" not in src,"zero reconstruction")
ok("torch" not in src.split("def validate_resume_runtime",1)[0],"no torch import/model runtime")
ok('"downstream_scoring_authorized":False' in src,"downstream locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D1 evidence-audit contract tests PASS")
