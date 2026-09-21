from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
EXPECTED=[f"H{i:03d}" for i in range(1,101)]
VIEW_FILES=[f"view_{i:02d}.png" for i in range(1,27)]
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]
SALT="R2.10-D3-A2-BLIND-ORDER-v1"
EXPECTED_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
EXPECTED_D2A_SHA="02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62"
EXPECTED_RENDER_SET_SHA="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e"
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def req(v,m):
    if not v:raise RuntimeError(m)
def blind_key(cid):return hashlib.sha256((SALT+"\0"+cid).encode()).hexdigest()
def render_digest(rows):
    return hashlib.sha256("".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows).encode()).hexdigest()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--reviewer-root",required=True);ap.add_argument("--private-mapping",required=True)
    ap.add_argument("--fresh-manifest",required=True);ap.add_argument("--d2a-result",required=True);ap.add_argument("--out",required=True)
    a=ap.parse_args()
    root=Path(a.reviewer_root).resolve();mp=Path(a.private_mapping).resolve();fm=Path(a.fresh_manifest).resolve();dr=Path(a.d2a_result).resolve();out=Path(a.out)
    req(root.is_dir() and mp.is_file() and fm.is_file() and dr.is_file(),"required audit input missing")
    req(sha(fm)==EXPECTED_MANIFEST_SHA,"fresh manifest SHA mismatch")
    req(sha(dr)==EXPECTED_D2A_SHA,"D2-A result SHA mismatch")
    fresh=json.loads(fm.read_text(encoding="utf-8"));d2a=json.loads(dr.read_text(encoding="utf-8"))
    fcases=fresh.get("cases",[]);renders=d2a.get("renders",[])
    req(len(fcases)==100 and len({x["id"] for x in fcases})==100,"fresh exact100 mismatch")
    req(len(renders)==2600 and render_digest(renders)==EXPECTED_RENDER_SET_SHA,"D2-A render set mismatch")
    source_by={x["id"]:x["png_sha256"] for x in fcases}
    render_by={(x["case_id"],x["view_id"]):(x["png_sha256"],x["bytes"]) for x in renders}
    mapping=json.loads(mp.read_text(encoding="utf-8"));rows=mapping.get("cases",[])
    req(len(rows)==100 and [x["review_id"] for x in rows]==EXPECTED,"private mapping H-order mismatch")
    req(len({x["case_id"] for x in rows})==100 and set(x["case_id"] for x in rows)==set(source_by),"private mapping case set mismatch")
    expected_case_order=sorted(source_by,key=blind_key)
    req([x["case_id"] for x in rows]==expected_case_order,"private mapping blind-order mismatch")
    for i,x in enumerate(rows,1):
        req(x["review_id"]==f"H{i:03d}","opaque ID assignment mismatch")
        req(x["blind_key_sha256"]==blind_key(x["case_id"]),"blind key mismatch")
        req(x["source_png_sha256"]==source_by[x["case_id"]],"private source hash not bound to fresh manifest")
        req(len(x["views"])==26,"private view count mismatch")
        for j,v in enumerate(x["views"],1):
            exp=render_by[(x["case_id"],VIEW_IDS[j-1])][0]
            req(v["view_ordinal"]==j and v["png_sha256"]==exp,"private render mapping mismatch")
    top_files=sorted(p.name for p in root.iterdir() if p.is_file())
    req(top_files==["REVIEWER_MANIFEST.json"],"reviewer root top-level file set mismatch")
    dirs=sorted([p.name for p in root.iterdir() if p.is_dir()]);req(dirs==EXPECTED,"reviewer dirs must be exact H001..H100")
    rm=json.loads((root/"REVIEWER_MANIFEST.json").read_text(encoding="utf-8"));rcases=rm.get("cases",[])
    req(set(rm.keys())=={"stage","case_count","cases"} and rm.get("case_count")==100,"reviewer manifest top-level schema drift")
    req([x["review_id"] for x in rcases]==EXPECTED,"reviewer manifest IDs mismatch")
    for x in rcases:
        req(set(x.keys())=={"review_id","source","views","index"},"reviewer manifest contains private/extra fields")
        req(x["source"]=="source.png" and x["views"]==VIEW_FILES and x["index"]=="index.html","reviewer manifest file layout drift")
    bundle_rows=[];private_ids={x["case_id"] for x in rows};private_hashes={h for x in rows for h in [x["source_png_sha256"],*[v["png_sha256"] for v in x["views"]]]}
    for x in rows:
        hid=x["review_id"];d=root/hid;expected_files={"source.png","index.html",*VIEW_FILES}
        req({p.name for p in d.iterdir() if p.is_file()}==expected_files,f"{hid}: file set mismatch")
        req(not any(p.is_dir() for p in d.iterdir()),f"{hid}: unexpected subdirectory")
        req(sha(d/"source.png")==x["source_png_sha256"],f"{hid}: source hash mismatch")
        vh=[]
        for i,v in enumerate(x["views"],1):
            p=d/f"view_{i:02d}.png";req(sha(p)==v["png_sha256"],f"{hid}: view hash mismatch");vh.append(v["png_sha256"])
        txt=(d/"index.html").read_text(encoding="utf-8")
        req("http://" not in txt and "https://" not in txt and "<script" not in txt.lower(),f"{hid}: network/script content")
        req(all(cid not in txt for cid in private_ids),f"{hid}: case ID leak in HTML")
        req(all(h not in txt for h in private_hashes),f"{hid}: canonical hash leak in HTML")
        bundle_rows.append((hid,x["source_png_sha256"],vh))
    rtxt=(root/"REVIEWER_MANIFEST.json").read_text(encoding="utf-8")
    req(all(cid not in rtxt for cid in private_ids),"case ID leak in reviewer manifest")
    req(all(h not in rtxt for h in private_hashes),"hash leak in reviewer manifest")
    payload="".join(hid+"\0"+sh+"\0"+"|".join(vh)+"\n" for hid,sh,vh in bundle_rows).encode();digest=hashlib.sha256(payload).hexdigest()
    report={"stage":"R2.10-D3-A2-BUNDLE-INTEGRITY-AUDIT","status":"COMPLETE","verdict":"D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS",
            "case_count":100,"views_per_case":26,"fresh_manifest_sha256":EXPECTED_MANIFEST_SHA,"d2_a_result_sha256":EXPECTED_D2A_SHA,
            "render_set_sha256":EXPECTED_RENDER_SET_SHA,"private_mapping_sha256":sha(mp),"reviewer_manifest_sha256":sha(root/"REVIEWER_MANIFEST.json"),
            "reviewer_bundle_set_sha256":digest,"case_specific_identifier_leak":False,"canonical_hash_leak":False,"network_content":False,
            "human_review_authorized":False,"label_materialization_authorized":False}
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
