from __future__ import annotations
import argparse,hashlib,json,re
from pathlib import Path
EXPECTED=[f"H{i:03d}" for i in range(1,101)]
VIEW_FILES=[f"view_{i:02d}.png" for i in range(1,27)]
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def req(v,m):
    if not v:raise RuntimeError(m)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--reviewer-root",required=True);ap.add_argument("--private-mapping",required=True);ap.add_argument("--out",required=True)
    a=ap.parse_args();root=Path(a.reviewer_root).resolve();mp=Path(a.private_mapping).resolve();out=Path(a.out)
    req(root.is_dir() and mp.is_file(),"reviewer root/private mapping missing")
    mapping=json.loads(mp.read_text(encoding="utf-8"));rows=mapping.get("cases",[])
    req([x["review_id"] for x in rows]==EXPECTED,"private mapping H-order mismatch")
    dirs=sorted([p.name for p in root.iterdir() if p.is_dir()])
    req(dirs==EXPECTED,"reviewer dirs must be exact H001..H100")
    rm=json.loads((root/"REVIEWER_MANIFEST.json").read_text(encoding="utf-8"))
    rcases=rm.get("cases",[])
    req([x["review_id"] for x in rcases]==EXPECTED,"reviewer manifest IDs mismatch")
    forbidden_keys={"case_id","object_id","source_png_sha256","png_sha256","blind_key_sha256"}
    for x in rcases:
        req(not(forbidden_keys & set(x.keys())),"reviewer manifest contains private key/hash")
        req(x.get("source")=="source.png" and x.get("views")==VIEW_FILES and x.get("index")=="index.html","reviewer manifest file layout drift")
    bundle_rows=[]
    private_ids={x["case_id"] for x in rows}
    private_hashes=set()
    for x in rows:
        private_hashes.add(x["source_png_sha256"])
        private_hashes.update(v["png_sha256"] for v in x["views"])
    for x in rows:
        hid=x["review_id"];d=root/hid
        expected_files={"source.png","index.html",*VIEW_FILES}
        req({p.name for p in d.iterdir() if p.is_file()}==expected_files,f"{hid}: file set mismatch")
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
    payload="".join(hid+"\0"+sh+"\0"+"|".join(vh)+"\n" for hid,sh,vh in bundle_rows).encode()
    digest=hashlib.sha256(payload).hexdigest()
    report={"stage":"R2.10-D3-A2-BUNDLE-INTEGRITY-AUDIT","status":"COMPLETE","verdict":"D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS",
            "case_count":100,"views_per_case":26,"private_mapping_sha256":sha(mp),"reviewer_bundle_set_sha256":digest,
            "case_specific_identifier_leak":False,"canonical_hash_leak":False,"network_content":False,
            "human_review_authorized":False,"label_materialization_authorized":False}
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
