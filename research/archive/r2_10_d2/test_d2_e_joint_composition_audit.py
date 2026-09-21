from __future__ import annotations
import hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"audit_d2_e_joint_composition.py"
spec=importlib.util.spec_from_file_location("a",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(x,msg):
    global n
    if not x: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D2-E-JOINT-AUDIT","stage")
ok(m.EXPECTED_RESULT_SHA=="781f64cd8e98f5e0de2eec64adab42b62dce9414d3b07730d6fa8ddd1cab9cde","result")
ok(m.EXPECTED_JOINT_SCORE_SET_SHA=="1eecdb59755745cda65bc015028367828b03a97538e769c4dcb67b0c2cef3831","joint score set")
ok(m.EXPECTED_JOINT_PLANE_SHA=="cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520","joint plane")
ok(m.EXPECTED_BOTTLENECK=={"DINO":92,"XFEAT":7,"BOTH":1},"bottlenecks")
ok(m.EXPECTED_CASES==100 and m.CANDIDATE_ID=="PO-DINO-XFEAT-CONJ-v1","scope")
ok(m.independent_compose("0.2","0.7")==("0.2","DINO"),"DINO bottleneck")
ok(m.independent_compose("0.8","0.3")==("0.3","XFEAT"),"XFeat bottleneck")
ok(m.independent_compose("0.5","0.5")==("0.5","BOTH"),"tie")
rows=[{"case_id":"a","joint_score":"0.1"},{"case_id":"b","joint_score":"0.2"}]
expected=hashlib.sha256(b"a"+b"\x00"+b"0.1\n"+b"b"+b"\x00"+b"0.2\n").hexdigest()
ok(m.joint_score_set_digest(rows)==expected,"joint digest")
src=TARGET.read_text(encoding="utf-8")
ok("run_d2_e_joint_composition" not in src,"independent of D2-E runner")
ok("AutoModel" not in src and "XFeat(" not in src and "import torch" not in src,"zero model")
ok("ECDF_REFERENCE" not in src and "bisect" not in src,"no ECDF")
ok("threshold_selection" in src and '"threshold_selection":False' in src,"threshold locked")
ok('"risk_budget_evaluation":False' in src,"risk locked")
ok('"label_evaluation_authorized":False' in src,"labels locked")
ok('"holdout_accessed":False' in src,"holdout locked")
print(f"{n}/{n} R2.10-D2-E independent-audit contract tests PASS")
