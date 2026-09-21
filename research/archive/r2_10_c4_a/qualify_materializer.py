from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image

MANIFEST_SHA="b969572d36a8a4af0a0ff36a9ab4fc71a5c04d2e2cc0f983794208cafa920a0f"

def sha256_file(p: Path):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def rebind_source(root: Path, value: str):
    p=Path(value)
    if p.is_absolute() and p.exists(): return p
    norm=value.replace("\\","/")
    marker="/raw/"
    idx=norm.lower().find(marker)
    if idx>=0:
        rel=norm[idx+len(marker):]
        return root/"raw"/Path(rel)
    return p

def bg_policy(src, staged_rgb, bg):
    if not np.any(bg): return "no_background"
    if np.array_equal(staged_rgb[bg],src[bg]): return "preserve_source_rgb"
    vals=staged_rgb[bg]
    if np.all(vals==0): return "zero"
    if np.all(vals==255): return "white"
    return "other"

def reconstruct(src, alpha, policy):
    rgb=src.copy()
    bg=(alpha==0)
    if policy=="zero": rgb[bg]=0
    elif policy=="white": rgb[bg]=255
    elif policy=="preserve_source_rgb": pass
    else: raise RuntimeError(f"unsupported background policy {policy}")
    return np.dstack([rgb,alpha])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dataset-root",required=True)
    ap.add_argument("--out",default="r2_10_c4_a_materializer_qualification.json")
    a=ap.parse_args()
    root=Path(a.dataset_root).resolve()
    manifest_path=root/"staged500"/"manifest.json"
    if sha256_file(manifest_path)!=MANIFEST_SHA:
        raise RuntimeError("historical staged500 manifest SHA mismatch")
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    cases=manifest.get("cases",[])
    if len(cases)!=500: raise RuntimeError(f"expected 500 historical cases, got {len(cases)}")

    totals={"staged_sha_mismatch_cases":0,"alpha_mismatch_pixels":0,
            "foreground_rgb_mismatch_pixels":0,"fraction_mismatch_cases":0,
            "full_rgba_mismatch_pixels":0}
    pre=[]; policies=[]
    for c in cases:
        cid=c["id"]
        rgbp=rebind_source(root,c["source_rgb"])
        maskp=rebind_source(root,c["source_mask"])
        stagedp=root/"staged500"/c["input_png"]
        if not rgbp.exists() or not maskp.exists() or not stagedp.exists():
            raise RuntimeError(f"{cid}: missing historical source/staged file")
        sha_ok=(sha256_file(stagedp)==c["input_sha256"])
        totals["staged_sha_mismatch_cases"]+=int(not sha_ok)
        src=np.asarray(Image.open(rgbp).convert("RGB"),dtype=np.uint8)
        mask=np.asarray(Image.open(maskp).convert("L"),dtype=np.uint8)
        st=np.asarray(Image.open(stagedp).convert("RGBA"),dtype=np.uint8)
        if src.shape[:2]!=mask.shape or st.shape[:2]!=mask.shape:
            raise RuntimeError(f"{cid}: dimension mismatch")
        alpha=np.where(mask!=255,255,0).astype(np.uint8)
        am=int(np.count_nonzero(st[:,:,3]!=alpha))
        fg=(alpha==255); bg=~fg
        frm=int(np.count_nonzero(np.any(st[:,:,:3][fg]!=src[fg],axis=1))) if np.any(fg) else 0
        frac=float(np.count_nonzero(fg)/fg.size)
        fm=abs(frac-float(c["foreground_fraction"]))>1e-15
        pol=bg_policy(src,st[:,:,:3],bg)
        policies.append(pol)
        pre.append((c,cid,src,alpha,st,pol,sha_ok,am,frm,frac,fm))
        totals["alpha_mismatch_pixels"]+=am
        totals["foreground_rgb_mismatch_pixels"]+=frm
        totals["fraction_mismatch_cases"]+=int(fm)

    unique=sorted(set(policies))
    per=[]; derived_policy=None
    if len(unique)==1 and unique[0] in ("preserve_source_rgb","zero","white"):
        derived_policy=unique[0]
        for c,cid,src,alpha,st,pol,sha_ok,am,frm,frac,fm in pre:
            rec=reconstruct(src,alpha,derived_policy)
            full=int(np.count_nonzero(np.any(rec!=st,axis=2)))
            totals["full_rgba_mismatch_pixels"]+=full
            per.append({"case_id":cid,"staged_sha_match_manifest":sha_ok,
                        "alpha_mismatch_pixels":am,"foreground_rgb_mismatch_pixels":frm,
                        "foreground_fraction_derived":frac,"foreground_fraction_manifest":float(c["foreground_fraction"]),
                        "fraction_match":not fm,"background_policy":pol,
                        "full_rgba_mismatch_pixels":full})
    ok=(derived_policy is not None and len(per)==500 and
        all(v==0 for v in totals.values()))
    verdict="RGBA_MATERIALIZER_QUALIFIED" if ok else "RGBA_MATERIALIZER_NOT_QUALIFIED"
    out={"stage":"R2.10-C4-A","status":"COMPLETE","verdict":verdict,"historical_cases":500,
         "derived_background_rgb_policy":derived_policy,"observed_background_policies":unique,
         "totals":totals,"case_results":per,
         "fresh_rgba_materialization_performed":False,"reconstruction_performed":False,
         "scoring_performed":False,"review_labels_accessed":False,
         "gt_utility_metrics_accessed":False,"holdout_accessed":False}
    Path(a.out).write_text(json.dumps(out,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in out.items() if k!="case_results"},indent=2))
    if verdict!="RGBA_MATERIALIZER_QUALIFIED": raise SystemExit(2)

if __name__=="__main__": main()
