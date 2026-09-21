from __future__ import annotations
import hashlib,importlib.util,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d2_d_ecdf_normalization.py"
spec=importlib.util.spec_from_file_location("d2d",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-D","stage")
ok(m.AUTH_TOKEN=="R2.10-D2-D-d97a7c93","token")
ok(m.EXPECTED_D2C_AUDIT_SHA=="d97a7c93cf60b6b3f9c2ace9b6f1785bcfbc24efa5a4718f7742033094d3da6d","D2-C audit")
ok(m.EXPECTED_ECDF_BLOB=="3459bf51b8c0656e831902909ea5e7d86f9647e2","ECDF blob")
ok(m.EXPECTED_CASES==100 and m.EXPECTED_REF_ROWS==120,"scope")
ref=[0.0,1.0,1.0,1.0,2.0]
ok(m.midrank_cdf(ref,-1.0)==0.0,"below min")
ok(m.midrank_cdf(ref,3.0)==1.0,"above max")
ok(m.midrank_cdf(ref,1.0)==0.5,"duplicate midrank")
ok(m.midrank_cdf(ref,0.0)==0.1,"exact min midrank")
rows=[{"case_id":"a","ecdf_rank":"0.1"},{"case_id":"b","ecdf_rank":"0.2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"0.1\n"+b"b"+b"\x00"+b"0.2\n").hexdigest()
ok(m.rank_set_digest(rows)==expected,"rank digest")
src=TARGET.read_text(encoding="utf-8")
ok("ECDF_REFERENCE.json" in src and "git_blob" in src,"reference identity")
ok("bisect_left" in src and "bisect_right" in src,"exact midrank")
ok("dino_rank.csv" in src and "xfeat_rank.csv" in src,"separate outputs")
ok("min(dino" not in src and "joint_score = min" not in src,"no joint computation")
ok('"combined_rank_table_created":False' in src,"no combined table")
ok('"joint_score_authorized":False' in src and '"label_evaluation_authorized":False' in src,"downstream locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-D ECDF contract tests PASS")
