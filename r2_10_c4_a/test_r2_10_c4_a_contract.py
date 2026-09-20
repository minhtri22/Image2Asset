from pathlib import Path
import importlib.util,json
import numpy as np
REPO=Path(__file__).resolve().parent.parent

def load():
    p=REPO/'r2_10_c4_a'/'qualify_materializer.py'
    s=importlib.util.spec_from_file_location('c4a',p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    c=json.loads((REPO/'contracts'/'r2_10_c4_a_materializer_qualification.json').read_text(encoding='utf-8'))
    m=load()
    assert c['stage']=='R2.10-C4-A'
    assert c['historical_reference']['case_count']==500
    assert c['governance']['fresh_rgba_materialization_authorized'] is False
    assert c['governance']['review_labels_accessed'] is False
    assert c['governance']['holdout_accessed'] is False
    src=np.array([[[1,2,3],[4,5,6]]],dtype=np.uint8)
    alpha=np.array([[255,0]],dtype=np.uint8)
    assert m.reconstruct(src,alpha,'preserve_source_rgb')[0,1,:3].tolist()==[4,5,6]
    assert m.reconstruct(src,alpha,'zero')[0,1,:3].tolist()==[0,0,0]
    assert m.reconstruct(src,alpha,'white')[0,1,:3].tolist()==[255,255,255]
    assert m.bg_policy(src,src.copy(),alpha==0)=='preserve_source_rgb'
    print('10/10 R2.10-C4-A contract tests PASS')
if __name__=='__main__':main()
