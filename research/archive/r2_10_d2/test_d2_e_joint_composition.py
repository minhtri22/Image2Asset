from __future__ import annotations
import hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d2_e_joint_composition.py"
spec=importlib.util.spec_from_file_location("d2e",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-E","stage")
ok(m.AUTH_TOKEN=="R2.10-D2-E-5b3068b6","token")
ok(m.EXPECTED_D2D_AUDIT_SHA=="5b3068b6cab1c8c870ea02d63a6b3ba4877496019daa2bc9881a4657e96bfbed","D2-D audit")
ok(m.EXPECTED_DINO_SET_SHA=="2e382d0c4ff40d9f7955107dddd5b6015f6ea22446311b744e5dbcf746714212","DINO rank")
ok(m.EXPECTED_XFEAT_SET_SHA=="a2eb5274a85980ffe385326bf1f25df24f20e92404f9a10e51d1c2d718f223a3","XFeat rank")
ok(m.EXPECTED_CASES==100 and m.CANDIDATE_ID=="PO-DINO-XFEAT-CONJ-v1","scope")
ok(m.compose("0.2","0.7")==("0.2","DINO"),"DINO bottleneck")
ok(m.compose("0.8","0.3")==("0.3","XFEAT"),"XFeat bottleneck")
ok(m.compose("0.5","0.5")==("0.5","BOTH"),"tie")
rows=[{"case_id":"a","joint_score":"0.1"},{"case_id":"b","joint_score":"0.2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"0.1\n"+b"b"+b"\x00"+b"0.2\n").hexdigest()
ok(m.joint_score_set_digest(rows)==expected,"joint digest")
src=TARGET.read_text(encoding="utf-8")
ok('composition_rule":"joint_score=min(dino_rank,xfeat_rank)"' in src,"exact rule")
ok("AutoModel" not in src and "XFeat(" not in src and "import torch" not in src,"zero model")
ok("ECDF_REFERENCE" not in src and "bisect" not in src,"no ECDF recompute")
ok('"alternate_fusion_searched":False' in src,"no alternate fusion")
ok('"threshold_selection":False' in src and '"risk_budget_evaluation":False' in src,"no evaluation")
ok('"label_evaluation_authorized":False' in src,"labels locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-E composition contract tests PASS")
