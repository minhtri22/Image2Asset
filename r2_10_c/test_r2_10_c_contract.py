from pathlib import Path
import json
REPO=Path(__file__).resolve().parent.parent

def main():
    c=json.loads((REPO/'contracts'/'r2_10_c_fresh_dev_freeze.json').read_text(encoding='utf-8'))
    ps=(REPO/'RUN_R2_10_C_PREFLIGHT_WINDOWS.ps1').read_text(encoding='utf-8')
    assert c['stage']=='R2.10-C'
    assert len(c['identities'])==10
    assert len(c['view_rule']['views'])==10
    assert c['view_rule']['case_count']==100
    assert [v['view_id'] for v in c['view_rule']['views']]==['v00','v02','v04','v06','v08','v10','v12','v14','v16','v18']
    assert c['preflight']['camera_prefix_substitution']=='FORBIDDEN'
    assert c['governance']['rgba_staging_authorized'] is False
    assert c['governance']['human_review_authorized'] is False
    for bad in ('010_potted_meat_can','014_lemon','015_peach','017_orange','021_bleach_cleanser'):
        assert bad not in c['identities']
    assert 'review_labels_accessed=$false' in ps
    assert 'holdout_accessed=$false' in ps
    assert 'generation_performed=$false' in ps
    assert 'substitution_performed=$false' in ps
    print('18/18 R2.10-C contract tests PASS')
if __name__=='__main__':main()
