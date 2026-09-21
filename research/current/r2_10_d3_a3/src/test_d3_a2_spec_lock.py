from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parent/"qa_d3_a2_spec_lock.py"
s=importlib.util.spec_from_file_location("q",p);q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
assert q.STAGE=="R2.10-D3-A2-SPEC-ZERO-REVIEW-QA"
assert q.EXPECTED_PROTOCOL_BLOB=="9d4dbe57973cb1e3761b3c1f70c677024173d312"
assert len(q.EXPECTED_COMPONENTS)==13
src=p.read_text(encoding="utf-8")
for bad in ["D:\\\\I2A","fresh_dev100_r2_10","r2_10_d2_e_joint_scores.csv"]:
    assert bad not in src
assert '"execution_authorized":False' in src
assert '"human_review_performed":False' in src
print("8/8 D3-A2 zero-review QA contract tests PASS")
