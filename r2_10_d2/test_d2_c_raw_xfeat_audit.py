from __future__ import annotations
import hashlib,importlib.util,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"audit_d2_c_raw_xfeat.py"
spec=importlib.util.spec_from_file_location("a",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-C-PAIR-SCORE-AUDIT","stage")
ok(m.EXPECTED_RESULT_SHA=="9334aedf51548c979c8f79240723af8a45aac0cc88978478ca8b78d77235c7be","result")
ok(m.EXPECTED_PAIR_SET_SHA=="29027c8699a757b5f396a60413d143f62b5a63bdbe82cd76cbb322a6f4e80dbe","pair set")
ok(m.EXPECTED_SCORE_SET_SHA=="6c6746d7a542835641c9e6f021e2b6c0202689e95505098efb0d2cdcf80e2b82","score set")
ok(m.EXPECTED_CASES==100 and m.EXPECTED_VIEWS==26 and m.EXPECTED_PAIRS==2600,"scope")
ok(m.EXPECTED_LOW_MATCH_CASES==12,"low match")
ok(len(m.VIEW_IDS)==26,"views")
ok(m.coverage_sym(2,4,9)==2/math.sqrt(36),"coverage")
ok(m.view_score(0,4,9,0.9)==0.0,"zero-match score")
rows=[{"case_id":"a","score":"0.1"},{"case_id":"b","score":"0.2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"0.1\n"+b"b"+b"\x00"+b"0.2\n").hexdigest()
ok(m.score_set_digest(rows)==expected,"score digest")
src=TARGET.read_text(encoding="utf-8")
ok("import torch" not in src and "XFeat(" not in src,"zero model")
ok("xfeat_fresh_adapter" not in src and "score_from_xf0" not in src,"independent formula")
ok("ECDF_REFERENCE" not in src,"no ECDF")
ok('"qualified_adapter_imported":False' in src,"adapter not imported")
ok('"joint_score_authorized":False' in src and '"label_evaluation_authorized":False' in src,"downstream locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-C independent-audit contract tests PASS")
