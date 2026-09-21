from __future__ import annotations
import importlib.util, math, sys
from collections import defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parent
HIST_XF0=REPO/"r2_6_xf0"/"run_xf0.py"
HIST_SCORE=REPO/"r2_7_a"/"score_from_xf0.py"

EXPECTED_XF0_BLOB="34165da75d6836764892b57bb537987995d8f242"
EXPECTED_XFEAT_LIB_BLOB="ac3ad368957b028e2a70e62ac2b34a840270f368"
EXPECTED_SCORE_BLOB="303e5cb4f2f7528112923c2f8451c2cfe6d9c355"
PINNED_COMMIT="e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
PINNED_WEIGHT_BLOB="9da942e9c7406b8add3746bf98d4b1840233cd92"
TOP_K=1024
DETECTION_THRESHOLD=0.05

def _load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(m)
    return m

_hist_xf0=_load("r2_10_hist_xf0",HIST_XF0)
_hist_score=_load("r2_10_hist_xfeat_score",HIST_SCORE)

# Reuse, do not reimplement, frozen historical primitives.
verify_xfeat_repo=_hist_xf0.verify_xfeat_repo
to_xfeat_tensor=_hist_xf0.to_xfeat_tensor
crop_square_rgba=_hist_xf0.crop_square_rgba
DIRECTIONS=_hist_xf0.DIRECTIONS
mutual_nn_no_cutoff=_hist_xf0.mutual_nn_no_cutoff
safe_stats=_hist_xf0.safe_stats
coverage_sym=_hist_score.coverage_sym
candidate_view_score=_hist_score.candidate_view_score
expected_view_ids=_hist_score.expected_view_ids

if _hist_xf0.PINNED_COMMIT != PINNED_COMMIT: raise RuntimeError("historical XFeat commit constant drift")
if _hist_xf0.PINNED_WEIGHT_BLOB != PINNED_WEIGHT_BLOB: raise RuntimeError("historical XFeat weight constant drift")
if _hist_xf0.TOP_K != TOP_K: raise RuntimeError("historical top_k drift")
if _hist_xf0.DETECTION_THRESHOLD != DETECTION_THRESHOLD: raise RuntimeError("historical detection threshold drift")

def score_pair_rows(pair_rows, case_order):
    views=expected_view_ids()
    by=defaultdict(list); seen=set()
    diagnostic=[]
    for row in pair_rows:
        key=(row["review_id"],row["view_id"])
        if key in seen: raise RuntimeError(f"duplicate pair row: {key}")
        seen.add(key)
        if row["view_id"] not in views: raise RuntimeError(f"unexpected view_id: {row['view_id']}")
        ns=int(row["source_keypoints"]); nr=int(row["render_keypoints"]); nm=int(row["mutual_matches"])
        if min(ns,nr,nm)<0: raise RuntimeError(f"negative counts: {key}")
        if nm>min(ns,nr): raise RuntimeError(f"mutual_matches exceeds keypoints: {key}")
        med_raw=row.get("median_match_cosine")
        if nm>0:
            if med_raw in ("",None): raise RuntimeError(f"missing median cosine: {key}")
            med=float(med_raw)
            if not math.isfinite(med) or med < -1.000001 or med > 1.000001:
                raise RuntimeError(f"invalid median cosine: {key}")
        else:
            med=0.0
        cov=coverage_sym(nm,ns,nr)
        vs=candidate_view_score(nm,ns,nr,med)
        q={"review_id":row["review_id"],"case_id":row["case_id"],"object_id":row["object_id"],
           "view_id":row["view_id"],"source_keypoints":ns,"render_keypoints":nr,
           "mutual_matches":nm,"median_match_cosine":med,"coverage_sym":cov,"view_score":vs}
        diagnostic.append(q); by[row["review_id"]].append(q)

    if len(by)!=len(case_order): raise RuntimeError(f"case count mismatch: {len(by)} != {len(case_order)}")
    out=[]
    for meta in case_order:
        rid=meta["review_id"]; rr=by.get(rid,[])
        if len(rr)!=26 or {x["view_id"] for x in rr}!=views:
            raise RuntimeError(f"{rid}: exact frozen 26-view set mismatch")
        if len({x["case_id"] for x in rr})!=1 or len({x["object_id"] for x in rr})!=1:
            raise RuntimeError(f"{rid}: inconsistent case/object metadata")
        if rr[0]["case_id"]!=meta["case_id"] or rr[0]["object_id"]!=meta["object_id"]:
            raise RuntimeError(f"{rid}: metadata mismatch")
        best=sorted(rr,key=lambda x:(-x["view_score"],-x["mutual_matches"],-x["median_match_cosine"],x["view_id"]))[0]
        out.append({"review_id":rid,"case_id":best["case_id"],"object_id":best["object_id"],
                    "score":best["view_score"],"outer_fold":best["object_id"],"best_view":best["view_id"]})
    return out,diagnostic

def extract_pair_rows(cases,dataset_root,renders_root,xfeat_repo):
    # Model imports are deliberately inside the fresh-execution function.
    xrepo,head,blob=verify_xfeat_repo(xfeat_repo)
    if head!=PINNED_COMMIT or blob!=PINNED_WEIGHT_BLOB:
        raise RuntimeError("XFeat identity drift")
    if str(xrepo) not in sys.path: sys.path.insert(0,str(xrepo))
    import torch
    from modules.xfeat import XFeat

    device="cpu"
    model=XFeat(weights=str(xrepo/"weights"/"xfeat.pt"),top_k=TOP_K,detection_threshold=DETECTION_THRESHOLD)
    model=model.to(device); model.dev=torch.device(device); model.net=model.net.to(device).eval()

    dataset_root=Path(dataset_root); renders_root=Path(renders_root)
    pair_rows=[]
    for r in cases:
        srcp=dataset_root/"staged500"/"images"/f"{r['case_id']}.png"
        simg,_=crop_square_rgba(__import__("PIL").Image.open(srcp),out_size=256,grayscale=False)
        sx=to_xfeat_tensor(simg,torch,device)
        with torch.inference_mode():
            so=model.detectAndCompute(sx,top_k=TOP_K,detection_threshold=DETECTION_THRESHOLD)[0]
        sk=so["keypoints"].detach().cpu().numpy()
        sd=so["descriptors"].detach().cpu().numpy()

        for view_id,_ in DIRECTIONS:
            rp=renders_root/r["review_id"]/f"{view_id}.png"
            rim,_=crop_square_rgba(__import__("PIL").Image.open(rp),out_size=256,grayscale=False)
            rx=to_xfeat_tensor(rim,torch,device)
            with torch.inference_mode():
                ro=model.detectAndCompute(rx,top_k=TOP_K,detection_threshold=DETECTION_THRESHOLD)[0]
            rk=ro["keypoints"].detach().cpu().numpy()
            rd=ro["descriptors"].detach().cpu().numpy()
            _,_,ms=mutual_nn_no_cutoff(sd,rd)
            st=safe_stats(ms)
            nm=int(len(ms)); ns=int(len(sk)); nr=int(len(rk))
            pair_rows.append({
                "review_id":r["review_id"],"case_id":r["case_id"],"object_id":r["object_id"],"view_id":view_id,
                "source_keypoints":ns,"render_keypoints":nr,"mutual_matches":nm,
                "mean_match_cosine":st["mean"],"median_match_cosine":st["median"],"q10_match_cosine":st["q10"],
                "source_match_coverage":None if ns==0 else nm/ns,
                "render_match_coverage":None if nr==0 else nm/nr,
            })
    expected=len(cases)*26
    if len(pair_rows)!=expected: raise RuntimeError(f"pair count mismatch: {len(pair_rows)} != {expected}")
    return pair_rows,{"xfeat_repo_commit":head,"xfeat_weight_git_blob_sha1":blob,
                      "top_k":TOP_K,"detection_threshold":DETECTION_THRESHOLD,
                      "device":"cpu","cases":len(cases),"views_per_case":26,"pairs":expected}
