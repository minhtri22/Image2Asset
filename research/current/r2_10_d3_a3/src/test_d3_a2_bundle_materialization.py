from pathlib import Path
import importlib.util,hashlib
p=Path(__file__).resolve().parent/"materialize_d3_a2_blinded_bundle.py"
s=importlib.util.spec_from_file_location("m",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
assert len(m.VIEW_IDS)==26
assert m.SALT=="R2.10-D3-A2-BLIND-ORDER-v1"
assert m.EXPECTED_CASES==100
ids=["b","a","c"]
assert sorted(ids,key=m.blind_key)==sorted(ids,key=lambda x:hashlib.sha256((m.SALT+"\0"+x).encode()).hexdigest())
h=m.html_page("H001")
for bad in ["case_id","object_id","DINO","XFeat","joint score","http://","https://"]:
    assert bad not in h
assert "source.png" in h and "view_26.png" in h
print("9/9 D3-A2 blinded-bundle static contract tests PASS")
