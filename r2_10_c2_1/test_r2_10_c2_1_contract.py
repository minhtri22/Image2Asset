from pathlib import Path
import json
REPO=Path(__file__).resolve().parent.parent

def main():
    c=json.loads((REPO/'contracts'/'r2_10_c2_1_source_eligibility_repair.json').read_text(encoding='utf-8'))
    src=(REPO/'r2_10_c2_1'/'remote_acquisition_preflight.py').read_text(encoding='utf-8')
    assert c['stage']=='R2.10-C2.1'
    assert c['source_eligibility_rule']['finding']['excluded_identity']=='028_skillet_lid'
    assert c['source_eligibility_rule']['finding']['replacement_identity']=='044_flat_screwdriver'
    assert len(c['deterministic_reselection']['repaired_targets'])==10
    assert '028_skillet_lid' not in c['deterministic_reselection']['repaired_targets']
    assert c['deterministic_reselection']['repaired_targets'][-1]=='044_flat_screwdriver'
    assert c['deterministic_reselection']['view_rule_changed'] is False
    assert c['deterministic_reselection']['labels_used'] is False
    assert '044_flat_screwdriver' in src
    assert '028_skillet_lid' not in src
    assert 'Range' in src and 'bytes=0-0' in src
    assert 'REPAIRED_REMOTE_PREFLIGHT_PASS' in src
    print('12/12 R2.10-C2.1 contract tests PASS')
if __name__=='__main__':main()
