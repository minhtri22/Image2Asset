from __future__ import annotations
import hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"audit_d2_b_raw_dino.py"
spec=importlib.util.spec_from_file_location("a",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-B-SCORE-PLANE-AUDIT","stage")
ok(m.EXPECTED_RESULT_SHA=="a21540780faf898862cfb41d6cdc41b09baf14beb8bd722833b2ee52a4920cd3","result")
ok(m.EXPECTED_CSV_SHA=="9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93","csv")
ok(m.EXPECTED_PROV_SHA=="04c17e39579f3bff12dd295b4cce4ddaabfe1a682af1ba374cb216418745f8e9","provenance")
ok(m.EXPECTED_SCORE_SET_SHA=="e8ad61f4b6f6185f191fc6756ead831c790470dd15f1ba352a75c9dee83dac88","score set")
ok(m.EXPECTED_CASES==100 and len(m.VIEW_IDS)==26,"scope")
rows=[{"case_id":"a","score":"0.1"},{"case_id":"b","score":"0.2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"0.1\n"+b"b"+b"\x00"+b"0.2\n").hexdigest()
ok(m.score_set_digest(rows)==expected,"digest")
src=TARGET.read_text(encoding="utf-8")
ok("import torch" not in src and "AutoModel" not in src,"zero DINO model")
ok("XFeat(" not in src,"zero XFeat")
ok("score_po_dino" not in src,"no score recompute")
ok("ECDF_REFERENCE" not in src,"no ECDF")
ok('"d2_c_authorized":False' in src and '"joint_score_authorized":False' in src,"downstream locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-B score-plane audit contract tests PASS")
