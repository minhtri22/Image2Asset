from __future__ import annotations
import argparse,json,os,urllib.request,urllib.error
from pathlib import Path

OBJECTS=[
"022_windex_bottle","030_fork","031_spoon","032_knife","033_spatula",
"038_padlock","040_large_marker","042_adjustable_wrench","043_phillips_screwdriver","044_flat_screwdriver"
]
BASE="http://ycb-benchmarks.s3-website-us-east-1.amazonaws.com/data/"
TEMPLATE=BASE+"berkeley/{object}/{object}_berkeley_rgbd.tgz"

def probe(url,timeout=30):
    headers={"User-Agent":"Image2Asset-R2.10-C2/1.0"}
    try:
        req=urllib.request.Request(url,headers=headers,method="HEAD")
        with urllib.request.urlopen(req,timeout=timeout) as r:
            n=r.headers.get("Content-Length")
            return {"requested_url":url,"final_url":r.geturl(),"http_status":getattr(r,"status",200),
                    "content_length_bytes":int(n) if n and n.isdigit() else None,
                    "probe_method":"HEAD","error":None}
    except Exception as head_err:
        try:
            h=dict(headers);h["Range"]="bytes=0-0"
            req=urllib.request.Request(url,headers=h,method="GET")
            with urllib.request.urlopen(req,timeout=timeout) as r:
                cr=r.headers.get("Content-Range")
                n=None
                if cr and "/" in cr:
                    tail=cr.rsplit("/",1)[1]
                    if tail.isdigit(): n=int(tail)
                if n is None:
                    cl=r.headers.get("Content-Length")
                    if cl and cl.isdigit(): n=int(cl)
                r.read(1)
                return {"requested_url":url,"final_url":r.geturl(),"http_status":getattr(r,"status",200),
                        "content_length_bytes":n,"probe_method":"RANGE_GET_0_0","error":None}
        except Exception as range_err:
            return {"requested_url":url,"final_url":None,"http_status":None,
                    "content_length_bytes":None,"probe_method":"FAILED",
                    "error":f"HEAD={type(head_err).__name__}: {head_err}; RANGE={type(range_err).__name__}: {range_err}"}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dataset-root",required=True)
    ap.add_argument("--out",default="r2_10_c2_remote_acquisition_preflight.json")
    a=ap.parse_args()
    root=Path(a.dataset_root).resolve()
    root.mkdir(parents=True,exist_ok=True)
    usage=os.statvfs(root) if hasattr(os,"statvfs") else None
    if usage:
        free=usage.f_bavail*usage.f_frsize
    else:
        import shutil
        free=shutil.disk_usage(root).free
    probes=[]
    for obj in OBJECTS:
        q=probe(TEMPLATE.format(object=obj))
        q["object_id"]=obj
        probes.append(q)
        print(obj,q["probe_method"],q["http_status"],q["content_length_bytes"],flush=True)
    ok=[q for q in probes if q["http_status"] and 200<=q["http_status"]<400 and q["content_length_bytes"] and q["content_length_bytes"]>0]
    verdict="REPAIRED_REMOTE_PREFLIGHT_PASS" if len(ok)==len(OBJECTS) else "REPAIRED_REMOTE_PREFLIGHT_FAIL"
    sizes=[q["content_length_bytes"] for q in ok]
    out={
      "stage":"R2.10-C2.1","status":"COMPLETE","verdict":verdict,
      "source_family":"berkeley_rgbd",
      "base_url":BASE,
      "objects":OBJECTS,
      "probes":probes,
      "reachable_with_positive_size":len(ok),
      "archive_count":len(OBJECTS),
      "total_compressed_bytes":sum(sizes) if len(sizes)==len(OBJECTS) else None,
      "max_single_archive_bytes":max(sizes) if sizes else None,
      "dataset_root":str(root),
      "free_space_bytes":free,
      "archive_download_performed":False,
      "extraction_performed":False,
      "generation_performed":False,
      "review_labels_accessed":False,
      "holdout_accessed":False
    }
    Path(a.out).write_text(json.dumps(out,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in out.items() if k!="probes"},indent=2))
    if verdict!="REMOTE_ACQUISITION_PREFLIGHT_PASS":
        raise SystemExit(2)

if __name__=="__main__": main()
