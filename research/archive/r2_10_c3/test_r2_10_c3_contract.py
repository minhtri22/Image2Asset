from pathlib import Path
import importlib.util,json,tempfile,hashlib
REPO=Path(__file__).resolve().parent.parent

def load():
    p=REPO/'r2_10_c3'/'selective_acquisition.py'
    s=importlib.util.spec_from_file_location('c3',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    c=json.loads((REPO/'contracts'/'r2_10_c3_selective_acquisition.json').read_text(encoding='utf-8'))
    m=load()
    assert c['stage']=='R2.10-C3'
    assert len(c['identities'])==10 and len(c['frozen_views'])==10
    assert c['source']['expected_compressed_bytes']['022_windex_bottle']==661259024
    assert c['governance']['rgba_generation_authorized'] is False
    assert c['governance']['review_labels_accessed'] is False
    assert c['governance']['holdout_accessed'] is False
    assert len(m.OBJECTS)==10 and len(m.VIEWS)==10
    assert m.OBJECTS[-1]=='044_flat_screwdriver'
    assert '028_skillet_lid' not in m.OBJECTS
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'x.bin';p.write_bytes(b'abc')
        assert m.sha256_file(p)==hashlib.sha256(b'abc').hexdigest()
    print('11/11 R2.10-C3 contract tests PASS')
if __name__=='__main__':main()
