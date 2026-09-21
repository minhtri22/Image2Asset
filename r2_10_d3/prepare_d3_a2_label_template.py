from __future__ import annotations
import argparse,csv,json
from pathlib import Path
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--reviewer-manifest",required=True);ap.add_argument("--out",required=True);a=ap.parse_args()
    m=json.loads(Path(a.reviewer_manifest).read_text(encoding="utf-8"))
    ids=[x["review_id"] for x in m.get("cases",[])]
    exp=[f"H{i:03d}" for i in range(1,101)]
    if ids!=exp: raise RuntimeError("reviewer manifest IDs/order mismatch")
    out=Path(a.out)
    if out.exists(): raise RuntimeError("label template already exists")
    with out.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n");w.writerow(["review_id","review_label"])
        for rid in exp:w.writerow([rid,""])
    print(f"D3-A2 label template created: {out} rows=100")
if __name__=="__main__": main()
