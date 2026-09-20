from pathlib import Path
import importlib.util,json,hashlib,tempfile
import numpy as np
REPO=Path(__file__).resolve().parent.parent

def load():
    p=REPO/'r2_10_c4_b'/'materialize_fresh_rgba.py'
    s=importlib.util.spec_from_file_location('c4b',p)
    m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def main():
    c=json.loads((REPO/'contracts'/'r2_10_c4_b_fresh_rgba_materialization.json').read_text(encoding='utf-8'))
    m=load()
    assert c['stage']=='R2.10-C4-B'
    assert c['parent']['c4_a_verdict']=='RGBA_MATERIALIZER_QUALIFIED'
    assert c['materializer']['rgb_rule'].startswith('preserve source RGB')
    assert c['frozen_cohort']['case_count']==100
    assert c['frozen_cohort']['substitutions_allowed'] is False
    assert c['frozen_cohort']['post_view_filtering_allowed'] is False
    assert c['governance']['reconstruction_authorized'] is False
    assert c['governance']['review_labels_accessed'] is False
    assert len(m.OBJECTS)==10 and len(m.VIEWS)==10
    assert len(m.expected_case_keys())==100
    b=b'abc'
    assert m.sha256_bytes(b)==hashlib.sha256(b).hexdigest()
    print('11/11 R2.10-C4-B contract tests PASS')

if __name__=='__main__':
    main()
