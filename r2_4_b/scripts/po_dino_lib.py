from __future__ import annotations
import math
import numpy as np
from PIL import Image

MEAN=np.array([0.485,0.456,0.406],dtype=np.float32)
STD=np.array([0.229,0.224,0.225],dtype=np.float32)

def directions26():
    out=[]
    for x in (-1,0,1):
        for y in (-1,0,1):
            for z in (-1,0,1):
                if x==0 and y==0 and z==0: continue
                v=np.array([x,y,z],dtype=np.float32)
                v/=np.linalg.norm(v)
                out.append((f"d{x:+d}{y:+d}{z:+d}",v))
    return out

DIRECTIONS=directions26()

def crop_square_rgba(img:Image.Image, margin_fraction=0.10, out_size=224, bg=128, grayscale=True):
    rgba=img.convert('RGBA')
    arr=np.asarray(rgba)
    alpha=arr[:,:,3]>0
    if not alpha.any(): raise ValueError('empty alpha foreground')
    ys,xs=np.nonzero(alpha)
    x0,x1=int(xs.min()),int(xs.max()+1); y0,y1=int(ys.min()),int(ys.max()+1)
    w=x1-x0; h=y1-y0; m=int(math.ceil(max(w,h)*margin_fraction))
    x0=max(0,x0-m); y0=max(0,y0-m); x1=min(arr.shape[1],x1+m); y1=min(arr.shape[0],y1+m)
    rgb=arr[y0:y1,x0:x1,:3].astype(np.float32)
    a=(arr[y0:y1,x0:x1,3:4].astype(np.float32)/255.0)
    comp=rgb*a + float(bg)*(1.0-a)
    if grayscale:
        g=(0.299*comp[:,:,0]+0.587*comp[:,:,1]+0.114*comp[:,:,2])
        comp=np.repeat(g[:,:,None],3,axis=2)
    mask=(a[:,:,0]>0)
    H,W=mask.shape; side=max(H,W)
    canvas=np.zeros((side,side,3),dtype=np.uint8)+bg
    cmask=np.zeros((side,side),dtype=np.uint8)
    yy=(side-H)//2; xx=(side-W)//2
    canvas[yy:yy+H,xx:xx+W]=np.clip(comp,0,255).astype(np.uint8)
    cmask[yy:yy+H,xx:xx+W]=mask.astype(np.uint8)*255
    im=Image.fromarray(canvas,'RGB').resize((out_size,out_size),Image.Resampling.BICUBIC)
    mm=Image.fromarray(cmask,'L').resize((out_size,out_size),Image.Resampling.BOX)
    return im, np.asarray(mm,dtype=np.float32)/255.0

def image_to_tensor(img:Image.Image):
    a=np.asarray(img.convert('RGB'),dtype=np.float32)/255.0
    a=(a-MEAN)/STD
    return np.transpose(a,(2,0,1)).astype(np.float32)

def patch_mask(mask224:np.ndarray, grid=14, threshold=0.25):
    if mask224.shape!=(224,224): raise ValueError(mask224.shape)
    im=Image.fromarray(np.clip(mask224*255,0,255).astype(np.uint8),'L').resize((grid,grid),Image.Resampling.BOX)
    occ=np.asarray(im,dtype=np.float32)/255.0
    sel=occ.reshape(-1)>=threshold
    if not sel.any(): sel[np.argmax(occ.reshape(-1))]=True
    return sel

def l2norm(x,axis=-1,eps=1e-12):
    return x/np.maximum(np.linalg.norm(x,axis=axis,keepdims=True),eps)

def symmetric_patch_nn_cosine(src_tokens,render_tokens,src_sel,render_sel):
    s=l2norm(np.asarray(src_tokens,dtype=np.float32)[np.asarray(src_sel,bool)])
    r=l2norm(np.asarray(render_tokens,dtype=np.float32)[np.asarray(render_sel,bool)])
    if len(s)==0 or len(r)==0: raise ValueError('no foreground patch tokens')
    sim=s@r.T
    return float((sim.max(axis=1).mean()+sim.max(axis=0).mean())/2.0)

def best_view_score(src_tokens,src_sel,view_tokens_and_masks):
    best=None
    for view_id,tok,sel in view_tokens_and_masks:
        sc=symmetric_patch_nn_cosine(src_tokens,tok,src_sel,sel)
        if best is None or sc>best[1]: best=(view_id,sc)
    if best is None: raise ValueError('no rendered views')
    return best
