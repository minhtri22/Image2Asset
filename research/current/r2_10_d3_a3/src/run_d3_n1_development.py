from __future__ import annotations
import argparse, csv, ctypes, hashlib, importlib.util, json, math, os, sys, time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

STAGE="R2.10-D3-N1-DEVELOPMENT"
PASS_VERDICT="D3_N1_DEVELOPMENT_COMPLETE"
DESIGN_DOC_BLOB="7bac67a960fb9f1f090c3bae5f7dd61903f81510"
DESIGN_LOCK_BLOB="229f414f4719532a777eda28f2c1732560072e7f"
DESIGN_QA_BLOB="d7573d93c3864a0dcb5589397d8a7ea6110e8553"

D3A2_MANIFEST_SHA="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7"
D3A2_DINO_RAW_SHA="9d184cb392fb7801ac34d1e24df0e7daffe4ef79661440ba723f0e2b9c36cf93"
D3A2_XFEAT_RAW_SHA="473b29fb8757771f6327021ed1c21b7e1ff9750209175692cdb4e700c9aef16b"
D3A2_JOINT_SHA="4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66"
D3A2_MAPPING_SHA="ea85b0c00fc5741bb4d964d48e8f747c9100b5df65141dc214386d65ac49a320"
D3A2_RENDER_RESULT_SHA="02392f655c562197374805b8a14d49a283b5ecfdc118bda78e332b19430d1d62"
D3A2_LABELSET_SHA="6f1faed4f9381b05b6a320d5b07622f5e779f8d70c4fbfdf9572e806aafdf72d"

D3A3_MANIFEST_SHA="78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a"
D3A3_JOINT_SHA="0dd7921e81b3a93e0e1da622814f5061850a1a696855405c0824f2c07b20f265"
D3A3_MAPPING_SHA="b30c53d62c721e5bc5a8a657409b427a2341c1e28982bac29efc04dcf8dc9e9a"
D3A3_RENDER_INVENTORY_SHA="8c1b446956a25f84ef6025136915b0ca9189024c29b0af9becb257daeae1f33f"
D3A3_LABELSET_SHA="0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e"

DINO_WEIGHT_SHA="a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e"
DINO_REV="f010b0593df30cda23c40c5fb62811f21e53f5ec"
XFEAT_COMMIT="e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
XFEAT_WEIGHT_BLOB="9da942e9c7406b8add3746bf98d4b1840233cd92"
TOP_K=1024
DETECTION_THRESHOLD=0.05

POSITIVE_CONTROLS=[
    ("ROT_M5","rotation",-5.0),
    ("ROT_P5","rotation",5.0),
    ("SHEARX_M005","shear_x",-0.05),
    ("SHEARX_P005","shear_x",0.05),
    ("SCALE_095","scale",0.95),
    ("SCALE_105","scale",1.05),
]
NEGATIVE_COUNT=6
VIEW_IDS=[f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not(x==0 and y==0 and z==0)]
LABEL_UTILITY={"reject":0,"borderline":1,"accept":2}
PILOT_OBJECTS=["022_windex_bottle","030_fork"]

def require(v:bool,msg:str):
    if not v: raise RuntimeError(msg)

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path):
    return json.loads(p.read_text(encoding="utf-8"))

def load_csv(p:Path):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))

def write_csv(p:Path,rows:list[dict]):
    require(bool(rows),f"empty CSV: {p}")
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

def load_module(name:str,path:Path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    require(spec.loader is not None,f"loader unavailable: {path}")
    spec.loader.exec_module(m)
    return m

def git_blob(repo:Path,p:Path)->str:
    import subprocess
    q=subprocess.run(["git","-C",str(repo),"hash-object",str(p)],capture_output=True,text=True,timeout=30)
    require(q.returncode==0,f"git hash-object failed: {p}")
    return q.stdout.strip()

def median6(vals:list[float])->float:
    require(len(vals)==6,"expected six values")
    return float(np.median(np.asarray(vals,dtype=np.float64)))

def clip01(x:float)->float:
    return max(0.0,min(1.0,float(x)))

def positive_transform(img:Image.Image,mask:np.ndarray,kind:str,value:float):
    w,h=img.size
    mi=Image.fromarray((np.asarray(mask)>=0.5).astype(np.uint8)*255,"L")
    fill=(128,128,128)
    if kind=="rotation":
        oi=img.rotate(value,resample=Image.Resampling.BICUBIC,expand=False,center=((w-1)/2,(h-1)/2),fillcolor=fill)
        om=mi.rotate(value,resample=Image.Resampling.NEAREST,expand=False,center=((w-1)/2,(h-1)/2),fillcolor=0)
    elif kind=="shear_x":
        cy=(h-1)/2.0
        coeff=(1.0,float(value),-float(value)*cy,0.0,1.0,0.0)
        oi=img.transform((w,h),Image.Transform.AFFINE,coeff,resample=Image.Resampling.BICUBIC,fillcolor=fill)
        om=mi.transform((w,h),Image.Transform.AFFINE,coeff,resample=Image.Resampling.NEAREST,fillcolor=0)
    elif kind=="scale":
        nw=max(1,int(round(w*value))); nh=max(1,int(round(h*value)))
        ri=img.resize((nw,nh),Image.Resampling.BICUBIC)
        rm=mi.resize((nw,nh),Image.Resampling.NEAREST)
        oi=Image.new("RGB",(w,h),fill); om=Image.new("L",(w,h),0)
        if nw<=w and nh<=h:
            x=(w-nw)//2; y=(h-nh)//2
            oi.paste(ri,(x,y)); om.paste(rm,(x,y))
        else:
            l=max(0,(nw-w)//2); t=max(0,(nh-h)//2)
            oi.paste(ri.crop((l,t,l+w,t+h)),(0,0))
            om.paste(rm.crop((l,t,l+w,t+h)),(0,0))
    else:
        raise RuntimeError(f"unknown positive control: {kind}")
    return oi,np.asarray(om,dtype=np.float32)/255.0

def negative_permutation(img:Image.Image,mask:np.ndarray,source_png_sha:str,j:int)->Image.Image:
    arr=np.asarray(img.convert("RGB"),dtype=np.uint8).copy()
    fg=(np.asarray(mask,dtype=np.float32)>=0.5)
    ys,xs=np.nonzero(fg)
    n=len(xs)
    require(n>=2,"negative control needs >=2 foreground pixels")
    pixels=arr[ys,xs,:].copy()
    d=hashlib.sha256((source_png_sha.lower()+"|IRCA_NEG|"+str(j)).encode("ascii")).digest()
    a0=1+(int.from_bytes(d[0:8],"big") % max(1,n-1))
    a=a0
    for _ in range(n):
        if math.gcd(a,n)==1: break
        a+=1
        if a>=n: a=1
    require(math.gcd(a,n)==1,"could not derive coprime permutation")
    b=int.from_bytes(d[8:16],"big") % n
    idx=(a*np.arange(n,dtype=np.int64)+b) % n
    arr[ys,xs,:]=pixels[idx]
    return Image.fromarray(arr,"RGB")

def canonical_mask_from_rgba(path:Path)->np.ndarray:
    rgba=Image.open(path).convert("RGBA")
    a=np.asarray(rgba.getchannel("A"),dtype=np.uint8)>0
    require(a.any(),f"empty alpha mask: {path}")
    ys,xs=np.nonzero(a)
    x0,x1=int(xs.min()),int(xs.max()+1); y0,y1=int(ys.min()),int(ys.max()+1)
    span=max(x1-x0,y1-y0); m=int(math.ceil(span*0.10))
    x0=max(0,x0-m); x1=min(a.shape[1],x1+m); y0=max(0,y0-m); y1=min(a.shape[0],y1+m)
    c=a[y0:y1,x0:x1]
    H,W=c.shape; side=max(H,W)
    sq=np.zeros((side,side),dtype=np.uint8)
    yy=(side-H)//2; xx=(side-W)//2
    sq[yy:yy+H,xx:xx+W]=c.astype(np.uint8)*255
    im=Image.fromarray(sq,"L").resize((224,224),Image.Resampling.NEAREST)
    return np.asarray(im,dtype=np.uint8)>0

def boundary8(m:np.ndarray)->np.ndarray:
    m=np.asarray(m,bool)
    pad=np.pad(m,1,constant_values=False)
    all_fg=np.ones_like(m,bool)
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            if dx==0 and dy==0: continue
            all_fg &= pad[1+dy:1+dy+m.shape[0],1+dx:1+dx+m.shape[1]]
    return m & (~all_fg)

def dilate_cheb(m:np.ndarray,r:int=2)->np.ndarray:
    m=np.asarray(m,bool); pad=np.pad(m,r,constant_values=False)
    out=np.zeros_like(m,bool)
    H,W=m.shape
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            out |= pad[r+dy:r+dy+H,r+dx:r+dx+W]
    return out

def scpc_pair(src:np.ndarray,ren:np.ndarray)->tuple[float,float,float]:
    inter=int(np.logical_and(src,ren).sum()); union=int(np.logical_or(src,ren).sum())
    require(union>0,"empty SCPC union")
    iou=inter/union
    bs=boundary8(src); br=boundary8(ren)
    require(bs.any() and br.any(),"empty SCPC boundary")
    ds=dilate_cheb(bs,2); dr=dilate_cheb(br,2)
    p=float(ds[br].mean()) if br.any() else 0.0
    r=float(dr[bs].mean()) if bs.any() else 0.0
    bf1=0.0 if p+r==0 else 2*p*r/(p+r)
    return math.sqrt(iou*bf1),iou,bf1

def scpc_case(source:Path,render_root:Path,case_id:str)->dict:
    sm=canonical_mask_from_rgba(source)
    best=None; views=[]
    for vid in VIEW_IDS:
        rp=render_root/case_id/f"{vid}.png"
        require(rp.is_file(),f"missing render for SCPC: {case_id}/{vid}")
        rm=canonical_mask_from_rgba(rp)
        g,iou,bf1=scpc_pair(sm,rm)
        row={"view_id":vid,"G":g,"IoU":iou,"BF1":bf1}
        views.append(row)
        if best is None or (g,bf1,iou,vid)>(best["G"],best["BF1"],best["IoU"],best["view_id"]):
            best=row
    require(best is not None and len(views)==26,"SCPC produced incomplete view set")
    return {"best":best,"views":views}

def dino_encoder(model,torch,po):
    def encode(img:Image.Image):
        x=torch.from_numpy(po.image_to_tensor(img))[None].to("xpu")
        with torch.no_grad():
            h=model(pixel_values=x).last_hidden_state[0,1:].float().cpu().numpy()
        grid=int(round(math.sqrt(h.shape[0])))
        require(grid*grid==h.shape[0],"DINO patch grid non-square")
        return h,grid
    return encode

def dino_control_scores(source:Path,source_sha:str,model,torch,po)->dict:
    base_img,base_mask=po.crop_square_rgba(Image.open(source),out_size=224,bg=128,grayscale=True)
    encode=dino_encoder(model,torch,po)
    stok,grid=encode(base_img); ssel=po.patch_mask(base_mask,grid=grid)
    pos=[]; neg=[]
    for cid,kind,val in POSITIVE_CONTROLS:
        ci,cm=positive_transform(base_img,base_mask,kind,val)
        tok,g=encode(ci); require(g==grid,"DINO control grid drift")
        sel=po.patch_mask(cm,grid=grid)
        pos.append(float(po.symmetric_patch_nn_cosine(stok,tok,ssel,sel)))
    for j in range(1,NEGATIVE_COUNT+1):
        ci=negative_permutation(base_img,base_mask,source_sha,j)
        tok,g=encode(ci); require(g==grid,"DINO negative grid drift")
        neg.append(float(po.symmetric_patch_nn_cosine(stok,tok,ssel,ssel)))
    return {"positive":pos,"negative":neg}

def xfeat_extract(img:Image.Image,model,torch,xa):
    x=xa.to_xfeat_tensor(img,torch,"cpu")
    with torch.inference_mode():
        o=model.detectAndCompute(x,top_k=TOP_K,detection_threshold=DETECTION_THRESHOLD)[0]
    return o["keypoints"].detach().cpu().numpy(),o["descriptors"].detach().cpu().numpy()

def xfeat_pair_score(sk,sd,ck,cd,xa)->float:
    _,_,ms=xa.mutual_nn_no_cutoff(sd,cd)
    nm=int(len(ms)); ns=int(len(sk)); nr=int(len(ck))
    if nm<=0:return 0.0
    st=xa.safe_stats(ms); med=0.0 if st["median"] is None else float(st["median"])
    return float(xa.candidate_view_score(nm,ns,nr,med))

def xfeat_control_scores(source:Path,source_sha:str,model,torch,xa)->dict:
    base_img,base_mask=xa.crop_square_rgba(Image.open(source),out_size=256,grayscale=False)
    sk,sd=xfeat_extract(base_img,model,torch,xa)
    pos=[]; neg=[]
    for cid,kind,val in POSITIVE_CONTROLS:
        ci,_=positive_transform(base_img,base_mask,kind,val)
        ck,cd=xfeat_extract(ci,model,torch,xa)
        pos.append(xfeat_pair_score(sk,sd,ck,cd,xa))
    for j in range(1,NEGATIVE_COUNT+1):
        ci=negative_permutation(base_img,base_mask,source_sha,j)
        ck,cd=xfeat_extract(ci,model,torch,xa)
        neg.append(xfeat_pair_score(sk,sd,ck,cd,xa))
    return {"positive":pos,"negative":neg}

def calibrate(raw:float,ctrl:dict)->dict:
    H=median6(ctrl["positive"]); L=max(float(x) for x in ctrl["negative"])
    valid=(H-L)>1e-6
    c=clip01((float(raw)-L)/(H-L)) if valid else None
    return {"H":H,"L":L,"span":H-L,"valid":valid,"C":c,
            "positive":[float(x) for x in ctrl["positive"]],"negative":[float(x) for x in ctrl["negative"]]}

def process_case(meta:dict,models:dict)->dict:
    src=Path(meta["source_path"]); require(src.is_file(),f"source missing: {src}")
    require(sha256_file(src)==meta["source_png_sha256"],f"source SHA drift: {meta['case_id']}")
    dc=dino_control_scores(src,meta["source_png_sha256"],models["dino_model"],models["torch"],models["po"])
    xc=xfeat_control_scores(src,meta["source_png_sha256"],models["xfeat_model"],models["torch"],models["xa"])
    d=calibrate(meta["dino_raw"],dc); x=calibrate(meta["xfeat_raw"],xc)
    F=min(d["C"],x["C"]) if d["valid"] and x["valid"] else None
    g=scpc_case(src,Path(meta["render_root"]),meta["case_id"])
    gb=g["best"]; G=float(gb["G"])
    Q=min(F,G) if F is not None else None
    return {
      "stage":STAGE+"-CASE","design_doc_blob":DESIGN_DOC_BLOB,"design_lock_blob":DESIGN_LOCK_BLOB,
      "cohort":meta["cohort"],"case_id":meta["case_id"],"object_id":meta["object_id"],
      "source_png_sha256":meta["source_png_sha256"],
      "dino_raw":float(meta["dino_raw"]),"xfeat_raw":float(meta["xfeat_raw"]),"raw_joint":float(meta["raw_joint"]),
      "dino":d,"xfeat":x,"F":F,
      "SCPC":{"G":G,"best_view":gb["view_id"],"IoU":float(gb["IoU"]),"BF1":float(gb["BF1"]),"per_view":g["views"]},
      "Q_dev":Q,"labels_read":False,"holdout100":"SEALED"
    }

def case_checkpoint_path(root:Path,m:dict)->Path:
    return root/"cases"/f"{m['cohort']}__{m['case_id']}.json"

def load_or_process_case(root:Path,m:dict,models:dict)->dict:
    p=case_checkpoint_path(root,m)
    if p.exists():
        r=read_json(p)
        require(r.get("design_doc_blob")==DESIGN_DOC_BLOB and r.get("design_lock_blob")==DESIGN_LOCK_BLOB,f"checkpoint design drift: {p}")
        require(r.get("cohort")==m["cohort"] and r.get("case_id")==m["case_id"] and r.get("object_id")==m["object_id"],f"checkpoint identity drift: {p}")
        require(r.get("source_png_sha256")==m["source_png_sha256"],f"checkpoint source drift: {p}")
        require(abs(float(r["dino_raw"])-float(m["dino_raw"]))<1e-15 and abs(float(r["xfeat_raw"])-float(m["xfeat_raw"]))<1e-15,f"checkpoint raw score drift: {p}")
        require(r.get("labels_read") is False and r.get("holdout100")=="SEALED",f"checkpoint governance drift: {p}")
        return r
    r=process_case(m,models)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    return r

def max_abs_control_diff(a:dict,b:dict)->float:
    vals=[]
    for sp in ("dino","xfeat"):
        for kind in ("positive","negative"):
            vals += [abs(float(x)-float(y)) for x,y in zip(a[sp][kind],b[sp][kind])]
    return max(vals) if vals else 0.0

def process_memory_peak_gib():
    if os.name!="nt": return None
    try:
        class PMCEX(ctypes.Structure):
            _fields_=[("cb",ctypes.c_ulong),("PageFaultCount",ctypes.c_ulong),
                      ("PeakWorkingSetSize",ctypes.c_size_t),("WorkingSetSize",ctypes.c_size_t),
                      ("QuotaPeakPagedPoolUsage",ctypes.c_size_t),("QuotaPagedPoolUsage",ctypes.c_size_t),
                      ("QuotaPeakNonPagedPoolUsage",ctypes.c_size_t),("QuotaNonPagedPoolUsage",ctypes.c_size_t),
                      ("PagefileUsage",ctypes.c_size_t),("PeakPagefileUsage",ctypes.c_size_t),
                      ("PrivateUsage",ctypes.c_size_t)]
        p=PMCEX(); p.cb=ctypes.sizeof(PMCEX)
        h=ctypes.windll.kernel32.GetCurrentProcess()
        ok=ctypes.windll.psapi.GetProcessMemoryInfo(h,ctypes.byref(p),p.cb)
        if not ok:return None
        return p.PeakWorkingSetSize/(1024**3)
    except Exception:
        return None

def average_ranks(vals:list[float])->list[float]:
    order=sorted(range(len(vals)),key=lambda i:vals[i])
    ranks=[0.0]*len(vals); k=0
    while k<len(order):
        j=k+1
        while j<len(order) and vals[order[j]]==vals[order[k]]: j+=1
        r=(k+1+j)/2.0
        for t in range(k,j): ranks[order[t]]=r
        k=j
    return ranks

def spearman(a:list[float],b:list[float]):
    require(len(a)==len(b) and len(a)>=2,"Spearman needs >=2 rows")
    ra=np.asarray(average_ranks(a),dtype=np.float64); rb=np.asarray(average_ranks(b),dtype=np.float64)
    if np.std(ra)==0 or np.std(rb)==0:return None
    return float(np.corrcoef(ra,rb)[0,1])

def concordance(rows:list[dict],field:str,mode:str="all")->dict:
    conc=disc=ties=eligible=0
    for i in range(len(rows)):
        for j in range(i+1,len(rows)):
            a,b=rows[i],rows[j]
            if a["utility"]==b["utility"]:continue
            same=a["cluster_id"]==b["cluster_id"]
            if mode=="same" and not same:continue
            if mode=="cross" and same:continue
            sa=a.get(field); sb=b.get(field)
            if sa is None or sb is None:continue
            eligible+=1; dy=a["utility"]-b["utility"]; ds=float(sa)-float(sb)
            if ds==0:ties+=1
            elif dy*ds>0:conc+=1
            else:disc+=1
    return {"value":None if eligible==0 else (conc+0.5*ties)/eligible,
            "eligible_pairs":eligible,"concordant":conc,"discordant":disc,"score_ties":ties}

def auc(rows:list[dict],field:str,posfn)->dict:
    pos=[float(r[field]) for r in rows if r.get(field) is not None and posfn(r)]
    neg=[float(r[field]) for r in rows if r.get(field) is not None and not posfn(r)]
    wins=ties=0
    for p in pos:
        for n in neg:
            if p>n:wins+=1
            elif p==n:ties+=1
    den=len(pos)*len(neg)
    return {"value":None if den==0 else (wins+0.5*ties)/den,"positive":len(pos),"negative":len(neg),"ties":ties}

def labels_digest(rows:list[dict])->str:
    return hashlib.sha256("".join(f"{r['review_id']}\0{r['review_label']}\n" for r in rows).encode()).hexdigest()

def quantile(vals:list[float],q:float):
    if not vals:return None
    a=sorted(float(x) for x in vals); z=(len(a)-1)*q; lo=math.floor(z); hi=math.ceil(z)
    if lo==hi:return a[lo]
    return a[lo]*(hi-z)+a[hi]*(z-lo)

def summary(vals:list[float])->dict:
    if not vals:return {"n":0,"min":None,"q25":None,"median":None,"q75":None,"max":None}
    a=[float(x) for x in vals]
    return {"n":len(a),"min":min(a),"q25":quantile(a,.25),"median":quantile(a,.5),"q75":quantile(a,.75),"max":max(a)}

def verify_render_corpus(report_path:Path,root:Path,expected_report_sha:str,expected_count:int):
    require(report_path.is_file() and sha256_file(report_path)==expected_report_sha,f"render report SHA mismatch: {report_path}")
    rows=read_json(report_path).get("renders",[])
    require(len(rows)==expected_count,f"render report count mismatch: {report_path}")
    seen=set()
    for r in rows:
        key=(r["case_id"],r["view_id"]); require(key not in seen,f"duplicate render row: {key}"); seen.add(key)
        p=root/r["case_id"]/f"{r['view_id']}.png"
        require(p.is_file(),f"render missing: {p}")
        require(sha256_file(p)==r["png_sha256"],f"render hash drift: {p}")
        if "bytes" in r: require(p.stat().st_size==int(r["bytes"]),f"render byte drift: {p}")
    require(len(seen)==expected_count,"render corpus unique-count mismatch")

def verify_local_legacy_runtime_bindings(repo:Path,a):
    invp=repo/"governance"/"migrations"/"repo_gov_v2_local_artifacts.json"
    require(invp.is_file(),"REPO-GOV-V2 local artifact inventory missing")
    require(git_blob(repo,invp)=="bd3d938bcd461d64fc0ac85ac7e0d52a4293eda0","local artifact inventory Git blob drift")
    inv=read_json(invp)
    require(inv.get("status")=="PRESERVED_LOCAL_NOT_COMMITTED","local artifact inventory status mismatch")
    require(inv.get("local_root")=="evidence/local/legacy-root","local artifact root mismatch")
    by_source={r["source_path"]:r for r in inv.get("files",[])}
    expected=[
      ("r2_10_d2_a_render_result.json",Path(a.d3a2_render_result),D3A2_RENDER_RESULT_SHA),
      ("r2_10_d2_b_dino_raw_scores.csv",Path(a.d3a2_dino_raw),D3A2_DINO_RAW_SHA),
      ("r2_10_d2_c_xfeat_raw_scores.csv",Path(a.d3a2_xfeat_raw),D3A2_XFEAT_RAW_SHA),
      ("r2_10_d2_e_joint_scores.csv",Path(a.d3a2_joint),D3A2_JOINT_SHA),
    ]
    for source,p,sha in expected:
        require(source in by_source,f"local artifact inventory missing source: {source}")
        row=by_source[source]
        expected_rel="evidence/local/legacy-root/"+source
        require(row.get("target_path")==expected_rel,f"local artifact target mismatch: {source}")
        require(row.get("sha256")==sha,f"local artifact inventory SHA mismatch: {source}")
        require(p.as_posix().replace("\\","/").endswith(expected_rel),f"runner path not bound to preserved local evidence: {source} -> {p}")
        require(p.is_file(),f"preserved local runtime artifact missing: {p}")
        require(sha256_file(p)==sha,f"preserved local runtime artifact SHA drift: {p}")

def build_meta(repo:Path,a)->list[dict]:
    # D3-A2 frozen inputs.
    m2p=Path(a.d3a2_manifest); require(sha256_file(m2p)==D3A2_MANIFEST_SHA,"D3-A2 manifest SHA mismatch")
    c2=read_json(m2p)["cases"]; require(len(c2)==100,"D3-A2 case count mismatch")
    d2=load_csv(Path(a.d3a2_dino_raw)); x2=load_csv(Path(a.d3a2_xfeat_raw)); j2=load_csv(Path(a.d3a2_joint))
    require(sha256_file(Path(a.d3a2_dino_raw))==D3A2_DINO_RAW_SHA,"D3-A2 DINO raw SHA mismatch")
    require(sha256_file(Path(a.d3a2_xfeat_raw))==D3A2_XFEAT_RAW_SHA,"D3-A2 XFeat raw SHA mismatch")
    require(sha256_file(Path(a.d3a2_joint))==D3A2_JOINT_SHA,"D3-A2 joint SHA mismatch")
    require(len(d2)==len(x2)==len(j2)==100,"D3-A2 score cardinality mismatch")
    d2m={r["case_id"]:r for r in d2}; x2m={r["case_id"]:r for r in x2}; j2m={r["case_id"]:r for r in j2}

    # D3-A3 frozen inputs.
    m3p=Path(a.d3a3_manifest); require(sha256_file(m3p)==D3A3_MANIFEST_SHA,"D3-A3 manifest SHA mismatch")
    c3=read_json(m3p)["cases"]; require(len(c3)==100,"D3-A3 case count mismatch")
    j3p=Path(a.d3a3_joint); require(sha256_file(j3p)==D3A3_JOINT_SHA,"D3-A3 joint SHA mismatch")
    j3=load_csv(j3p); require(len(j3)==100,"D3-A3 score cardinality mismatch"); j3m={r["case_id"]:r for r in j3}

    out=[]
    for c in c2:
        cid=c["id"]; require(cid in d2m and cid in x2m and cid in j2m,f"D3-A2 score missing: {cid}")
        out.append({"cohort":"D3-A2","case_id":cid,"object_id":c["object_id"],
                    "source_path":str((m2p.parent/c["input_png"]).resolve()),"source_png_sha256":c["png_sha256"],
                    "render_root":str(Path(a.d3a2_render_root).resolve()),
                    "dino_raw":float(d2m[cid]["score"]),"xfeat_raw":float(x2m[cid]["score"]),"raw_joint":float(j2m[cid]["joint_score"])})
    for c in c3:
        cid=c["id"]; require(cid in j3m,f"D3-A3 score missing: {cid}"); r=j3m[cid]
        out.append({"cohort":"D3-A3","case_id":cid,"object_id":c["object_id"],
                    "source_path":str((Path(a.d3a3_m1_root)/c["input_png"]).resolve()),"source_png_sha256":c["png_sha256"],
                    "render_root":str(Path(a.d3a3_render_root).resolve()),
                    "dino_raw":float(r["dino_raw"]),"xfeat_raw":float(r["xfeat_raw"]),"raw_joint":float(r["joint_score"])})
    require(len(out)==200 and len({(m["cohort"],m["case_id"]) for m in out})==200,"pooled metadata mismatch")
    return out

def load_models(repo:Path,a):
    po=load_module("d3n1_po",repo/"research/archive/r2_4_b/scripts/po_dino_lib.py")
    ds=load_module("d3n1_dino_source",repo/"research/archive/r2_4_b/scripts/dino_source.py")
    xa=load_module("d3n1_xa",repo/"research/archive/r2_10_d2/xfeat_fresh_adapter.py")
    require(git_blob(repo,repo/"research/archive/r2_4_b/scripts/po_dino_lib.py")=="f33e781faae20c51a1735ae1d7a116caac626b5c","DINO lib drift")
    require(git_blob(repo,repo/"research/archive/r2_4_b/scripts/dino_source.py")=="81dcaeb26e00168ee4b8eb483672b81b221fdb95","DINO source validator drift")
    require(git_blob(repo,repo/"research/archive/r2_10_d2/xfeat_fresh_adapter.py")=="7b7468f2ca03aa1cd333907d73887c76533cfc5e","XFeat adapter drift")

    import torch
    from transformers import AutoModel
    ddir=Path(a.dino_model_dir); require((ddir/"pytorch_model.bin").is_file(),"DINO weight missing")
    info=ds.validate_local_snapshot(ddir)
    require(info.get("pytorch_model_sha256")==DINO_WEIGHT_SHA,"DINO validated snapshot weight drift")
    require(sha256_file(ddir/"pytorch_model.bin")==DINO_WEIGHT_SHA,"DINO weight drift")
    require(hasattr(torch,"xpu") and torch.xpu.is_available(),"XPU unavailable")
    dmodel=AutoModel.from_pretrained(str(ddir),local_files_only=True); dmodel.eval().to("xpu")
    if hasattr(torch.xpu,"reset_peak_memory_stats"):
        try: torch.xpu.reset_peak_memory_stats()
        except Exception: pass

    xrepo,head,wblob=xa.verify_xfeat_repo(Path(a.xfeat_repo))
    require(head==XFEAT_COMMIT and wblob==XFEAT_WEIGHT_BLOB,"XFeat identity drift")
    if str(xrepo) not in sys.path:sys.path.insert(0,str(xrepo))
    from modules.xfeat import XFeat
    xmodel=XFeat(weights=str(xrepo/"weights"/"xfeat.pt"),top_k=TOP_K,detection_threshold=DETECTION_THRESHOLD)
    xmodel=xmodel.to("cpu"); xmodel.dev=torch.device("cpu"); xmodel.net=xmodel.net.to("cpu").eval()
    return {"po":po,"xa":xa,"torch":torch,"dino_model":dmodel,"xfeat_model":xmodel}

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--authorization",required=True)
    ap.add_argument("--d3a2-manifest",default=r"D:\I2A\r2-ycb\fresh_dev100_r2_10\manifest.json")
    ap.add_argument("--d3a2-render-root",default=r"D:\I2A\r2_10_d2_neutral_renders")
    # REPO-GOV-V2 explicitly moved historical untracked runtime evidence here.
    # This location is local/ignored but its inventory and all expected SHA-256 values are tracked and frozen.
    ap.add_argument("--d3a2-render-result",default=r"evidence\local\legacy-root\r2_10_d2_a_render_result.json")
    ap.add_argument("--d3a2-dino-raw",default=r"evidence\local\legacy-root\r2_10_d2_b_dino_raw_scores.csv")
    ap.add_argument("--d3a2-xfeat-raw",default=r"evidence\local\legacy-root\r2_10_d2_c_xfeat_raw_scores.csv")
    ap.add_argument("--d3a2-joint",default=r"evidence\local\legacy-root\r2_10_d2_e_joint_scores.csv")
    ap.add_argument("--d3a2-mapping",default=r"D:\I2A\r2_10_d3_a2_private\private_mapping.json")
    ap.add_argument("--d3a2-labels",default=r"evidence\r2_10_d3_a2_assistant_review_diagnostic.csv")
    ap.add_argument("--d3a3-manifest",default=r"D:\I2A\r2_10_d3_a3_m1\manifest.json")
    ap.add_argument("--d3a3-m1-root",default=r"D:\I2A\r2_10_d3_a3_m1")
    ap.add_argument("--d3a3-render-root",default=r"D:\I2A\r2_10_d3_a3_m3_neutral_renders")
    ap.add_argument("--d3a3-render-inventory",default=r"D:\I2A\r2_10_d3_a3_m3_final\m3_canonical_render_inventory.json")
    ap.add_argument("--d3a3-joint",default=r"D:\I2A\r2_10_d3_a3_d3b\d3_a3_candidate_joint_scores.csv")
    ap.add_argument("--d3a3-mapping",default=r"D:\I2A\r2_10_d3_a3_review_package\private\private_mapping.json")
    ap.add_argument("--d3a3-labels",default=r"evidence\r2_10\d3\a3\d3_a3_primary_review_labels.csv")
    ap.add_argument("--dino-model-dir",default=r"D:\I2A\models\dino-vitb16-f010b059")
    ap.add_argument("--xfeat-repo",default=r"D:\I2A\models\xfeat-e92685f")
    ap.add_argument("--out-root",default=r"D:\I2A\r2_10_d3_n1_dev")
    a=ap.parse_args()

    repo=Path.cwd().resolve(); outroot=Path(a.out_root); outroot.mkdir(parents=True,exist_ok=True)
    auth=read_json(Path(a.authorization))
    require(auth.get("status")=="AUTHORIZED_DEVELOPMENT_ONLY" and auth.get("authorized") is True,"D3-N1 development authorization inactive")
    require(auth.get("holdout100")=="SEALED","holdout state mismatch")
    require(auth.get("fresh_validation_authorized") is False and auth.get("candidate_freeze_authorized") is False,"downstream scope unexpectedly open")

    verify_local_legacy_runtime_bindings(repo,a)
    meta=build_meta(repo,a)
    # Reverify both frozen render corpora before any model load or checkpoint reuse.
    verify_render_corpus(Path(a.d3a2_render_result),Path(a.d3a2_render_root),D3A2_RENDER_RESULT_SHA,2600)
    verify_render_corpus(Path(a.d3a3_render_inventory),Path(a.d3a3_render_root),D3A3_RENDER_INVENTORY_SHA,2600)
    models=load_models(repo,a)

    # Feasibility pilot: exactly 20 D3-A2 cases from the two lowest frozen object IDs.
    pilot_meta=[m for m in meta if m["cohort"]=="D3-A2" and m["object_id"] in PILOT_OBJECTS]
    require(len(pilot_meta)==20 and sorted({m["object_id"] for m in pilot_meta})==PILOT_OBJECTS,"pilot identity mismatch")
    pilotp=outroot/"pilot_result.json"
    if pilotp.exists():
        pilot=read_json(pilotp)
        require(pilot.get("verdict")=="D3_N1_FEASIBILITY_PILOT_PASS","existing pilot not PASS")
        require(pilot.get("design_lock_blob")==DESIGN_LOCK_BLOB,"pilot design drift")
    else:
        t0=time.time()
        pilot_rows=[load_or_process_case(outroot,m,models) for m in pilot_meta]
        elapsed=time.time()-t0
        # Repeat exact first two case controls, without changing checkpoints.
        repeat_diffs=[]
        for m,base in zip(pilot_meta[:2],pilot_rows[:2]):
            rep=process_case(m,models)
            repeat_diffs.append(max_abs_control_diff(base,rep))
        maxdiff=max(repeat_diffs)
        est=elapsed*10.0
        rss=process_memory_peak_gib()
        xpu=None
        try: xpu=float(models["torch"].xpu.max_memory_allocated())/(1024**3)
        except Exception: xpu=None
        pilot_pass=(maxdiff<=1e-6 and est<=3*3600 and (rss is None or rss<=24.0) and (xpu is None or xpu<=12.0))
        pilot={"stage":STAGE+"-PILOT","status":"COMPLETE","verdict":"D3_N1_FEASIBILITY_PILOT_PASS" if pilot_pass else "D3_N1_FEASIBILITY_PILOT_FAIL",
               "design_lock_blob":DESIGN_LOCK_BLOB,"objects":PILOT_OBJECTS,"case_count":20,
               "elapsed_s":elapsed,"estimated_full_200_s":est,"repeat_case_count":2,"max_repeat_control_abs_diff":maxdiff,
               "peak_host_rss_gib":rss,"peak_xpu_allocated_gib":xpu,
               "limits":{"estimated_full_200_s_max":10800,"host_rss_gib_max":24,"xpu_gib_max_if_available":12,"control_repeat_abs_tol":1e-6},
               "labels_read":False,"holdout_accessed":False,"holdout100":"SEALED"}
        pilotp.write_text(json.dumps(pilot,indent=2)+"\n",encoding="utf-8")
        require(pilot_pass,"D3-N1 feasibility pilot failed")

    # Full spent-development materialization, checkpointed case by case.
    case_results=[]
    for i,m in enumerate(meta,1):
        r=load_or_process_case(outroot,m,models)
        case_results.append(r)
        if i%10==0: print(f"[D3-N1] materialized {i}/200 cases",flush=True)
    require(len(case_results)==200,"development case result count mismatch")

    # Freeze development score plane BEFORE reading any utility label or private mapping.
    plane=[]
    for r in case_results:
        plane.append({"cohort":r["cohort"],"case_id":r["case_id"],"object_id":r["object_id"],
                      "dino_raw":r["dino_raw"],"xfeat_raw":r["xfeat_raw"],"raw_joint":r["raw_joint"],
                      "dino_H":r["dino"]["H"],"dino_L":r["dino"]["L"],"dino_valid":r["dino"]["valid"],"C_DINO":r["dino"]["C"],
                      "xfeat_H":r["xfeat"]["H"],"xfeat_L":r["xfeat"]["L"],"xfeat_valid":r["xfeat"]["valid"],"C_XFEAT":r["xfeat"]["C"],
                      "F":r["F"],"G":r["SCPC"]["G"],"scpc_best_view":r["SCPC"]["best_view"],
                      "scpc_iou":r["SCPC"]["IoU"],"scpc_bf1":r["SCPC"]["BF1"],"Q_dev":r["Q_dev"]})
    planep=outroot/"development_score_plane.csv"; write_csv(planep,plane)
    freezep=outroot/"development_score_freeze.json"
    freeze={"stage":STAGE+"-SCORE-FREEZE","status":"COMPLETE","case_count":200,
            "score_plane_sha256":sha256_file(planep),"design_doc_blob":DESIGN_DOC_BLOB,"design_lock_blob":DESIGN_LOCK_BLOB,
            "labels_read_during_materialization":False,"mapping_read_during_materialization":False,
            "candidate_freeze_performed":False,"holdout_accessed":False,"holdout100":"SEALED"}
    freezep.write_text(json.dumps(freeze,indent=2)+"\n",encoding="utf-8")

    # ONLY NOW read spent development labels and mappings.
    l2=load_csv(Path(a.d3a2_labels)); require(len(l2)==100 and labels_digest(l2)==D3A2_LABELSET_SHA,"D3-A2 diagnostic label set mismatch")
    l3=load_csv(Path(a.d3a3_labels)); require(len(l3)==100 and labels_digest(l3)==D3A3_LABELSET_SHA,"D3-A3 label set mismatch")
    m2p=Path(a.d3a2_mapping); m3p=Path(a.d3a3_mapping)
    require(sha256_file(m2p)==D3A2_MAPPING_SHA,"D3-A2 private mapping SHA mismatch")
    require(sha256_file(m3p)==D3A3_MAPPING_SHA,"D3-A3 private mapping SHA mismatch")
    map2=read_json(m2p).get("cases",[]); map3=read_json(m3p).get("mapping",[])
    require(len(map2)==len(map3)==100,"mapping count mismatch")
    lb2={r["review_id"]:r["review_label"] for r in l2}; lb3={r["review_id"]:r["review_label"] for r in l3}
    case_label={}
    for m in map2: case_label[("D3-A2",m["case_id"])]=lb2[m["review_id"]]
    for m in map3: case_label[("D3-A3",m["case_id"])]=lb3[m["review_id"]]
    require(len(case_label)==200,"case label join mismatch")

    eval_rows=[]
    for r in plane:
        lab=case_label[(r["cohort"],r["case_id"])]
        eval_rows.append({**r,"review_label":lab,"utility":LABEL_UTILITY[lab],"cluster_id":r["cohort"]+"::"+r["object_id"]})

    metrics={}
    for field in ("raw_joint","F","G","Q_dev"):
        rr=[r for r in eval_rows if r.get(field) not in (None,"")]
        metrics[field]={"valid_rows":len(rr),"all":concordance(rr,field,"all"),"same":concordance(rr,field,"same"),"cross":concordance(rr,field,"cross"),
                        "auc_nonreject":auc(rr,field,lambda x:x["review_label"]!="reject"),
                        "auc_accept":auc(rr,field,lambda x:x["review_label"]=="accept")}
    cohort_metrics={}
    for cohort in ("D3-A2","D3-A3"):
        cohort_metrics[cohort]={}
        cr=[r for r in eval_rows if r["cohort"]==cohort]
        for field in ("raw_joint","F","G","Q_dev"):
            rr=[r for r in cr if r.get(field) not in (None,"")]
            cohort_metrics[cohort][field]={"valid_rows":len(rr),"all":concordance(rr,field,"all"),
                                           "same":concordance(rr,field,"same"),"cross":concordance(rr,field,"cross")}
    per_object={}
    for cl in sorted({r["cluster_id"] for r in eval_rows}):
        rr=[r for r in eval_rows if r["cluster_id"]==cl]
        per_object[cl]={"n":len(rr),"label_counts":dict(Counter(r["review_label"] for r in rr)),
                        "scores":{f:summary([r[f] for r in rr if r.get(f) not in (None,"")]) for f in ("raw_joint","F","G","Q_dev")}}
    f_valid=[r for r in eval_rows if r.get("F") not in (None,"") and r.get("G") not in (None,"")]
    rho=spearman([float(r["F"]) for r in f_valid],[float(r["G"]) for r in f_valid]) if len(f_valid)>=2 else None

    dino_valid=sum(1 for r in plane if r["dino_valid"] in (True,"True","true","1",1))
    xfeat_valid=sum(1 for r in plane if r["xfeat_valid"] in (True,"True","true","1",1))
    g_valid=sum(1 for r in plane if r.get("G") not in (None,""))

    raw_cross=metrics["raw_joint"]["cross"]["value"]; raw_same=metrics["raw_joint"]["same"]["value"]; raw_all=metrics["raw_joint"]["all"]["value"]
    f_cross=metrics["F"]["cross"]["value"]; f_same=metrics["F"]["same"]["value"]
    g_all=metrics["G"]["all"]["value"]; g_auc=metrics["G"]["auc_nonreject"]["value"]
    q_all=metrics["Q_dev"]["all"]["value"]; q_cross=metrics["Q_dev"]["cross"]["value"]; q_same=metrics["Q_dev"]["same"]["value"]

    cal_checks={
      "dino_valid_ge_95pct":dino_valid>=190,
      "xfeat_valid_ge_95pct":xfeat_valid>=190,
      "F_cross_ge_0_50":f_cross is not None and f_cross>=0.50,
      "F_cross_improvement_ge_0_10":f_cross is not None and raw_cross is not None and f_cross-raw_cross>=0.10,
      "F_same_preserved":f_same is not None and raw_same is not None and f_same>=raw_same-0.05
    }
    cal_pass=all(cal_checks.values())

    geo_checks={
      "G_valid_ge_99pct":g_valid>=198,
      "G_all_gt_0_50":g_all is not None and g_all>0.50,
      "G_auc_nonreject_gt_0_55":g_auc is not None and g_auc>0.55,
      "F_G_abs_spearman_lt_0_90":rho is not None and abs(rho)<0.90
    }
    geo_pass=cal_pass and all(geo_checks.values())

    clusters=sorted({r["cluster_id"] for r in eval_rows})
    loo=[]
    for cl in clusters:
        rr=[r for r in eval_rows if r["cluster_id"]!=cl and r.get("Q_dev") not in (None,"")]
        v=concordance(rr,"Q_dev","all")["value"]
        if v is not None:loo.append({"left_out":cl,"concordance":v,"pass":v>0.50})
    loo_pass_fraction=(sum(1 for x in loo if x["pass"])/len(loo)) if loo else 0.0
    arch_checks={
      "Q_all_gt_0_50":q_all is not None and q_all>0.50,
      "Q_all_improvement_ge_0_10":q_all is not None and raw_all is not None and q_all-raw_all>=0.10,
      "Q_cross_gt_0_50":q_cross is not None and q_cross>0.50,
      "Q_same_preserved":q_same is not None and raw_same is not None and q_same>=raw_same-0.05,
      "LOO_pass_fraction_ge_0_80":loo_pass_fraction>=0.80
    }
    arch_pass=cal_pass and geo_pass and all(arch_checks.values())
    survived=cal_pass and geo_pass and arch_pass

    result={"stage":STAGE,"status":"COMPLETE","verdict":PASS_VERDICT,
            "classification":"MECHANISM_SURVIVED" if survived else "MECHANISM_FALSIFIED",
            "design_doc_blob":DESIGN_DOC_BLOB,"design_lock_blob":DESIGN_LOCK_BLOB,"design_qa_blob":DESIGN_QA_BLOB,
            "pilot_result_sha256":sha256_file(pilotp),"development_score_plane":str(planep),"development_score_plane_sha256":sha256_file(planep),
            "development_score_freeze_sha256":sha256_file(freezep),
            "cases":200,"objects":len(clusters),
            "validity":{"dino":dino_valid,"xfeat":xfeat_valid,"G":g_valid},
            "metrics":metrics,"cohort_metrics":cohort_metrics,"per_object":per_object,"F_G_spearman":rho,
            "survival":{"CAL":{"pass":cal_pass,"checks":cal_checks},
                        "GEO":{"pass":geo_pass,"checks":geo_checks},
                        "ARCH":{"pass":arch_pass,"checks":arch_checks,"leave_one_object_out":loo,"pass_fraction":loo_pass_fraction}},
            "candidate_freeze_eligible":survived,
            "candidate_name_if_frozen":"IRCA-DINO-XFEAT-SCPC-v1" if survived else None,
            "candidate_freeze_performed":False,
            "alternate_controls_searched":False,"alternate_geometry_metric_searched":False,"fusion_weights_searched":False,
            "threshold_selection_performed":False,"product_risk_performed":False,"fresh_validation_performed":False,
            "holdout_accessed":False,"holdout100":"SEALED"}
    resultp=outroot/"d3_n1_development_result.json"
    resultp.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"stage":STAGE,"verdict":PASS_VERDICT,"classification":result["classification"],
                      "CAL":cal_pass,"GEO":geo_pass,"ARCH":arch_pass,
                      "raw_joint_all":raw_all,"F_all":metrics["F"]["all"]["value"],"G_all":g_all,"Q_all":q_all,
                      "F_cross":f_cross,"Q_cross":q_cross,"F_G_spearman":rho,
                      "candidate_freeze_eligible":survived,"result":str(resultp),"result_sha256":sha256_file(resultp),
                      "holdout100":"SEALED"},indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
