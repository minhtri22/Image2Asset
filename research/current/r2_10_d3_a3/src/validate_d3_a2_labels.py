from __future__ import annotations
import argparse,csv,hashlib,json
from pathlib import Path
ALLOWED={"accept","borderline","reject"}
EXPECTED=[f"H{i:03d}" for i in range(1,101)]
def digest(rows):
    return hashlib.sha256("".join(f"{rid}\0{lab}\n" for rid,lab in rows).encode()).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--labels",required=True);ap.add_argument("--canonical-out",required=True);ap.add_argument("--result",required=True);a=ap.parse_args()
    src=Path(a.labels);co=Path(a.canonical_out);ro=Path(a.result)
    if co.exists() or ro.exists(): raise RuntimeError("canonical/result output already exists")
    with src.open("r",encoding="utf-8-sig",newline="") as f:
        r=csv.DictReader(f)
        if r.fieldnames!=["review_id","review_label"]: raise RuntimeError("primary label columns must be exactly review_id,review_label")
        rows=[(x["review_id"].strip(),x["review_label"].strip()) for x in r]
    if len(rows)!=100: raise RuntimeError("label row count != 100")
    if [x[0] for x in rows]!=EXPECTED: raise RuntimeError("review IDs/order must be exactly H001..H100")
    if len({x[0] for x in rows})!=100: raise RuntimeError("duplicate review IDs")
    bad=[x for x in rows if x[1] not in ALLOWED]
    if bad: raise RuntimeError(f"invalid/blank labels: {bad[:5]}")
    with co.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n");w.writerow(["review_id","review_label"]);w.writerows(rows)
    d=digest(rows)
    result={"stage":"R2.10-D3-A2-LABEL-COLLECTION","status":"COMPLETE","verdict":"D3_A2_OPAQUE_LABEL_COLLECTION_COMPLETE",
            "row_count":100,"label_counts":{k:sum(l==k for _,l in rows) for k in sorted(ALLOWED)},
            "label_set_sha256":d,"canonical_labels_sha256":sha(co),"case_id_mapping_joined":False,"candidate_scores_attached":False,
            "discrimination_evaluation_authorized":False,"threshold_selection_authorized":False}
    ro.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
