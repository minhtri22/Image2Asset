import json,struct,tempfile
from pathlib import Path
from product_smoke_lib import link_or_copy,pick_previews,resolve_baseline,sha256_file,validate_glb
def mk(p):
    j=b'{"asset":{"version":"2.0"}}'
    while len(j)%4:j+=b" "
    n=20+len(j);p.write_bytes(struct.pack("<4sII",b"glTF",2,n)+struct.pack("<I4s",len(j),b"JSON")+j)
def t_glb():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"a.glb";mk(p);assert validate_glb(p)["glb_version"]==2
        b=Path(td)/"bad.glb";b.write_bytes(b"x");ok=False
        try:validate_glb(b)
        except RuntimeError:ok=True
        assert ok
def t_link():
    with tempfile.TemporaryDirectory() as td:
        a=Path(td)/"a";b=Path(td)/"b";a.write_bytes(b"abc");assert link_or_copy(a,b) in {"HARDLINK","COPY"};assert link_or_copy(a,b)=="REUSED_EXISTING"
def t_baseline():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/"s.png";src.write_bytes(b"png");g=d/"g.glb";mk(g);e=d/"D1_CASE.json";e.write_text(json.dumps({"status":"SUCCESS","input_sha256":sha256_file(src),"artifact_path":str(g),"artifact_sha256":sha256_file(g)}))
        vids=["d+0+0+1","d+1+0+0","d+1-1+1"];rd=d/"renders"/"c";rd.mkdir(parents=True)
        for v in vids:(rd/f"{v}.png").write_bytes(b"p")
        c={"case_id":"c","cohort":"T","source_path":str(src),"source_sha256":sha256_file(src),"baseline_evidence_path":str(e),"baseline_render_roots":[str(d/"renders")]}
        m=resolve_baseline(c,d/"out",vids);assert m["reuse"] and len(m["preview_paths"])==3 and m["asset_sha256"]==sha256_file(g)
def t_preview():assert pick_previews(["/x/d+1+0+0.png"],["d+1+0+0"])==["/x/d+1+0+0.png"]
def t_secret():\n    s=(Path(__file__).parent/"product_smoke_lib.py").read_text();assert "TRIPO_API_KEY =" not in s\ndef t_ps1_ascii():\n    repo=Path(__file__).resolve().parents[4]\n    p=repo/"ops/windows/product_north_star_v1/run_product_smoke.ps1"\n    s=p.read_text(encoding="utf-8")\n    assert all(ord(ch)<128 for ch in s)\nTS=[t_glb,t_link,t_baseline,t_preview,t_secret,t_ps1_ascii]
if __name__=="__main__":
    bad=[]
    for t in TS:
        try:t();print("PASS",t.__name__)
        except Exception as e:bad.append((t.__name__,repr(e)));print("FAIL",t.__name__,e)
    print("SUMMARY",len(TS)-len(bad),"pass",len(bad),"fail")
    raise SystemExit(1 if bad else 0)