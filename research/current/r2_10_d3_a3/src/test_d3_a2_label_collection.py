from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parent/"validate_d3_a2_labels.py"
s=importlib.util.spec_from_file_location("v",p);v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
assert v.ALLOWED=={"accept","borderline","reject"}
assert len(v.EXPECTED)==100 and v.EXPECTED[0]=="H001" and v.EXPECTED[-1]=="H100"
rows=[(x,"borderline") for x in v.EXPECTED]
d=v.digest(rows)
assert len(d)==64
src=p.read_text(encoding="utf-8")
for bad in ["joint_score","dino_rank","xfeat_rank","case_id_mapping_joined\":True","threshold_selection_authorized\":True"]:
    assert bad not in src
print("7/7 D3-A2 label-collection static contract tests PASS")
