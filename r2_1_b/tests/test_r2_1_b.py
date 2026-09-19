from pathlib import Path
import sys, math
import numpy as np
import trimesh
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"scripts"))
from r2_1_b_lib import *

def rect_mask(h=192,w=192):
    m=np.zeros((h,w),bool);m[55:140,45:150]=True;return m

def donut_mask():
    m=rect_mask();m[80:115,80:115]=False;return m

def t_mask():
    m=np.zeros((192,192),bool)
    m[35:65,45:150]=True;m[60:155,85:110]=True
    return m

def stem_mask():
    m=np.zeros((192,192),bool);m[35:155,85:110]=True;return m

def test_hole_detection():
    assert len(background_holes(donut_mask()))==1
    assert len(background_holes(rect_mask()))==0

def test_skeleton_topology():
    ep,bp,sl=skeleton_stats(t_mask())
    ep2,bp2,sl2=skeleton_stats(stem_mask())
    assert ep>=3,(ep,bp,sl)
    assert bp>=1,(ep,bp,sl)
    assert ep2==2,(ep2,bp2,sl2)

def test_part_features_hole_loss():
    a=donut_mask();b=rect_mask()
    f=part_features(a,b)
    assert f["part_hole_count_delta"]>=1
    assert f["part_hole_area_delta"]>0

def test_part_features_branch_loss():
    a=t_mask();b=stem_mask()
    f=part_features(a,b)
    assert f["part_endpoint_delta"]>=1 or f["part_branch_delta"]>=1

def test_direction_parse():
    v=parse_direction("d+1-1+0")
    assert np.isclose(np.linalg.norm(v),1.0)
    assert v[0]>0 and v[1]<0 and v[2]==0

def test_source_alpha_contract():
    import tempfile
    from pathlib import Path
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); p=root/"staged500"/"images"; p.mkdir(parents=True)
        arr=np.zeros((32,32,4),dtype=np.uint8)
        arr[:,:,:3]=128
        arr[8:24,10:22,3]=255
        Image.fromarray(arr,"RGBA").save(p/"case1.png")
        m,sha=load_source_alpha_mask(root,"case1")
        assert int(m.sum())==16*12
        assert len(sha)==64
        Image.fromarray(arr[:,:,:3],"RGB").save(p/"case2.png")
        try:
            load_source_alpha_mask(root,"case2")
            raise AssertionError("RGB source without alpha must fail")
        except ValueError:
            pass

def test_logistic():
    rng=np.random.default_rng(5)
    y=np.r_[np.zeros(40,dtype=int),np.ones(40,dtype=int)]
    X=np.c_[rng.normal(size=80),y+rng.normal(0,.15,80)]
    m=fit_logistic(X,y);p=predict(m,X)
    assert auc(y,p)>0.95

def main():
    ts=[test_hole_detection,test_skeleton_topology,test_part_features_hole_loss,
        test_part_features_branch_loss,test_direction_parse,test_source_alpha_contract,test_logistic]
    for t in ts:t();print(t.__name__,"PASS")
    print(f"{len(ts)}/{len(ts)} tests PASS")
if __name__=="__main__":main()
