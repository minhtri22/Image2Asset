from __future__ import annotations
import json
import math
import numpy as np

STAGE = "R2.10-D3-B2-SPECIFICATION-QA"
SPEC_BLOB = "c7f9947475bd2cfc03bcb280e5668d146590c70a"
CONTRACT_BLOB = "497cb83cff5b5a2f96f2441dc15b13c5ae92bc4d"
DINO_SCORER_BLOB = "dbb7a656a114b9a168320a1d2f8ef23dbbfb6c9f"
DINO_LIB_BLOB = "f33e781faae20c51a1735ae1d7a116caac626b5c"
DINO_SOURCE_BLOB = "81dcaeb26e00168ee4b8eb483672b81b221fdb95"
XFEAT_ADAPTER_BLOB = "7b7468f2ca03aa1cd333907d73887c76533cfc5e"
XFEAT_LIB_BLOB = "ac3ad368957b028e2a70e62ac2b34a840270f368"
XFEAT_UPSTREAM_XFEAT_BLOB = "ce6c512d10d1e060e2264ba71725f81a3d31f0d4"
XFEAT_UPSTREAM_MODEL_BLOB = "57539fd35f881348b6bf9887738c7b56a6cbea4f"
PCA_WIDTH = 64
DINO_WIDTH = 768
GRID = 14
CELLS = GRID * GRID
XFEAT_WIDTH = 64
RIDGE_LAMBDA = 1e-3
MAX_XFEAT = 1024
FORBIDDEN_SCORE_KEYS = {
    "review_label", "utility", "label", "decision", "accept", "reject", "borderline",
    "private_mapping", "threshold", "product_risk"
}

def canonical_json_bytes(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")

def _l2_rows(x, eps=1e-12):
    x=np.asarray(x,dtype=np.float64)
    if x.ndim != 2:
        raise ValueError("expected matrix")
    n=np.linalg.norm(x,axis=1,keepdims=True)
    out=np.zeros_like(x)
    ok=n[:,0] > eps
    out[ok]=x[ok]/n[ok]
    return out

def fit_pca64(tokens):
    x=np.asarray(tokens,dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != DINO_WIDTH:
        raise ValueError("DINO training tokens must be Nx768")
    if not np.isfinite(x).all():
        raise ValueError("non-finite DINO training token")
    mean=x.mean(axis=0)
    xc=x-mean
    _,s,vt=np.linalg.svd(xc,full_matrices=False)
    if s.size == 0:
        raise ValueError("empty PCA spectrum")
    tol=s[0]*max(xc.shape)*np.finfo(np.float64).eps
    rank=int(np.count_nonzero(s>tol))
    if rank < PCA_WIDTH:
        raise ValueError("PCA rank < 64")
    components=vt[:PCA_WIDTH].copy()
    for i,row in enumerate(components):
        a=np.abs(row)
        pivot=int(np.flatnonzero(a==a.max())[0])
        if row[pivot] < 0:
            components[i] *= -1.0
    return mean,components

def transform_dino(tokens, foreground, mean, components):
    x=np.asarray(tokens,dtype=np.float64)
    fg=np.asarray(foreground,dtype=bool)
    mean=np.asarray(mean,dtype=np.float64)
    components=np.asarray(components,dtype=np.float64)
    if x.shape != (CELLS,DINO_WIDTH) or fg.shape != (CELLS,):
        raise ValueError("DINO case interface mismatch")
    if mean.shape != (DINO_WIDTH,) or components.shape != (PCA_WIDTH,DINO_WIDTH):
        raise ValueError("PCA interface mismatch")
    if not np.isfinite(x).all():
        raise ValueError("non-finite DINO token")
    z=(x-mean)@components.T
    z=_l2_rows(z)
    z[~fg]=0.0
    if not np.isfinite(z).all():
        raise ValueError("non-finite DINO projection")
    return z

def _cell_index(x,y):
    if not (math.isfinite(float(x)) and math.isfinite(float(y))):
        raise ValueError("non-finite keypoint")
    if x < 0 or y < 0 or x > 256 or y > 256:
        raise ValueError("keypoint outside 256x256 crop")
    cx=min(13,int(math.floor(GRID*float(x)/256.0)))
    cy=min(13,int(math.floor(GRID*float(y)/256.0)))
    return GRID*cy+cx

def xfeat_to_grid(keypoints, scores, descriptors):
    k=np.asarray(keypoints,dtype=np.float64)
    q=np.asarray(scores,dtype=np.float64)
    z=np.asarray(descriptors,dtype=np.float64)
    if k.ndim != 2 or k.shape[1:] != (2,) or q.shape != (len(k),) or z.shape != (len(k),XFEAT_WIDTH):
        raise ValueError("XFeat interface mismatch")
    if len(k) > MAX_XFEAT:
        raise ValueError("XFeat N > 1024")
    if not (np.isfinite(k).all() and np.isfinite(q).all() and np.isfinite(z).all()):
        raise ValueError("non-finite XFeat output")
    if len(k) and not np.all(q > 0):
        raise ValueError("XFeat returned valid score must be > 0")
    z=_l2_rows(z)
    acc=np.zeros((CELLS,XFEAT_WIDTH),dtype=np.float64)
    qsum=np.zeros(CELLS,dtype=np.float64)
    gate=np.zeros(CELLS,dtype=np.float64)
    active=np.zeros(CELLS,dtype=bool)
    for xy,qq,zz in zip(k,q,z):
        c=_cell_index(xy[0],xy[1])
        acc[c] += qq*zz
        qsum[c] += qq
        gate[c] = max(gate[c],float(qq))
        active[c] = True
    idx=np.flatnonzero(active)
    if len(idx):
        acc[idx] /= qsum[idx,None]
        acc[idx] = _l2_rows(acc[idx])
    return acc,gate,active

def fit_ridge(dino_cells,xfeat_cells,lam=RIDGE_LAMBDA):
    d=np.asarray(dino_cells,dtype=np.float64)
    x=np.asarray(xfeat_cells,dtype=np.float64)
    if d.ndim != 2 or x.ndim != 2 or d.shape != x.shape or d.shape[1] != PCA_WIDTH:
        raise ValueError("ridge interface mismatch")
    if not (np.isfinite(d).all() and np.isfinite(x).all()):
        raise ValueError("non-finite ridge input")
    if lam != RIDGE_LAMBDA:
        raise ValueError("ridge lambda drift")
    return np.linalg.solve(d.T@d + lam*np.eye(PCA_WIDTH), d.T@x)

def fused_tokens(dino, dino_active, xfeat, gate, xfeat_active, arm, ridge=None):
    d=np.asarray(dino,dtype=np.float64)
    x=np.asarray(xfeat,dtype=np.float64)
    da=np.asarray(dino_active,dtype=bool)
    xa=np.asarray(xfeat_active,dtype=bool)
    g=np.asarray(gate,dtype=np.float64)
    if d.shape != (CELLS,PCA_WIDTH) or x.shape != (CELLS,XFEAT_WIDTH):
        raise ValueError("canonical block shape drift")
    if da.shape != (CELLS,) or xa.shape != (CELLS,) or g.shape != (CELLS,):
        raise ValueError("canonical mask/gate shape drift")
    active=da|xa
    if arm == "A":
        second=x.copy()
    elif arm == "B":
        second=g[:,None]*x
    elif arm == "C":
        if ridge is None or np.asarray(ridge).shape != (PCA_WIDTH,XFEAT_WIDTH):
            raise ValueError("Arm C ridge missing")
        second=np.zeros_like(x)
        both=da&xa
        xonly=(~da)&xa
        second[both]=x[both]-d[both]@np.asarray(ridge,dtype=np.float64)
        second[xonly]=x[xonly]
        second=_l2_rows(second)
    else:
        raise ValueError("unknown arm")
    f=np.concatenate([d,second],axis=1)
    n=np.linalg.norm(f,axis=1)
    if np.any(active & (n <= 1e-12)):
        raise ValueError("zero-norm active fused token")
    out=np.zeros_like(f)
    out[active]=f[active]/n[active,None]
    return out,active

def symmetric_nn_view_score(source_tokens,source_active,render_tokens,render_active):
    s=np.asarray(source_tokens,dtype=np.float64)[np.asarray(source_active,dtype=bool)]
    r=np.asarray(render_tokens,dtype=np.float64)[np.asarray(render_active,dtype=bool)]
    if len(s)==0 or len(r)==0:
        raise ValueError("empty active token set")
    m=s@r.T
    return float(0.5*(m.max(axis=1).mean()+m.max(axis=0).mean()))

def case_score(view_scores):
    v=[float(x) for x in view_scores]
    if len(v) != 26 or not all(math.isfinite(x) for x in v):
        raise ValueError("exact 26 finite view scores required")
    return max(v)

def leave_one_cluster_out(clusters):
    c=tuple(clusters)
    if len(c)!=20 or len(set(c))!=20:
        raise ValueError("exact 20 unique clusters required")
    return tuple((c[i], tuple(x for j,x in enumerate(c) if j!=i)) for i in range(20))

def assert_score_plane_label_free(rows):
    for r in rows:
        bad=FORBIDDEN_SCORE_KEYS.intersection(r)
        if bad:
            raise ValueError("label/downstream field in frozen score plane: "+",".join(sorted(bad)))
    return True

def run_synthetic_suite():
    rng=np.random.default_rng(20260923)
    checks=[]
    def check(name,cond):
        checks.append({"check":name,"result":"PASS" if bool(cond) else "FAIL"})

    train=rng.normal(size=(160,DINO_WIDTH))
    mean1,c1=fit_pca64(train)
    mean2,c2=fit_pca64(train.copy())
    check("pca_exact_768_to_64", mean1.shape==(768,) and c1.shape==(64,768))
    check("pca_repeat_identical", np.array_equal(mean1,mean2) and np.array_equal(c1,c2))
    pivots=[]
    for row in c1:
        a=np.abs(row); idx=int(np.flatnonzero(a==a.max())[0]); pivots.append(row[idx] > 0)
    check("pca_sign_rule", all(pivots))
    rank_fail=False
    try: fit_pca64(np.ones((80,DINO_WIDTH)))
    except ValueError: rank_fail=True
    check("pca_rank_guard",rank_fail)

    toks=rng.normal(size=(CELLS,DINO_WIDTH))
    fg=np.zeros(CELLS,dtype=bool); fg[:97]=True
    d=transform_dino(toks,fg,mean1,c1)
    check("dino_projection_shape",d.shape==(196,64))
    check("dino_foreground_l2",np.allclose(np.linalg.norm(d[fg],axis=1),1.0))
    check("dino_background_zero",np.array_equal(d[~fg],np.zeros_like(d[~fg])))

    kp=np.asarray([[0.0,0.0],[1.0,1.0],[128.0,128.0],[255.999,255.999],[256.0,256.0]])
    qs=np.asarray([0.2,0.8,0.5,0.4,0.6])
    zd=rng.normal(size=(5,64))
    x,g,xa=xfeat_to_grid(kp,qs,zd)
    check("csp_lower_boundary",_cell_index(0,0)==0)
    check("csp_center",_cell_index(128,128)==105)
    check("csp_upper_boundary",_cell_index(256,256)==195)
    oor=False
    try:_cell_index(256.0001,12)
    except ValueError:oor=True
    check("csp_out_of_range_guard",oor)
    check("xfeat_grid_shapes",x.shape==(196,64) and g.shape==(196,) and xa.shape==(196,))
    check("xfeat_gate_is_cell_max",math.isclose(g[0],0.8) and math.isclose(g[195],0.6))
    check("xfeat_active_union_basis",int(xa.sum())==3)

    for arm in ("A","B"):
        f,a=fused_tokens(d,fg,x,g,xa,arm)
        check(f"arm_{arm}_shape",f.shape==(196,128))
        check(f"arm_{arm}_active_l2",np.allclose(np.linalg.norm(f[a],axis=1),1.0))
    fa,aa=fused_tokens(d,fg,x,g,xa,"A")
    fb,ab=fused_tokens(d,fg,x,g,xa,"B")
    check("arm_B_is_nontrivial_gate",not np.allclose(fa[aa&xa],fb[ab&xa]))

    dtrain=_l2_rows(rng.normal(size=(256,64)))
    true_w=rng.normal(scale=0.08,size=(64,64))
    xtrain=dtrain@true_w
    W=fit_ridge(dtrain,xtrain)
    raw=float(np.linalg.norm(xtrain))
    resid=float(np.linalg.norm(xtrain-dtrain@W))
    check("ridge_shape",W.shape==(64,64))
    check("ridge_residual_reduces_predictable_component",resid < raw*0.01)
    fc,ac=fused_tokens(d,fg,x,g,xa,"C",W)
    check("arm_C_shape",fc.shape==(196,128))
    check("arm_C_active_l2",np.allclose(np.linalg.norm(fc[ac],axis=1),1.0))
    xonly=np.flatnonzero(xa & ~fg)
    if len(xonly):
        c=xonly[0]
        check("arm_C_xonly_preserved",np.allclose(fc[c,64:],x[c]))
    else:
        check("arm_C_xonly_preserved",False)

    check("symmetric_nn_identity_score",math.isclose(symmetric_nn_view_score(fa,aa,fa,aa),1.0,abs_tol=1e-12))
    views=[-0.5 + i/25 for i in range(26)]
    check("case_score_max26",math.isclose(case_score(views),max(views)))

    clusters=[f"C{i:02d}" for i in range(20)]
    folds=leave_one_cluster_out(clusters)
    check("loocv_exact_20_folds",len(folds)==20)
    check("loocv_heldout_excluded",all(h not in tr and len(tr)==19 for h,tr in folds))
    clean=[{"case_id":"c1","cohort":"spent","object_id":"o1","score":0.1}]
    check("score_freeze_clean_accepts",assert_score_plane_label_free(clean))
    blocked=False
    try:assert_score_plane_label_free([{"case_id":"c1","score":0.1,"review_label":"reject"}])
    except ValueError:blocked=True
    check("score_freeze_label_guard",blocked)

    failed=[c for c in checks if c["result"]!="PASS"]
    return {
      "stage":STAGE,
      "checks":checks,
      "checks_passed":len(checks)-len(failed),
      "checks_failed":len(failed),
      "verdict":"D3_B2_SYNTHETIC_SPEC_QA_PASS" if not failed else "D3_B2_SYNTHETIC_SPEC_QA_FAIL",
      "scientific_feature_extraction_performed":False,
      "scientific_case_scoring_performed":False,
      "spent_labels_read":False,
      "fresh_validation_performed":False,
      "holdout100":"SEALED"
    }

def git_blob(repo_root, relpath):
    import subprocess
    from pathlib import Path
    p=Path(repo_root)/relpath
    cp=subprocess.run(["git","-C",str(repo_root),"hash-object",str(p)],capture_output=True,text=True,check=True)
    return cp.stdout.strip()

def run_static_local(repo_root, xfeat_root):
    import subprocess
    from pathlib import Path
    root=Path(repo_root)
    xroot=Path(xfeat_root)
    checks=[]
    def check(name,cond):
        checks.append({"check":name,"result":"PASS" if bool(cond) else "FAIL"})
    check("spec_blob",git_blob(root,"governance/docs/R2_10_D3_B2_REPRESENTATION_LEVEL_COMPLEMENTARY_FUSION_SPECIFICATION.md")==SPEC_BLOB)
    check("contract_blob",git_blob(root,"governance/contracts/r2_10_d3_b2_representation_fusion_spec.json")==CONTRACT_BLOB)
    ds=(root/"research/archive/r2_4_b/scripts/score_po_dino.py").read_text(encoding="utf-8")
    dl=(root/"research/archive/r2_4_b/scripts/po_dino_lib.py").read_text(encoding="utf-8")
    dc=(root/"research/archive/r2_4_b/scripts/dino_source.py").read_text(encoding="utf-8")
    xa=(root/"research/archive/r2_10_d2/xfeat_fresh_adapter.py").read_text(encoding="utf-8")
    check("dino_scorer_blob",git_blob(root,"research/archive/r2_4_b/scripts/score_po_dino.py")==DINO_SCORER_BLOB)
    check("dino_lib_blob",git_blob(root,"research/archive/r2_4_b/scripts/po_dino_lib.py")==DINO_LIB_BLOB)
    check("dino_source_blob",git_blob(root,"research/archive/r2_4_b/scripts/dino_source.py")==DINO_SOURCE_BLOB)
    check("dino_pre_scalar_last_hidden_state","last_hidden_state[0,1:]" in ds)
    check("dino_patch_grid_square_guard","grid=int(round(math.sqrt(h.shape[0])))" in ds and "grid*grid!=h.shape[0]" in ds)
    check("dino_hidden_size_768","'hidden_size':768" in dc)
    check("dino_image_224_patch16","'image_size':224" in dc and "'patch_size':16" in dc)
    check("dino_foreground_mask_threshold_025","def patch_mask(mask224:np.ndarray, grid=14, threshold=0.25)" in dl)
    check("xfeat_adapter_blob",git_blob(root,"research/archive/r2_10_d2/xfeat_fresh_adapter.py")==XFEAT_ADAPTER_BLOB)
    check("xfeat_lib_blob",git_blob(root,"research/archive/r2_6_xf0/xfeat_lib.py")==XFEAT_LIB_BLOB)
    cp=subprocess.run(["git","-C",str(xroot),"rev-parse","HEAD"],capture_output=True,text=True,check=True)
    check("xfeat_commit",cp.stdout.strip()=="e92685f57f8318b18725c5c8c0bd28c7fe188d9a")
    def xblob(rel):
        q=subprocess.run(["git","-C",str(xroot),"hash-object",str(xroot/rel)],capture_output=True,text=True,check=True)
        return q.stdout.strip()
    check("xfeat_upstream_xfeat_blob",xblob("modules/xfeat.py")==XFEAT_UPSTREAM_XFEAT_BLOB)
    check("xfeat_upstream_model_blob",xblob("modules/model.py")==XFEAT_UPSTREAM_MODEL_BLOB)
    ux=(xroot/"modules/xfeat.py").read_text(encoding="utf-8")
    um=(xroot/"modules/model.py").read_text(encoding="utf-8")
    check("xfeat_detect_compute_outputs",all(t in ux for t in ("'keypoints':","'scores':","'descriptors':")))
    check("xfeat_descriptor_width_64","torch.Tensor(N, 64)" in ux and "nn.Conv2d (64, 64, 1, padding=0)" in um)
    check("xfeat_valid_score_filter","valid = scores > 0" in ux)
    check("xfeat_topk_1024_pinned","TOP_K=1024" in xa)
    check("xfeat_detection_threshold_005_pinned","DETECTION_THRESHOLD=0.05" in xa)
    check("xfeat_pair_scalarization_is_downstream","median_match_cosine" in xa and "candidate_view_score" in xa)
    failed=[c for c in checks if c["result"]!="PASS"]
    return checks, len(checks)-len(failed), len(failed)

def main():
    import argparse
    from pathlib import Path
    ap=argparse.ArgumentParser(description="D3-B2 zero-science specification QA")
    ap.add_argument("--repo-root",type=Path,default=Path.cwd())
    ap.add_argument("--xfeat-root",type=Path,default=Path(r"D:\I2A\models\xfeat-e92685f"))
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    static,sp,sf=run_static_local(a.repo_root,a.xfeat_root)
    first=run_synthetic_suite()
    second=run_synthetic_suite()
    repeat=canonical_json_bytes(first)==canonical_json_bytes(second)
    report={
      "stage":STAGE,
      "static_checks":static,
      "static_checks_passed":sp,
      "static_checks_failed":sf,
      "synthetic":first,
      "synthetic_repeat_byte_identical":repeat,
      "scientific_feature_extraction_performed":False,
      "scientific_case_scoring_performed":False,
      "spent_labels_read":False,
      "private_mapping_read":False,
      "fresh_validation_performed":False,
      "holdout100":"SEALED",
      "verdict":"D3_B2_SPECIFICATION_QA_PASS" if sf==0 and first["checks_failed"]==0 and repeat else "D3_B2_SPECIFICATION_QA_FAIL"
    }
    payload=json.dumps(report,indent=2,sort_keys=True)+"\n"
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(payload,encoding="utf-8")
    print(payload,end="")
    if report["verdict"].endswith("FAIL"):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
