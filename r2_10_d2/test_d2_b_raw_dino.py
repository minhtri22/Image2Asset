from __future__ import annotations
import hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d2_b_raw_dino.py"
spec=importlib.util.spec_from_file_location("d2b",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-B","stage")
ok(m.AUTH_TOKEN=="R2.10-D2-B-60bb4ce6","token")
ok(m.EXPECTED_AUDIT_SHA=="60bb4ce6694ec8ac82eff03c62f404ca11a53ee1131df18d836411e4483c907d","audit")
ok(m.EXPECTED_D2_CONTRACT_SHA=="e6e4bd1baf4c6a72007bbaaed989a284699e78b0893e4a697009e6e9de5e5bc4","D2 contract")
ok(m.EXPECTED_RENDER_SET_SHA=="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e","render set")
ok(m.EXPECTED_MANIFEST_SHA=="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7","manifest")
ok(m.EXPECTED_CASES==100 and m.EXPECTED_VIEWS==26 and len(m.VIEW_IDS)==26,"scope")
rows=[{"case_id":"a","score":"0.1"},{"case_id":"b","score":"0.2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"0.1\n"+b"b"+b"\x00"+b"0.2\n").hexdigest()
ok(m.raw_score_digest(rows)==expected,"raw score digest")
src=TARGET.read_text(encoding="utf-8")
ok('"review_id":cid,"case_id":cid' in src,"technical manifest")
ok("shutil.copyfile" in src and "staging byte identity mismatch" in src,"byte-identical staging")
ok("marker.write_text" in src and src.index("marker.write_text") < src.index('"--model-local-dir"'),"marker before scorer")
ok("score_po_dino.py" in src,"historical scorer exact reuse")
ok("D2 contract identity mismatch" in src and "RAW_SPECIALIST_SCORES_ONLY" in src,"exact D2 contract binding")
ok('"--device","xpu"' in src,"XPU fixed")
ok("ECDF_REFERENCE" not in src and "min(dino" not in src,"no composition")
ok("XFeat(" not in src,"no XFeat model")
ok('"d2_c_authorized":False' in src and '"joint_score_authorized":False' in src,"downstream locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-B contract tests PASS")
