from __future__ import annotations
import hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d2_a_neutral_render.py"
spec=importlib.util.spec_from_file_location("d2a",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-A","stage")
ok(m.AUTH_TOKEN=="R2.10-D2-A-ff8609c0","token")
ok(m.EXPECTED_PREFLIGHT_SHA=="ff8609c04d3775d4b1f6f42f8625cf064e6fd528dd653e48b7e75e9aa805e0f4","preflight")
ok(m.EXPECTED_ARTIFACT_SET_SHA=="3f9b14001b66de8027d9c8a35a9bacdf69864c7457b802c0b5bea6e2b1ad50b0","corpus")
ok(m.EXPECTED_CASES==100 and m.EXPECTED_VIEWS==26 and m.EXPECTED_PNGS==2600,"scope")
ok(len(m.VIEW_IDS)==26 and len(set(m.VIEW_IDS))==26,"view set")
rows=[{"case_id":"a","artifact_sha256":"1"},{"case_id":"b","artifact_sha256":"2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"1\n"+b"b"+b"\x00"+b"2\n").hexdigest()
ok(m.artifact_set_digest(rows)==expected,"artifact digest")
src=TARGET.read_text(encoding="utf-8")
ok("review_id\":x[\"case_id\"]" in src,"technical review_id mapping")
ok("attempt marker already exists" in src,"one-shot marker")
ok("output root is not empty" in src,"empty output required")
ok("AutoModel" not in src and "XFeat(" not in src,"no specialist model")
ok("D2_A_NEUTRAL_RENDER_MATERIALIZATION_PASS" in src,"pass verdict")
ok('"d2_b_authorized":False' in src and '"d2_c_authorized":False' in src,"downstream locked")
ok('"joint_score_computed":False' in src and '"holdout_accessed":False' in src,"governance locked")
print(f"{n}/{n} R2.10-D2-A contract tests PASS")
