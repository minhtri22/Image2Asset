from pathlib import Path
import sys
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'scripts'))
from po_dino_lib import *

def test_dirs():assert len(DIRECTIONS)==26 and len(set(x[0] for x in DIRECTIONS))==26

def test_crop_mask():
    a=np.zeros((100,80,4),dtype=np.uint8);a[:,:,:3]=128;a[20:80,20:60,:3]=200;a[20:80,20:60,3]=255
    im,m=crop_square_rgba(Image.fromarray(a,'RGBA'));assert im.size==(224,224) and m.shape==(224,224) and 0<m.mean()<1

def test_patch_mask():
    m=np.zeros((224,224),np.float32);m[56:168,56:168]=1;s=patch_mask(m);assert s.shape==(196,) and 0<s.sum()<196

def test_patch_similarity_identity():
    rng=np.random.default_rng(1);x=rng.normal(size=(196,32)).astype(np.float32);sel=np.ones(196,bool)
    assert symmetric_patch_nn_cosine(x,x,sel,sel)>.999

def test_patch_similarity_missing():
    x=np.eye(16,dtype=np.float32);y=x[:8];s=l2norm(x);r=l2norm(y);sim=s@r.T
    sc=(sim.max(1).mean()+sim.max(0).mean())/2
    assert sc<1.0

def test_best_view():
    src=np.eye(4,dtype=np.float32);sel=np.ones(4,bool);bad=-src.copy();good=src.copy()
    v,sc=best_view_score(src,sel,[('bad',bad,sel),('good',good,sel)])
    assert v=='good' and sc>.999

def main():
    ts=[test_dirs,test_crop_mask,test_patch_mask,test_patch_similarity_identity,test_patch_similarity_missing,test_best_view]
    for t in ts:t();print(t.__name__,'PASS')
    print(f'{len(ts)}/{len(ts)} tests PASS')
if __name__=='__main__':main()
