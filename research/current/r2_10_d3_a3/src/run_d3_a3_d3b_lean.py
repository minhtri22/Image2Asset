from __future__ import annotations
import argparse, bisect, csv, hashlib, importlib.util, json, math, random, shutil, statistics, subprocess, sys, time
from collections import Counter, defaultdict
from pathlib import Path

STAGE="R2.10-D3-A3-D3B-LEAN"
PASS_VERDICT="D3_A3_D3B_SCORE_AND_DISCRIMINATION_COMPLETE"
AUTH_TOKEN="R2.10-D3-A3-D3B-LEAN-v1"

EXPECTED_LABELS_SHA="9e8e65271ae3b4e142ad2d1ced4eab5d25ff3b8b03998350fc27b18e2b97bb6d"
EXPECTED_LABELSET_SHA="0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e"
EXPECTED_REVIEW_RESULT_SHA="b7f297a7db617910b24b50d64532bbb95985258caebef0b5521cf350f935699c"
EXPECTED_MAPPING_SHA="b30c53d62c721e5bc5a8a657409b427a2341c1e28982bac29efc04dcf8dc9e9a"
EXPECTED_M1_MANIFEST_SHA="78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a"
EXPECTED_M3_INVENTORY_SHA="8c1b446956a25f84ef6025136915b0ca9189024c29b0af9becb257daeae1f33f"
EXPECTED_RENDER_SET_SHA="e55dc72dd3ced67580bc363df18cd13bdc772b4008a6fd2a39f70dd1ff14aa4d"
EXPECTED_CASE_DIGEST="03cb37fd9319aa68a7406a6ce592d164d5d79d6c3b932481fe8b04eee991f5ac"

DINO_SCORER_BLOB="dbb7a656a114b9a168320a1d2f8ef23dbbfb6c9f"
DINO_LIB_BLOB="f33e781faae20c51a1735ae1d7a116caac626b5c"
DINO_SOURCE_BLOB="81dcaeb26e00168ee4b8eb483672b81b221fdb95"
DINO_REV="f010b0593df30cda23c40c5fb62811f21e53f5ec"
DINO_WEIGHT_SHA="a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e"

XFEAT_ADAPTER_BLOB="7b7468f2ca03aa1cd333907d73887c76533cfc5e"
XFEAT_RUN_BLOB="34165da75d6836764892b57bb537987995d8f242"
XFEAT_LIB_BLOB="ac3ad368957b028e2a70e62ac2b34a840270f368"
XFEAT_SCORE_BLOB="303e5cb4f2f7528112923c2f8451c2cfe6d9c355"
XFEAT_COMMIT="e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
XFEAT_WEIGHT_BLOB="9da942e9c7406b8add3746bf98d4b1840233cd92"

ECDF_REF_BLOB="3459bf51b8c0656e831902909ea5e7d86f9647e2"
EXPECTED_DEVICE="Intel(R) Arc(TM) 140V GPU (16GB)"
EXPECTED_CASES=100
EXPECTED_VIEWS=26
BLOCK_SIZE=20
LABEL_UTILITY={"reject":0,"borderline":1,"accept":2}
BOOTSTRAP_RESAMPLES=10000
BOOTSTRAP_SEED=20260922
PERMUTATION_RESAMPLES=10000
PERMUTATION_SEED=20260923

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path):
    return json.loads(p.read_text(encoding="utf-8"))

def require(v:bool,msg:str):
    if not v: raise RuntimeError(msg)

def git_blob(repo:Path,p:Path)->str:
    q=subprocess.run(["git","-C",str(repo),"hash-object",str(p)],capture_output=True,text=True,timeout=30)
    require(q.returncode==0,f"git hash-object failed: {p}: {q.stderr}")
    return q.stdout.strip()

def run(cmd,timeout=None):
    q=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=timeout)
    if q.returncode!=0:
        raise RuntimeError(f"command failed rc={q.returncode}: {' '.join(map(str,cmd))}\nSTDOUT:\n{q.stdout[-5000:]}\nSTDERR:\n{q.stderr[-5000:]}")
    if q.stdout: print(q.stdout,flush=True)
    return q.stdout

def load_csv(p:Path):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))

def write_csv(p:Path,rows:list[dict],fields=None):
    require(rows,"cannot write empty CSV")
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]))
        w.writeheader(); w.writerows(rows)

def case_digest(cases:list[dict])->str:
    return hashlib.sha256("".join(c["id"]+"\n" for c in cases).encode()).hexdigest()

def labels_digest(rows:list[dict])->str:
    return hashlib.sha256("".join(f"{r['review_id']}\0{r['review_label']}\n" for r in rows).encode()).hexdigest()

def raw_score_digest(rows:list[dict])->str:
    return hashlib.sha256("".join(f"{r['case_id']}\0{r['score']}\n" for r in rows).encode()).hexdigest()

def rank_set_digest(rows:list[dict])->str:
    return hashlib.sha256("".join(f"{r['case_id']}\0{r['ecdf_rank']}\n" for r in rows).encode()).hexdigest()

def joint_score_set_digest(rows:list[dict])->str:
    return hashlib.sha256("".join(f"{r['case_id']}\0{r['joint_score']}\n" for r in rows).encode()).hexdigest()

def joint_plane_digest(rows:list[dict])->str:
    return hashlib.sha256("".join(
        f"{r['case_id']}\0{r['dino_rank']}\0{r['xfeat_rank']}\0{r['joint_score']}\0{r['bottleneck']}\n"
        for r in rows).encode()).hexdigest()

def midrank_cdf(ref:list[float],s:float)->float:
    require(math.isfinite(s),"non-finite raw score")
    lo=bisect.bisect_left(ref,s); hi=bisect.bisect_right(ref,s)
    return (lo+0.5*(hi-lo))/len(ref)

def quantile(vals:list[float],q:float)->float|None:
    if not vals: return None
    s=sorted(vals)
    x=(len(s)-1)*q; lo=int(math.floor(x)); hi=int(math.ceil(x))
    if lo==hi:return s[lo]
    return s[lo]*(hi-x)+s[hi]*(x-lo)

def ordinal_concordance(rows:list[dict])->dict:
    conc=disc=ties=eligible=0
    n=len(rows)
    for i in range(n):
        yi=rows[i]["utility"]; si=rows[i]["joint_score"]
        for j in range(i+1,n):
            yj=rows[j]["utility"]; sj=rows[j]["joint_score"]
            if yi==yj: continue
            eligible+=1
            dy=yi-yj; ds=si-sj
            if ds==0: ties+=1
            elif dy*ds>0: conc+=1
            else: disc+=1
    value=(conc+0.5*ties)/eligible if eligible else None
    return {"value":value,"eligible_pairs":eligible,"concordant":conc,"discordant":disc,"score_ties":ties}

def binary_auc(rows:list[dict],positive_fn)->dict:
    pos=[r["joint_score"] for r in rows if positive_fn(r)]
    neg=[r["joint_score"] for r in rows if not positive_fn(r)]
    if not pos or not neg:return {"value":None,"positive":len(pos),"negative":len(neg)}
    wins=ties=0
    for p in pos:
        for n in neg:
            if p>n:wins+=1
            elif p==n:ties+=1
    return {"value":(wins+0.5*ties)/(len(pos)*len(neg)),"positive":len(pos),"negative":len(neg),
            "pair_ties":ties}

def bootstrap_by_object(rows:list[dict],metric_fn,resamples:int,seed:int)->dict:
    by=defaultdict(list)
    for r in rows: by[r["object_id"]].append(r)
    objects=sorted(by)
    rng=random.Random(seed); vals=[]; invalid=0
    for _ in range(resamples):
        sample=[]
        for rep in range(len(objects)):
            obj=rng.choice(objects)
            for r in by[obj]:
                q=dict(r); q["_bootstrap_cluster"]=f"{rep}:{obj}"; sample.append(q)
        v=metric_fn(sample)
        if isinstance(v,dict): v=v.get("value")
        if v is None or not math.isfinite(v): invalid+=1
        else: vals.append(v)
    return {"resamples":resamples,"valid":len(vals),"invalid":invalid,"seed":seed,
            "unit":"object identity","ci95":[quantile(vals,0.025),quantile(vals,0.975)]}

def cluster_label_permutation(rows:list[dict],observed:float,resamples:int,seed:int)->dict:
    # Preserve each object's 10-view label profile, permuting whole profiles across objects.
    by_score=defaultdict(dict); by_util=defaultdict(dict)
    for r in rows:
        view=r["case_id"].split("__")[-1]
        by_score[r["object_id"]][view]=r
        by_util[r["object_id"]][view]=r["utility"]
    objects=sorted(by_score)
    view_sets={tuple(sorted(by_score[o])) for o in objects}
    util_sets={tuple(sorted(by_util[o])) for o in objects}
    require(len(view_sets)==1 and len(util_sets)==1 and view_sets==util_sets,"object view grids are not aligned")
    views=list(next(iter(view_sets)))
    rng=random.Random(seed); ge=0; valid=0
    for _ in range(resamples):
        perm=objects[:]; rng.shuffle(perm)
        rr=[]
        for target,source in zip(objects,perm):
            for v in views:
                base=by_score[target][v]
                rr.append({"joint_score":base["joint_score"],"utility":by_util[source][v]})
        x=ordinal_concordance(rr)["value"]
        if x is not None:
            valid+=1
            if x>=observed: ge+=1
    return {"resamples":resamples,"valid":valid,"seed":seed,"unit":"whole object label-profile permutation",
            "alternative":"higher concordance","p_one_sided":(ge+1)/(valid+1)}

def summarize_by_label(rows:list[dict])->dict:
    out={}
    for lab in ["reject","borderline","accept"]:
        vals=sorted(r["joint_score"] for r in rows if r["review_label"]==lab)
        out[lab]={"n":len(vals),"min":min(vals) if vals else None,"q25":quantile(vals,.25),
                  "median":quantile(vals,.5),"q75":quantile(vals,.75),"max":max(vals) if vals else None}
    return out

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--labels",required=True)
    ap.add_argument("--review-result",required=True)
    ap.add_argument("--private-mapping",default=r"D:\I2A\r2_10_d3_a3_review_package\private\private_mapping.json")
    ap.add_argument("--m1-manifest",default=r"D:\I2A\r2_10_d3_a3_m1\manifest.json")
    ap.add_argument("--m1-root",default=r"D:\I2A\r2_10_d3_a3_m1")
    ap.add_argument("--m3-inventory",default=r"D:\I2A\r2_10_d3_a3_m3_final\m3_canonical_render_inventory.json")
    ap.add_argument("--render-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--dino-model-dir",default=r"D:\I2A\models\dino-vitb16-f010b059")
    ap.add_argument("--xfeat-repo",default=r"D:\I2A\models\xfeat-e92685f")
    ap.add_argument("--out-root",default=r"D:\I2A\r2_10_d3_a3_d3b")
    a=ap.parse_args()

    repo=Path.cwd().resolve(); outroot=Path(a.out_root); outroot.mkdir(parents=True,exist_ok=True)
    staging=outroot/"staging"; dataset=staging/"dataset"; images=dataset/"staged500"/"images"
    blocks=outroot/"blocks"; blocks.mkdir(exist_ok=True)
    score_plane_path=outroot/"d3_a3_candidate_joint_scores.csv"
    result_path=outroot/"d3_b_discrimination_result.json"

    auth=read_json(Path(a.authorization))
    require(auth.get("status")=="AUTHORIZED_LEAN_NEW_COHORT_SCORE_AND_DISCRIMINATION","D3-B authorization inactive")
    require(auth.get("authorized") is True and auth.get("authorization_token")==AUTH_TOKEN,"D3-B token mismatch")
    require(auth.get("threshold_selection_authorized") is False and auth.get("risk_budget_evaluation_authorized") is False,"downstream scope open")
    require(auth.get("holdout100")=="SEALED","holdout state mismatch")

    # Frozen label boundary: verify before any mapping or score materialization.
    # Repository text artifacts are already Git-blob-bound by the launcher.
    # Validate their scientific semantics here rather than platform-sensitive
    # working-tree byte serialization.
    labels_path=Path(a.labels); review_path=Path(a.review_result)
    labels=load_csv(labels_path)
    require(len(labels)==100 and [r["review_id"] for r in labels]==[f"R{i:03d}" for i in range(1,101)],"opaque label identity/order mismatch")
    require(set(r["review_label"] for r in labels)<=set(LABEL_UTILITY),"invalid label")
    require(labels_digest(labels)==EXPECTED_LABELSET_SHA,"label-set digest mismatch")
    require(Counter(r["review_label"] for r in labels)==Counter({"reject":86,"borderline":9,"accept":5}),"frozen label counts mismatch")
    review=read_json(review_path)
    require(review.get("verdict")=="D3_A3_PRIMARY_REVIEW_COMPLETE","review-result verdict mismatch")
    require(review.get("labels_csv_sha256")==EXPECTED_LABELS_SHA,"review-result canonical labels SHA mismatch")
    require(review.get("labels",{}).get("total")==100,"review-result label total mismatch")
    require(review.get("private_mapping_accessed") is False and review.get("candidate_scores_accessed") is False,"review contamination flag")
    require(review.get("holdout100")=="SEALED","review holdout mismatch")

    # New cohort scientific evidence.
    m1m=Path(a.m1_manifest); m1root=Path(a.m1_root); m3i=Path(a.m3_inventory); renderroot=Path(a.render_root)
    require(sha256_file(m1m)==EXPECTED_M1_MANIFEST_SHA,"M1 manifest SHA mismatch")
    m1=read_json(m1m); cases=m1.get("cases",[])
    require(len(cases)==EXPECTED_CASES and case_digest(cases)==EXPECTED_CASE_DIGEST,"D3-A3 exact100 identity mismatch")
    require(sha256_file(m3i)==EXPECTED_M3_INVENTORY_SHA,"M3 inventory SHA mismatch")
    rinv=read_json(m3i)
    require(rinv.get("render_set_sha256")==EXPECTED_RENDER_SET_SHA and rinv.get("png_count")==2600,"M3 render inventory mismatch")
    rmap={(r["case_id"],r["view_id"]):r for r in rinv["renders"]}
    require(len(rmap)==2600,"M3 render row count mismatch")

    # Verify all source/render bytes once, and build compatibility source staging.
    images.mkdir(parents=True,exist_ok=True)
    for c in cases:
        cid=c["id"]; src=m1root/c["input_png"]
        require(src.is_file() and sha256_file(src)==c["png_sha256"],f"source drift: {cid}")
        dst=images/f"{cid}.png"
        if dst.exists(): require(sha256_file(dst)==c["png_sha256"],f"staged source drift: {cid}")
        else:
            shutil.copyfile(src,dst); require(sha256_file(dst)==c["png_sha256"],f"staging copy mismatch: {cid}")
        for vid in [f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]:
            row=rmap[(cid,vid)]; rp=renderroot/cid/f"{vid}.png"
            require(rp.is_file() and sha256_file(rp)==row["png_sha256"],f"render drift: {cid}/{vid}")

    # Frozen implementation/runtime identity.
    dino_scorer=repo/"research/archive/r2_4_b/scripts/score_po_dino.py"
    dino_lib=repo/"research/archive/r2_4_b/scripts/po_dino_lib.py"
    dino_src=repo/"research/archive/r2_4_b/scripts/dino_source.py"
    xadapter=repo/"research/archive/r2_10_d2/xfeat_fresh_adapter.py"
    xrun=repo/"research/archive/r2_6_xf0/run_xf0.py"
    xlib=repo/"research/archive/r2_6_xf0/xfeat_lib.py"
    xscore=repo/"research/archive/r2_7_a/score_from_xf0.py"
    ecdf=repo/"evidence/r2_10_a/ECDF_REFERENCE.json"
    for p,h in [(dino_scorer,DINO_SCORER_BLOB),(dino_lib,DINO_LIB_BLOB),(dino_src,DINO_SOURCE_BLOB),
                (xadapter,XFEAT_ADAPTER_BLOB),(xrun,XFEAT_RUN_BLOB),(xlib,XFEAT_LIB_BLOB),(xscore,XFEAT_SCORE_BLOB)]:
        require(git_blob(repo,p)==h,f"frozen source blob drift: {p}")
    require(git_blob(repo,ecdf)==ECDF_REF_BLOB,"ECDF reference blob drift")

    dino_dir=Path(a.dino_model_dir); require((dino_dir/"pytorch_model.bin").is_file(),"DINO model missing")
    require(sha256_file(dino_dir/"pytorch_model.bin")==DINO_WEIGHT_SHA,"DINO weight drift")
    xrepo=Path(a.xfeat_repo); require(xrepo.is_dir(),"XFeat repo missing")
    require(run(["git","-C",xrepo,"rev-parse","HEAD"],timeout=30).strip()==XFEAT_COMMIT,"XFeat commit drift")
    require(run(["git","-C",xrepo,"hash-object","weights/xfeat.pt"],timeout=30).strip()==XFEAT_WEIGHT_BLOB,"XFeat weight drift")

    import torch
    require(str(sys.version_info.major)+"."+str(sys.version_info.minor)+"."+str(sys.version_info.micro)=="3.12.10","Python drift")
    require(str(torch.__version__).startswith("2.13.0"),"Torch drift")
    require(hasattr(torch,"xpu") and torch.xpu.is_available(),"XPU unavailable")
    require(torch.xpu.get_device_name(0)==EXPECTED_DEVICE,"XPU identity drift")

    meta=[{"review_id":c["id"],"case_id":c["id"],"object_id":c["object_id"]} for c in cases]
    object_order=[]
    for c in cases:
        if c["object_id"] not in object_order: object_order.append(c["object_id"])
    require(len(object_order)==10,"expected 10 object identities")
    case_by_obj={o:[m for m in meta if m["object_id"]==o] for o in object_order}
    block_objects=[object_order[i:i+2] for i in range(0,len(object_order),2)]

    # Stage 1: frozen DINO raw scoring, checkpointed by two-object blocks.
    dino_rows=[]
    for bi,objs in enumerate(block_objects,1):
        block_meta=[m for o in objs for m in case_by_obj[o]]
        manifestp=blocks/f"dino_block_{bi:02d}_manifest.csv"
        outp=blocks/f"dino_block_{bi:02d}.csv"
        provp=Path(str(outp)+".provenance.json")
        if not outp.exists():
            write_csv(manifestp,block_meta,["review_id","case_id","object_id"])
            print(f"=== DINO block {bi}/5: {objs} ===",flush=True)
            run([sys.executable,dino_scorer,"--case-manifest",manifestp,"--dataset-root",dataset,
                 "--renders-root",renderroot,"--model","facebook/dino-vitb16","--revision",DINO_REV,
                 "--model-local-dir",dino_dir,"--device","xpu","--out",outp],timeout=None)
        rr=load_csv(outp)
        require(len(rr)==len(block_meta) and [r["case_id"] for r in rr]==[m["case_id"] for m in block_meta],f"DINO block identity mismatch: {bi}")
        prov=read_json(provp)
        require(prov.get("pytorch_model_sha256")==DINO_WEIGHT_SHA and prov.get("labels_accessed_during_scoring") is False,"DINO provenance mismatch")
        dino_rows.extend(rr)
    require(len(dino_rows)==100 and [r["case_id"] for r in dino_rows]==[c["id"] for c in cases],"DINO full plane mismatch")
    dino_combined=outroot/"dino_raw_scores.csv"; write_csv(dino_combined,dino_rows)

    # Stage 2: frozen XFeat raw scoring, checkpointed by two-object blocks.
    spec=importlib.util.spec_from_file_location("d3a3_xadapter",xadapter)
    xa=importlib.util.module_from_spec(spec); require(spec.loader is not None,"adapter loader missing"); spec.loader.exec_module(xa)
    xfeat_rows=[]; pair_rows=[]; diag_rows=[]
    for bi,objs in enumerate(block_objects,1):
        block_meta=[m for o in objs for m in case_by_obj[o]]
        pairp=blocks/f"xfeat_block_{bi:02d}_pairs.csv"
        scorep=blocks/f"xfeat_block_{bi:02d}_scores.csv"
        diagp=blocks/f"xfeat_block_{bi:02d}_diagnostic.csv"
        if not (pairp.exists() and scorep.exists() and diagp.exists()):
            print(f"=== XFeat block {bi}/5: {objs} ===",flush=True)
            pairs,pinfo=xa.extract_pair_rows(block_meta,dataset,renderroot,xrepo)
            scores,diag=xa.score_pair_rows(pairs,block_meta)
            write_csv(pairp,pairs); write_csv(scorep,scores); write_csv(diagp,diag)
        bp=load_csv(pairp); bs=load_csv(scorep); bd=load_csv(diagp)
        require(len(bp)==len(block_meta)*26 and len(bs)==len(block_meta),f"XFeat block count mismatch: {bi}")
        require([r["case_id"] for r in bs]==[m["case_id"] for m in block_meta],f"XFeat block identity mismatch: {bi}")
        pair_rows.extend(bp); xfeat_rows.extend(bs); diag_rows.extend(bd)
    require(len(pair_rows)==2600 and len(xfeat_rows)==100,"XFeat full plane mismatch")
    xfeat_combined=outroot/"xfeat_raw_scores.csv"; write_csv(xfeat_combined,xfeat_rows)
    write_csv(outroot/"xfeat_pair_rows.csv",pair_rows); write_csv(outroot/"xfeat_diagnostic.csv",diag_rows)

    # Stage 3: frozen label-free ECDF + deterministic conjunctive composition.
    ref=read_json(ecdf)
    require(ref.get("cdf_definition")=="(count(ref < s) + 0.5*count(ref == s))/120" and ref.get("rows")==120,"ECDF semantics mismatch")
    require(ref.get("labels_accessed") is False and ref.get("fresh_data_accessed") is False,"ECDF provenance mismatch")
    dref=[float(x) for x in ref["dino_reference_sorted"]]; xref=[float(x) for x in ref["xfeat_reference_sorted"]]
    require(len(dref)==len(xref)==120 and dref==sorted(dref) and xref==sorted(xref),"ECDF reference malformed")
    joint=[]
    for c,d,x in zip(cases,dino_rows,xfeat_rows):
        require(d["case_id"]==x["case_id"]==c["id"],f"raw score join mismatch: {c['id']}")
        dr=repr(midrank_cdf(dref,float(d["score"]))); xr=repr(midrank_cdf(xref,float(x["score"])))
        dv=float(dr); xv=float(xr)
        if dv<xv: js,bn=dr,"DINO"
        elif xv<dv: js,bn=xr,"XFEAT"
        else:
            require(dr==xr,"equal rank serialization mismatch"); js,bn=dr,"BOTH"
        joint.append({"case_id":c["id"],"object_id":c["object_id"],"dino_raw":d["score"],"xfeat_raw":x["score"],
                      "dino_rank":dr,"xfeat_rank":xr,"joint_score":js,"bottleneck":bn})
    write_csv(score_plane_path,joint)
    score_plane_sha=sha256_file(score_plane_path)
    score_set_sha=joint_score_set_digest(joint); plane_sha=joint_plane_digest(joint)

    score_freeze={
      "stage":STAGE+"-SCORE-FREEZE","status":"COMPLETE","candidate_id":"PO-DINO-XFEAT-CONJ-v1",
      "case_count":100,"cohort_case_digest":EXPECTED_CASE_DIGEST,
      "dino_raw_score_set_sha256":raw_score_digest(dino_rows),
      "xfeat_raw_score_set_sha256":raw_score_digest(xfeat_rows),
      "joint_csv_sha256":score_plane_sha,"joint_score_set_sha256":score_set_sha,"joint_plane_sha256":plane_sha,
      "bottleneck_counts":dict(Counter(r["bottleneck"] for r in joint)),
      "labels_read_during_scoring":False,"mapping_read_during_scoring":False,
      "threshold_selection":False,"holdout_accessed":False,"holdout100":"SEALED"
    }
    (outroot/"candidate_score_freeze.json").write_text(json.dumps(score_freeze,indent=2)+"\n",encoding="utf-8")

    # Scientific ordering boundary: mapping and labels are joined only after score plane is frozen.
    mappingp=Path(a.private_mapping)
    require(mappingp.is_file() and sha256_file(mappingp)==EXPECTED_MAPPING_SHA,"private mapping SHA mismatch")
    mapping=read_json(mappingp).get("mapping",[])
    require(len(mapping)==100 and len({m["review_id"] for m in mapping})==100 and len({m["case_id"] for m in mapping})==100,"mapping identity mismatch")
    label_by={r["review_id"]:r["review_label"] for r in labels}
    score_by={r["case_id"]:r for r in joint}
    eval_rows=[]
    for m in mapping:
        rid=m["review_id"]; cid=m["case_id"]
        require(rid in label_by and cid in score_by,f"mapping join mismatch: {rid}/{cid}")
        lab=label_by[rid]; s=score_by[cid]
        eval_rows.append({"review_id":rid,"case_id":cid,"object_id":s["object_id"],"review_label":lab,
                          "utility":LABEL_UTILITY[lab],"joint_score":float(s["joint_score"])})
    require(len(eval_rows)==100,"evaluation join count mismatch")

    primary=ordinal_concordance(eval_rows)
    require(primary["value"] is not None,"primary metric undefined")
    boot=bootstrap_by_object(eval_rows,ordinal_concordance,BOOTSTRAP_RESAMPLES,BOOTSTRAP_SEED)
    perm=cluster_label_permutation(eval_rows,primary["value"],PERMUTATION_RESAMPLES,PERMUTATION_SEED)
    auc_accept=binary_auc(eval_rows,lambda r:r["review_label"]=="accept")
    auc_nonreject=binary_auc(eval_rows,lambda r:r["review_label"]!="reject")
    supported=(primary["value"]>0.5 and boot["ci95"][0] is not None and boot["ci95"][0]>0.5 and perm["p_one_sided"]<=0.05)
    classification="DISCRIMINATION_SUPPORTED" if supported else "DISCRIMINATION_NOT_SUPPORTED"

    result={
      "stage":STAGE,"status":"COMPLETE","verdict":PASS_VERDICT,
      "classification":classification,
      "candidate_id":"PO-DINO-XFEAT-CONJ-v1",
      "cohort":"D3-A3 fresh exact100",
      "case_count":100,"object_cluster_count":10,
      "label_counts":dict(Counter(r["review_label"] for r in eval_rows)),
      "labels_sha256":EXPECTED_LABELS_SHA,"label_set_sha256":EXPECTED_LABELSET_SHA,
      "private_mapping_sha256":EXPECTED_MAPPING_SHA,
      "candidate_score_csv":str(score_plane_path),"candidate_score_csv_sha256":score_plane_sha,
      "joint_score_set_sha256":score_set_sha,"joint_plane_sha256":plane_sha,
      "primary_metric":{"name":"ordinal_pairwise_concordance","orientation":"higher joint score should correspond to higher utility label",
                        **primary,"cluster_bootstrap":boot,"cluster_permutation":perm},
      "secondary_metrics":{"auc_accept_vs_rest":auc_accept,"auc_nonreject_vs_reject":auc_nonreject,
                           "joint_score_by_label":summarize_by_label(eval_rows)},
      "decision_rule":"SUPPORTED iff primary point > 0.5 AND object-cluster bootstrap 95% lower bound > 0.5 AND whole-object label-profile permutation one-sided p <= 0.05; secondary metrics cannot rescue",
      "candidate_tuning_performed":False,"alternate_fusion_searched":False,"ecdf_refit":False,
      "threshold_selection_performed":False,"risk_budget_evaluation_performed":False,
      "gt_accessed":False,"holdout_accessed":False,"holdout100":"SEALED"
    }
    result_path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":PASS_VERDICT,"classification":classification,
                      "primary_value":primary["value"],"primary_ci95":boot["ci95"],
                      "permutation_p":perm["p_one_sided"],"auc_accept_vs_rest":auc_accept["value"],
                      "auc_nonreject_vs_reject":auc_nonreject["value"],
                      "score_plane_sha256":score_plane_sha,"result":str(result_path),
                      "result_sha256":sha256_file(result_path),"threshold_selection":False,
                      "holdout100":"SEALED"},indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
