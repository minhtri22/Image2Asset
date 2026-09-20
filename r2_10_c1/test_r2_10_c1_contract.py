from pathlib import Path
import json
REPO=Path(__file__).resolve().parent.parent

def main():
    c=json.loads((REPO/'contracts'/'r2_10_c1_availability_audit.json').read_text(encoding='utf-8'))
    ps=(REPO/'RUN_R2_10_C1_AVAILABILITY_AUDIT_WINDOWS.ps1').read_text(encoding='utf-8')
    assert c['stage']=='R2.10-C1'
    assert c['eligible_identity_universe']['count']==23
    assert len(c['frozen_view_rule'])==10
    assert c['selection_rule_frozen_before_audit']['morphology_or_label_selection'] is False
    assert c['governance']['generation_performed'] is False
    assert c['governance']['downloads_performed'] is False
    assert c['governance']['reallocation_authorized_by_this_stage'] is False
    assert 'AVAILABILITY_INSUFFICIENT_DATA_ACQUISITION_REQUIRED' in c['verdicts']
    assert 'fully_available=($rgbCount -eq 10 -and $maskCount -eq 10)' in ps
    assert 'Select-Object -First 10' in ps
    assert 'downloads_performed=$false' in ps
    assert 'review_labels_accessed=$false' in ps
    assert 'holdout_accessed=$false' in ps
    print('13/13 R2.10-C1 contract tests PASS')
if __name__=='__main__':main()
