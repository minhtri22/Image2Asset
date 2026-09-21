from pathlib import Path
import importlib.util
import numpy as np

HERE=Path(__file__).resolve().parent
REPO=HERE.parent
XF0=REPO/'r2_6_xf0'

def load_lib():
    p=XF0/'xfeat_lib.py'
    spec=importlib.util.spec_from_file_location('xfeat_lib',p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def main():
    src=(XF0/'run_xf0.py').read_text(encoding='utf-8')
    protocol=(REPO/'docs'/'R2_6_XF0_PROTOCOL.md').read_text(encoding='utf-8')

    assert 'PREREGISTERED_NOT_RUN' in protocol
    assert 'e92685f57f8318b18725c5c8c0bd28c7fe188d9a' in protocol
    assert '9da942e9c7406b8add3746bf98d4b1840233cd92' in protocol
    assert "PINNED_COMMIT='e92685f57f8318b18725c5c8c0bd28c7fe188d9a'" in src
    assert "PINNED_WEIGHT_BLOB='9da942e9c7406b8add3746bf98d4b1840233cd92'" in src
    assert "['review_label']" not in src
    assert '["review_label"]' not in src
    assert 'attach_labels' not in src
    assert 'FROZEN_REVIEW_LABELS' not in src
    assert 'chamfer' not in src.lower()
    assert 'holdout' in src
    assert "'holdout_accessed':False" in src
    assert 'min_cossim' not in src

    lib=load_lib()
    a=np.array([[1,0],[0,1],[-1,0]],dtype=np.float32)
    b=np.array([[1,0],[0,1]],dtype=np.float32)
    i0,i1,s=lib.mutual_nn_no_cutoff(a,b)
    assert i0.tolist()==[0,1]
    assert i1.tolist()==[0,1]
    assert np.allclose(s,[1,1])

    e0,e1,es=lib.mutual_nn_no_cutoff(np.empty((0,2),np.float32),b)
    assert len(e0)==len(e1)==len(es)==0

    st=lib.safe_stats([0.1,0.2,0.9])
    assert abs(st['median']-0.2)<1e-12
    assert lib.safe_stats([])=={'mean':None,'median':None,'q10':None}

    print('18/18 XF0 contract tests PASS')

if __name__=='__main__':main()
