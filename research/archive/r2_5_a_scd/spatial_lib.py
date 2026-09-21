from __future__ import annotations
import numpy as np

def l2norm(x,axis=-1,eps=1e-12):
    x=np.asarray(x,dtype=np.float32)
    return x/np.maximum(np.linalg.norm(x,axis=axis,keepdims=True),eps)

def grid_coords(grid:int)->np.ndarray:
    if grid<2:raise ValueError('grid must be >=2')
    idx=np.arange(grid*grid)
    y,x=np.divmod(idx,grid)
    c=np.stack([x,y],axis=1).astype(np.float64)
    return (c/float(grid-1))*2.0-1.0

def cosine_nn_matches(src_tokens,render_tokens,src_sel,render_sel):
    sidx=np.flatnonzero(np.asarray(src_sel,bool))
    ridx=np.flatnonzero(np.asarray(render_sel,bool))
    if len(sidx)<2 or len(ridx)<2:
        raise ValueError(f'need >=2 foreground patches in each image, got {len(sidx)}/{len(ridx)}')
    s=l2norm(np.asarray(src_tokens,dtype=np.float32)[sidx])
    r=l2norm(np.asarray(render_tokens,dtype=np.float32)[ridx])
    sim=s@r.T
    fwd=np.argmax(sim,axis=1)
    bwd=np.argmax(sim,axis=0)
    score=float((sim.max(axis=1).mean()+sim.max(axis=0).mean())/2.0)
    return {
        'score':score,
        'src_indices':sidx,
        'render_indices':ridx,
        'forward_match_local':fwd,
        'backward_match_local':bwd,
    }

def similarity_procrustes_normalized_rms(x,y,eps=1e-12):
    x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    if x.shape!=y.shape or x.ndim!=2 or x.shape[1]!=2 or len(x)<2:
        raise ValueError(f'invalid coordinate shapes {x.shape}/{y.shape}')
    xc=x-x.mean(axis=0,keepdims=True)
    yc=y-y.mean(axis=0,keepdims=True)
    denom=float(np.sum(xc*xc))
    yrms=float(np.sqrt(np.mean(np.sum(yc*yc,axis=1))))
    if denom<=eps or yrms<=eps:raise ValueError('degenerate spatial support')
    u,s,vt=np.linalg.svd(xc.T@yc,full_matrices=False)
    rot=u@vt
    scale=float(np.sum(s)/denom)
    fit=scale*(xc@rot)
    rms=float(np.sqrt(np.mean(np.sum((fit-yc)**2,axis=1))))
    return rms/max(yrms,eps)

def spatial_correspondence_diagnostic(src_tokens,render_tokens,src_sel,render_sel,grid:int):
    m=cosine_nn_matches(src_tokens,render_tokens,src_sel,render_sel)
    coords=grid_coords(grid)
    sidx=m['src_indices'];ridx=m['render_indices']
    fwd_target=ridx[m['forward_match_local']]
    bwd_target=sidx[m['backward_match_local']]
    fwd=similarity_procrustes_normalized_rms(coords[sidx],coords[fwd_target])
    bwd=similarity_procrustes_normalized_rms(coords[ridx],coords[bwd_target])
    distortion=float((fwd+bwd)/2.0)
    return {
        'cosine_score':m['score'],
        'forward_distortion':fwd,
        'backward_distortion':bwd,
        'spatial_distortion':distortion,
        'spatial_coherence':-distortion,
        'source_patch_count':int(len(sidx)),
        'render_patch_count':int(len(ridx)),
    }
