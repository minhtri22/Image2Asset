from __future__ import annotations
import hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d2_c_raw_xfeat.py"
spec=importlib.util.spec_from_file_location("d2c",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-C","stage")
ok(m.AUTH_TOKEN=="R2.10-D2-C-8ef6dbbc","token")
ok(m.EXPECTED_C0_SHA=="8ef6dbbc70aa5ffaff322bf2e2d795407cbc39536cd621af5930361cc571f8e1","C0")
ok(m.EXPECTED_ADAPTER_BLOB=="7b7468f2ca03aa1cd333907d73887c76533cfc5e","adapter")
ok(m.EXPECTED_RENDER_SET_SHA=="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e","renders")
ok(m.EXPECTED_CASES==100 and m.EXPECTED_VIEWS==26 and m.EXPECTED_PAIRS==2600,"scope")
rows=[{"case_id":"a","score":"0.1"},{"case_id":"b","score":"0.2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"0.1\n"+b"b"+b"\x00"+b"0.2\n").hexdigest()
ok(m.score_set_digest(rows)==expected,"score digest")
src=TARGET.read_text(encoding="utf-8")
ok("marker.write_text" in src and src.index("marker.write_text") < src.index("xa.extract_pair_rows"),"marker before model load")
ok("qualified adapter drift" in src,"adapter identity guard")
ok("current render-set digest drift" in src,"render rehash guard")
ok("staged source byte drift" in src,"source byte identity")
ok("low_match_ge8_rule_role" in src and "diagnostic_only_no_censoring" in src,"low-match diagnostic only")
ok('"case_censoring":False' in src and '"selective_retry":False' in src,"no censor/retry")
ok("ECDF_REFERENCE" not in src and "min(dino" not in src,"no composition")
ok('"joint_score_authorized":False' in src and '"label_evaluation_authorized":False' in src,"downstream locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-C contract tests PASS")
