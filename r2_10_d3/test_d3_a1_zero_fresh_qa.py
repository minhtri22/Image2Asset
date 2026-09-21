from __future__ import annotations
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
TARGET=HERE/"qa_d3_a1_operational_rubric_lock.py"
spec=importlib.util.spec_from_file_location("qa",TARGET)
m=importlib.util.module_from_spec(spec); assert spec.loader is not None; spec.loader.exec_module(m)
n=0
def ok(v,msg):
    global n
    if not v: raise AssertionError(msg)
    n+=1
ok(m.STAGE=="R2.10-D3-A1-ZERO-FRESH-QA","stage")
ok(m.EXPECTED_R22_BLOB=="effe59ec3caba763b826503d70b4a38d20607ccd","R2.2 blob")
ok(len(m.EXPECTED_COMPONENTS)==7,"component count")
ok(m.EXPECTED_LABELS["accept"]=="safe for automatic publish as preview/generative 3D without major geometry repair","accept")
ok(m.EXPECTED_LABELS["borderline"]=="must abstain; manual review, retry, or fallback is required","borderline")
ok(m.EXPECTED_LABELS["reject"]=="must not publish automatically","reject")
src=TARGET.read_text(encoding="utf-8")
ok("D:\\\\I2A" not in src,"no workstation path")
ok("fresh_dev100_r2_10" not in src,"no fresh manifest path")
ok("r2_10_d2_e_joint_scores.csv" not in src,"no joint plane read")
ok("FROZEN_REVIEW_LABELS_METRICS.csv" not in src,"no historical label table read")
ok("D3_A1_OPERATIONAL_REVIEWER_RUBRIC_LOCK_PASS" in src,"PASS verdict")
ok('"d3_a2_authorized":False' in src,"D3-A2 remains locked")
ok('"fresh100_case_inspection_performed":False' in src,"zero fresh")
ok('"fresh_label_materialization_performed":False' in src,"zero labels")
ok('"holdout_accessed":False' in src,"holdout sealed")
print(f"{n}/{n} D3-A1 zero-fresh QA contract tests PASS")
