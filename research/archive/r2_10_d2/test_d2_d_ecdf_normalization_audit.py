from __future__ import annotations
import hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"audit_d2_d_ecdf_normalization.py"
spec=importlib.util.spec_from_file_location("a",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-D-NORMALIZATION-AUDIT","stage")
ok(m.EXPECTED_RESULT_SHA=="3a014da7344231a01959df4fbd4cf7bc579f3c969ef8bb545b7bd80d08fab9f5","result")
ok(m.EXPECTED_DINO_RANK_SET_SHA=="2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212","DINO rank set")
ok(m.EXPECTED_XFEAT_RANK_SET_SHA=="a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3","XFeat rank set")
ok(m.EXPECTED_ECDF_BLOB=="3459bf51b8c0656e831902909ea5e7d86f9647e2","ECDF blob")
ok(m.EXPECTED_CASES==100 and m.EXPECTED_REF_ROWS==120,"scope")
ref=[0.0,1.0,1.0,1.0,2.0]
ok(m.independent_midrank(ref,-1.0)==0.0,"below min")
ok(m.independent_midrank(ref,3.0)==1.0,"above max")
ok(m.independent_midrank(ref,1.0)==0.5,"duplicate midrank")
rows=[{"case_id":"a","ecdf_rank":"0.1"},{"case_id":"b","ecdf_rank":"0.2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"0.1\n"+b"b"+b"\x00"+b"0.2\n").hexdigest()
ok(m.rank_set_digest(rows)==expected,"rank digest")
src=TARGET.read_text(encoding="utf-8")
ok("run_d2_d_ecdf_normalization" not in src,"independent of D2-D runner")
ok("import torch" not in src and "XFeat(" not in src and "AutoModel" not in src,"zero model")
ok("def independent_midrank" in src and "bisect_left" in src and "bisect_right" in src,"independent formula")
ok("min(dino" not in src and "joint_score = min" not in src,"no joint computation")
ok('"combined_rank_table_created":False' in src,"no combined table")
ok('"joint_score_authorized":False' in src and '"label_evaluation_authorized":False' in src,"downstream locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-D independent-audit contract tests PASS")
