from __future__ import annotations
import io, math, hashlib, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
import trimesh

BASE_FEATURES=[
    "icp_aligned_chamfer",
    "icp_surface_p95",
    "icp_fscore_0_05",
    "icp_fscore_0_10",
]
PART_FEATURES=[
    "part_hole_count_delta",
    "part_hole_area_delta",
    "part_endpoint_delta",
    "part_branch_delta",
    "part_skeleton_length_log_delta",
    "part_erosion_area_l1",
    "part_erosion_component_l1",
    "part_concavity_delta",
]

def sha256_file(path:Path, chunk=1024*1024):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(chunk),b""): h.update(b)
    return h.hexdigest()

def zip_index(z):
    return {n.replace("\\","/"):n for n in z.namelist()}

def read_member(z,idx,suffix):
    suffix=suffix.replace("\\","/")
    ms=[orig for norm,orig in idx.items() if norm.endswith(suffix)]
    if not ms:return None
    ms.sort(key=len)
    return z.read(ms[0])

def load_case_glb(case_id,cal_z,cal_idx,replay_z,replay_idx):
    gsuf=f"staging/{case_id}/blender/final.glb"
    gb=read_member(cal_z,cal_idx,gsuf)
    origin="calibration400"
    if gb is None:
        gb=read_member(replay_z,replay_idx,gsuf)
        origin="replay4"
    if gb is None:
        raise FileNotFoundError(f"missing final.glb for {case_id}")
    return gb,origin

def load_source_alpha_mask(dataset_root,case_id):
    p=Path(dataset_root)/"staged500"/"images"/f"{case_id}.png"
    if not p.exists():
        raise FileNotFoundError(f"staged RGBA source not found: {p}")
    im=Image.open(p)
    if im.mode not in ("RGBA","LA") and "transparency" not in im.info:
        raise ValueError(f"source image has no alpha channel: {p} mode={im.mode}")
    rgba=im.convert("RGBA")
    alpha=np.asarray(rgba)[:,:,3]
    mask=alpha>0
    if not mask.any():
        raise ValueError(f"empty source alpha mask: {p}")
    if mask.all():
        raise ValueError(f"degenerate all-foreground alpha mask: {p}")
    return mask,sha256_file(p)

def components(mask,conn8=False):
    m=np.asarray(mask,bool); h,w=m.shape
    seen=np.zeros_like(m,bool); cs=[]
    nbr4=((-1,0),(1,0),(0,-1),(0,1))
    nbr8=tuple((dy,dx) for dy in (-1,0,1) for dx in (-1,0,1) if (dy,dx)!=(0,0))
    nbr=nbr8 if conn8 else nbr4
    for y,x in zip(*np.nonzero(m)):
        if seen[y,x]:continue
        stack=[(int(y),int(x))];seen[y,x]=True;pts=[]
        while stack:
            yy,xx=stack.pop();pts.append((yy,xx))
            for dy,dx in nbr:
                ny,nx=yy+dy,xx+dx
                if 0<=ny<h and 0<=nx<w and m[ny,nx] and not seen[ny,nx]:
                    seen[ny,nx]=True;stack.append((ny,nx))
        cs.append(pts)
    return cs

def largest_reasonable_components(mask):
    h,w=mask.shape; cs=components(mask)
    if not cs:return mask.astype(bool)
    out=np.zeros_like(mask,bool);min_keep=max(12,int(h*w*0.00015))
    for c in cs:
        if len(c)>=min_keep:
            yy,xx=zip(*c);out[np.array(yy),np.array(xx)]=True
    if not out.any():
        c=max(cs,key=len);yy,xx=zip(*c);out[np.array(yy),np.array(xx)]=True
    return out

def bbox(mask):
    ys,xs=np.nonzero(mask)
    return int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)

def pca_angle(mask):
    ys,xs=np.nonzero(mask);pts=np.c_[xs.astype(float),ys.astype(float)]
    if len(pts)<3:return 0.0
    pts-=pts.mean(0); vals,vecs=np.linalg.eigh(np.cov(pts,rowvar=False))
    v=vecs[:,np.argmax(vals)]
    return math.degrees(math.atan2(v[1],v[0]))

def normalize_mask(mask,size=192):
    im=Image.fromarray((np.asarray(mask,bool).astype(np.uint8)*255),"L")
    im=im.rotate(pca_angle(mask),resample=Image.Resampling.NEAREST,expand=True,fillcolor=0)
    m=np.asarray(im)>127
    x0,y0,x1,y1=bbox(m)
    crop=Image.fromarray((m[y0:y1,x0:x1].astype(np.uint8)*255),"L")
    cw,ch=crop.size;scale=min((size-12)/max(cw,1),(size-12)/max(ch,1))
    nw=max(1,int(round(cw*scale)));nh=max(1,int(round(ch*scale)))
    crop=crop.resize((nw,nh),Image.Resampling.NEAREST)
    out=Image.new("L",(size,size),0);out.paste(crop,((size-nw)//2,(size-nh)//2))
    return np.asarray(out)>127

def iou(a,b):
    u=np.logical_or(a,b).sum()
    return float(np.logical_and(a,b).sum()/u) if u else 1.0

def orthobasis(view):
    d=np.asarray(view,float);d/=np.linalg.norm(d)
    ref=np.array([0.,0.,1.])
    if abs(float(np.dot(d,ref)))>.92:ref=np.array([0.,1.,0.])
    u=np.cross(ref,d);u/=np.linalg.norm(u)
    v=np.cross(d,u);v/=np.linalg.norm(v)
    return u,v

def parse_direction(did):
    import re
    vals=[int(x) for x in re.findall(r"[+-][01]",did)]
    if len(vals)!=3:raise ValueError(f"bad direction {did}")
    v=np.array(vals,float);v/=np.linalg.norm(v)
    return v

def scene_to_mesh(glb):
    obj=trimesh.load(io.BytesIO(glb),file_type="glb",force="scene",process=False)
    if isinstance(obj,trimesh.Trimesh):return obj
    if not isinstance(obj,trimesh.Scene):raise TypeError(type(obj))
    try:m=obj.to_geometry()
    except Exception:m=obj.dump(concatenate=True)
    if isinstance(m,list):m=trimesh.util.concatenate(m)
    if not isinstance(m,trimesh.Trimesh):raise TypeError(type(m))
    return m

def project_mesh_triangles(mesh,view,size=192):
    verts=np.asarray(mesh.vertices,float)
    faces=np.asarray(mesh.faces,np.int64)
    if len(verts)==0 or len(faces)==0:raise ValueError("empty mesh")
    u,v=orthobasis(view);xy=np.c_[verts@u,verts@v]
    lo=xy.min(0);hi=xy.max(0);span=np.maximum(hi-lo,1e-9)
    scale=(size-12)/max(span);pix=(xy-lo)*scale;used=span*scale
    pix[:,0]+=(size-used[0])/2;pix[:,1]+=(size-used[1])/2;pix[:,1]=(size-1)-pix[:,1]
    tri=np.rint(pix[faces]).astype(int)
    im=Image.new("L",(size,size),0)
    from PIL import ImageDraw
    dr=ImageDraw.Draw(im)
    for t in tri:
        dr.polygon([(int(x),int(y)) for x,y in t],fill=255)
    return np.asarray(im)>0

def align_variant(src,proj):
    variants=[proj,np.rot90(proj,2),np.fliplr(proj),np.flipud(proj)]
    scores=[iou(src,v) for v in variants]
    return variants[int(np.argmax(scores))],float(max(scores))

def background_holes(mask):
    m=np.asarray(mask,bool);bg=~m;h,w=m.shape
    seen=np.zeros_like(bg,bool)
    holes=[];nbr=((-1,0),(1,0),(0,-1),(0,1))
    for y,x in zip(*np.nonzero(bg)):
        if seen[y,x]:continue
        stack=[(int(y),int(x))];seen[y,x]=True;pts=[];touch=False
        while stack:
            yy,xx=stack.pop();pts.append((yy,xx))
            if yy in (0,h-1) or xx in (0,w-1):touch=True
            for dy,dx in nbr:
                ny,nx=yy+dy,xx+dx
                if 0<=ny<h and 0<=nx<w and bg[ny,nx] and not seen[ny,nx]:
                    seen[ny,nx]=True;stack.append((ny,nx))
        if not touch:holes.append(pts)
    return holes

def erode8(mask,iterations=1):
    m=np.asarray(mask,bool).copy()
    for _ in range(iterations):
        p=np.pad(m,1,constant_values=False)
        nxt=np.ones_like(m,bool)
        for dy in range(3):
            for dx in range(3):
                nxt &= p[dy:dy+m.shape[0],dx:dx+m.shape[1]]
        m=nxt
        if not m.any():break
    return m

def zhang_suen(mask,max_iter=256):
    m=np.asarray(mask,bool).astype(np.uint8)
    h,w=m.shape
    if h<3 or w<3:return m.astype(bool)
    def trans(p):
        seq=p+[p[0]]
        return sum(1 for a,b in zip(seq,seq[1:]) if a==0 and b==1)
    for _ in range(max_iter):
        changed=False
        for step in (0,1):
            rem=[]
            for y in range(1,h-1):
                for x in range(1,w-1):
                    if m[y,x]!=1:continue
                    p2=m[y-1,x];p3=m[y-1,x+1];p4=m[y,x+1];p5=m[y+1,x+1]
                    p6=m[y+1,x];p7=m[y+1,x-1];p8=m[y,x-1];p9=m[y-1,x-1]
                    ps=[p2,p3,p4,p5,p6,p7,p8,p9]
                    B=sum(ps);A=trans(ps)
                    if not (2<=B<=6 and A==1):continue
                    if step==0:
                        if p2*p4*p6!=0 or p4*p6*p8!=0:continue
                    else:
                        if p2*p4*p8!=0 or p2*p6*p8!=0:continue
                    rem.append((y,x))
            if rem:
                changed=True
                for y,x in rem:m[y,x]=0
        if not changed:break
    return m.astype(bool)

def skeleton_stats(mask):
    sk=zhang_suen(mask)
    ys,xs=np.nonzero(sk)
    if not len(xs):return 0,0,0.0
    endpoint=np.zeros_like(sk,bool);branch=np.zeros_like(sk,bool)
    p=np.pad(sk,1,constant_values=False)
    for y,x in zip(ys,xs):
        n=int(p[y:y+3,x:x+3].sum()-1)
        if n==1:endpoint[y,x]=True
        elif n>=3:branch[y,x]=True
    branch_n=len(components(branch,conn8=True))
    endpoint_n=len(components(endpoint,conn8=True))
    x0,y0,x1,y1=bbox(mask)
    diag=max(math.hypot(x1-x0,y1-y0),1.0)
    return endpoint_n,branch_n,float(sk.sum()/diag)

def convex_hull(points):
    pts=sorted(set((float(x),float(y)) for x,y in points))
    if len(pts)<=1:return pts
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[]
    for p in pts:
        while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
        lo.append(p)
    hi=[]
    for p in reversed(pts):
        while len(hi)>=2 and cross(hi[-2],hi[-1],p)<=0:hi.pop()
        hi.append(p)
    return lo[:-1]+hi[:-1]

def poly_area(poly):
    if len(poly)<3:return 0.0
    return abs(sum(x1*y2-x2*y1 for (x1,y1),(x2,y2) in zip(poly,poly[1:]+poly[:1])))/2

def concavity(mask):
    ys,xs=np.nonzero(mask);pts=np.c_[xs,ys]
    if len(pts)>5000:pts=pts[np.linspace(0,len(pts)-1,5000).astype(int)]
    ha=max(poly_area(convex_hull(pts.tolist())),1.0)
    return float(max(0.0,1.0-mask.sum()/ha))

def topology_signature(mask):
    m=np.asarray(mask,bool)
    holes=background_holes(m)
    hole_count=len(holes)
    hole_area=sum(len(h) for h in holes)/max(float(m.size),1.0)
    ep,bp,sl=skeleton_stats(m)
    x0,y0,x1,y1=bbox(m);mind=max(1,min(x1-x0,y1-y0))
    depths=sorted(set(max(1,int(round(mind*f))) for f in (0.01,0.02,0.04)))
    areas=[];comps=[]
    base=max(float(m.sum()),1.0)
    for d in depths:
        e=erode8(m,d);areas.append(float(e.sum()/base))
        comps.append(float(len(components(e))) if e.any() else 0.0)
    while len(areas)<3:areas.append(areas[-1] if areas else 0.0)
    while len(comps)<3:comps.append(comps[-1] if comps else 0.0)
    return {
        "hole_count":float(hole_count),
        "hole_area":float(hole_area),
        "endpoints":float(ep),
        "branches":float(bp),
        "skeleton_length":float(sl),
        "erosion_areas":areas[:3],
        "erosion_components":comps[:3],
        "concavity":concavity(m),
    }

def part_features(src_mask,proj_mask):
    src=normalize_mask(src_mask);proj=normalize_mask(proj_mask)
    aligned,match_iou=align_variant(src,proj)
    a=topology_signature(src);b=topology_signature(aligned)
    return {
        "part_hole_count_delta":abs(a["hole_count"]-b["hole_count"]),
        "part_hole_area_delta":abs(a["hole_area"]-b["hole_area"]),
        "part_endpoint_delta":abs(a["endpoints"]-b["endpoints"]),
        "part_branch_delta":abs(a["branches"]-b["branches"]),
        "part_skeleton_length_log_delta":abs(math.log(max(a["skeleton_length"],1e-6)/max(b["skeleton_length"],1e-6))),
        "part_erosion_area_l1":float(np.mean(np.abs(np.array(a["erosion_areas"])-np.array(b["erosion_areas"])))),
        "part_erosion_component_l1":float(np.mean(np.abs(np.array(a["erosion_components"])-np.array(b["erosion_components"])))),
        "part_concavity_delta":abs(a["concavity"]-b["concavity"]),
        "part_alignment_iou":match_iou,
    }

def auc(y,score):
    y=np.asarray(y,int);score=np.asarray(score,float)
    pos=score[y==1];neg=score[y==0]
    if not len(pos) or not len(neg):return float("nan")
    return float(np.mean([(a>b)+.5*(a==b) for a in pos for b in neg]))

def cls_metrics(y,pred):
    y=np.asarray(y,int);pred=np.asarray(pred,int)
    tp=int(((y==1)&(pred==1)).sum());tn=int(((y==0)&(pred==0)).sum())
    fp=int(((y==0)&(pred==1)).sum());fn=int(((y==1)&(pred==0)).sum())
    tpr=tp/max(tp+fn,1);tnr=tn/max(tn+fp,1)
    return {"TP":tp,"TN":tn,"FP":fp,"FN":fn,
            "balanced_accuracy":(tpr+tnr)/2,
            "reject_recall":tn/max(tn+fp,1),
            "reject_precision":tn/max(tn+fn,1)}

def fit_logistic(X,y,l2=1.0,max_iter=100):
    X=np.asarray(X,float);y=np.asarray(y,float)
    mu=X.mean(0);sd=X.std(0);sd[sd<1e-9]=1
    Z=(X-mu)/sd;A=np.c_[np.ones(len(Z)),Z]
    w=np.zeros(A.shape[1]);reg=np.eye(A.shape[1])*l2;reg[0,0]=0
    for _ in range(max_iter):
        z=np.clip(A@w,-30,30);p=1/(1+np.exp(-z))
        grad=A.T@(p-y)+reg@w
        W=p*(1-p);H=A.T@(A*W[:,None])+reg+np.eye(A.shape[1])*1e-8
        step=np.linalg.solve(H,grad);w2=w-step
        if np.linalg.norm(w2-w)<1e-8:w=w2;break
        w=w2
    return {"mean":mu,"std":sd,"weights":w}

def predict(model,X):
    X=np.asarray(X,float);Z=(X-model["mean"])/model["std"]
    z=np.clip(np.c_[np.ones(len(Z)),Z]@model["weights"],-30,30)
    return 1/(1+np.exp(-z))

def choose_threshold(y,p):
    best=None
    for t in sorted(set([0.,1.]+[float(x) for x in p])):
        m=cls_metrics(y,(np.asarray(p)>=t).astype(int))
        key=(m["balanced_accuracy"],m["reject_recall"],-abs(t-.5))
        if best is None or key>best[0]:best=(key,t,m)
    return float(best[1]),best[2]
