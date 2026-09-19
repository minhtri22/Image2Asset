from __future__ import annotations
import numpy as np

def mutual_nn_no_cutoff(desc0, desc1):
    a=np.asarray(desc0,dtype=np.float32)
    b=np.asarray(desc1,dtype=np.float32)
    if a.ndim!=2 or b.ndim!=2:
        raise ValueError('descriptors must be rank-2')
    if len(a)==0 or len(b)==0:
        return np.empty((0,),dtype=np.int64),np.empty((0,),dtype=np.int64),np.empty((0,),dtype=np.float32)
    sim=a@b.T
    m01=np.argmax(sim,axis=1)
    m10=np.argmax(sim,axis=0)
    i0=np.arange(len(a),dtype=np.int64)
    keep=m10[m01]==i0
    i0=i0[keep]
    i1=m01[keep].astype(np.int64)
    scores=sim[i0,i1].astype(np.float32)
    return i0,i1,scores

def safe_stats(values):
    v=np.asarray(values,dtype=np.float64)
    if v.size==0:
        return {'mean':None,'median':None,'q10':None}
    return {
        'mean':float(np.mean(v)),
        'median':float(np.median(v)),
        'q10':float(np.quantile(v,0.10,method='linear')),
    }
