from __future__ import annotations
import argparse,hashlib,html,json,shutil
from pathlib import Path

STAGE="R2.10-D3-A2-BUNDLE"
TOKEN_KEY="authorization_token"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_D2A_SHA="02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62"
EXPECTED_RENDER_SET_SHA="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e"
EXPECTED_CASES=100
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]
SALT="R2.10-D3-A2-BLIND-ORDER-v1"

def req(v,msg):
    if not v: raise RuntimeError(msg)
def sha(p:Path):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()
def jread(p:Path): return json.loads(p.read_text(encoding="utf-8"))
def blind_key(cid:str): return hashlib.sha256((SALT+"\0"+cid).encode()).hexdigest()
def render_digest(rows):
    payload="".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows).encode()
    return hashlib.sha256(payload).hexdigest()
def safe_empty(p:Path):
    req(not p.exists() or not any(p.iterdir()),f"output root not empty: {p}")
def html_page(hid:str):
    imgs="\n".join(f'<figure><img src="view_{i:02d}.png"><figcaption>View {i:02d}</figcaption></figure>' for i in range(1,27))
    return f"""<!doctype html><meta charset="utf-8"><title>{html.escape(hid)}</title>
<style>body{{font-family:sans-serif;max-width:1500px;margin:auto}} img{{max-width:100%;height:auto}}
.grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}} figure{{margin:0}} .source img{{max-height:620px}}</style>
<h1>{html.escape(hid)}</h1><section class="source"><h2>Source</h2><img src="source.png"></section>
<h2>Neutral multiview</h2><section class="grid">{imgs}</section>"""
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--fresh-manifest",required=True)
    ap.add_argument("--d2a-result",required=True)
    ap.add_argument("--render-root",required=True)
    ap.add_argument("--reviewer-root",required=True)
    ap.add_argument("--private-root",required=True)
    a=ap.parse_args()
    authp=Path(a.authorization).resolve(); mp=Path(a.fresh_manifest).resolve(); rp=Path(a.d2a_result).resolve()
    rr=Path(a.render_root).resolve(); review=Path(a.reviewer_root).resolve(); private=Path(a.private_root).resolve()
    req(review!=private and review not in private.parents and private not in review.parents,"reviewer/private roots must be disjoint")
    auth=jread(authp)
    req(auth.get("stage")=="R2.10-D3-A2-AUTHORIZATION" and auth.get("authorized") is True,"D3-A2 authorization inactive")
    req(auth.get(TOKEN_KEY),"authorization token missing")
    req(sha(mp)==EXPECTED_MANIFEST_SHA,"fresh manifest SHA mismatch")
    req(sha(rp)==EXPECTED_D2A_SHA,"D2-A result SHA mismatch")
    m=jread(mp); r=jread(rp)
    cases=m.get("cases",[]); renders=r.get("renders",[])
    req(len(cases)==EXPECTED_CASES and len({x["id"] for x in cases})==EXPECTED_CASES,"fresh exact100 mismatch")
    req(len(renders)==EXPECTED_CASES*26,"D2-A render row count mismatch")
    req(render_digest(renders)==EXPECTED_RENDER_SET_SHA,"render-set digest mismatch")
    by_render={(x["case_id"],x["view_id"]):x for x in renders}
    req(set(x["id"] for x in cases)==set(x["case_id"] for x in renders),"source/render case set mismatch")
    safe_empty(review); safe_empty(private)
    review.mkdir(parents=True,exist_ok=True); private.mkdir(parents=True,exist_ok=True)
    manifest_root=mp.parent
    ordered=sorted(cases,key=lambda x:blind_key(x["id"]))
    mapping=[]; reviewer_manifest=[]
    for n,c in enumerate(ordered,1):
        hid=f"H{n:03d}"; cid=c["id"]; d=review/hid; d.mkdir()
        src=(manifest_root/c["input_png"]).resolve()
        req(src.exists() and sha(src)==c["png_sha256"],f"source SHA mismatch: {cid}")
        shutil.copyfile(src,d/"source.png")
        view_hashes=[]
        for i,vid in enumerate(VIEW_IDS,1):
            row=by_render[(cid,vid)]
            p=rr/cid/f"{vid}.png"
            req(p.exists() and sha(p)==row["png_sha256"] and p.stat().st_size==row["bytes"],f"render mismatch: {cid}/{vid}")
            shutil.copyfile(p,d/f"view_{i:02d}.png")
            view_hashes.append({"view_ordinal":i,"png_sha256":row["png_sha256"]})
        (d/"index.html").write_text(html_page(hid),encoding="utf-8",newline="\n")
        mapping.append({"review_id":hid,"case_id":cid,"blind_key_sha256":blind_key(cid),
                        "source_png_sha256":c["png_sha256"],"views":view_hashes})
        reviewer_manifest.append({"review_id":hid,"source":"source.png",
                                  "views":[f"view_{i:02d}.png" for i in range(1,27)],
                                  "index":"index.html"})
    (review/"REVIEWER_MANIFEST.json").write_text(json.dumps({"stage":STAGE,"case_count":100,"cases":reviewer_manifest},indent=2)+"\n",encoding="utf-8")
    (private/"private_mapping.json").write_text(json.dumps({"stage":STAGE,"authorization_token":auth[TOKEN_KEY],"cases":mapping},indent=2)+"\n",encoding="utf-8")
    result={"stage":STAGE,"status":"COMPLETE","verdict":"D3_A2_BLINDED_BUNDLE_MATERIALIZATION_PASS",
            "case_count":100,"views_per_case":26,"fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,
            "d2_a_result_sha256":EXPECTED_D2A_SHA,"render_set_sha256":EXPECTED_RENDER_SET_SHA,
            "reviewer_root":str(review),"private_root":str(private),
            "human_review_authorized":False,"label_materialization_authorized":False}
    (private/"materialization_result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
