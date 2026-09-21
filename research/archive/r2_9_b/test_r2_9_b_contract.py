from pathlib import Path
import json
REPO=Path(__file__).resolve().parent.parent

def main():
    c=json.loads((REPO/'contracts'/'r2_9_b_failure_decomposition.json').read_text(encoding='utf-8'))
    src=(REPO/'r2_9_b'/'analyze_operating_failure.py').read_text(encoding='utf-8')
    assert c['diagnostic_only'] is True
    assert c['governance']['no_threshold_selection'] is True
    assert c['governance']['no_budget_change'] is True
    assert c['governance']['fresh_confirmation_authorized'] is False
    assert '7140' in src
    assert 'PUBLISH_SIDE_STRUCTURAL_BLOCKER' in src
    assert 'po_xfeat_oof.csv' in src
    low=src.lower()
    assert 'holdout.csv' not in low
    assert '/holdout' not in low
    assert '\\holdout' not in low
    assert 'holdout100' in low
    print('11/11 R2.9-B contract tests PASS')
if __name__=='__main__':main()
