from pathlib import Path
import json

REPO=Path(__file__).resolve().parent.parent

def main():
    risk=json.loads((REPO/'contracts'/'product_risk_budget_v1.json').read_text(encoding='utf-8'))
    qg=json.loads((REPO/'contracts'/'quality_gate_target_evaluation_v1_1.json').read_text(encoding='utf-8'))
    src=(REPO/'r2_9_a'/'adjudicate_operating_point.py').read_text(encoding='utf-8')
    wf=(REPO/'.github'/'workflows'/'r2_9_a_operating_point.yml').read_text(encoding='utf-8')
    assert risk['status']=='OWNER_APPROVED_FROZEN'
    assert risk['budgets']=={'max_publish_error':0.05,'max_reject_error':0.10,'min_coverage':0.50}
    assert qg['version']=='QG-TARGET-EVAL-v1.1'
    assert qg['operating_point']['risk_budget']['policy_version']=='PRODUCT-RISK-BUDGET-v1.0'
    assert qg['data_governance']['fresh_confirmation']['design']=='20 new object identities x 10 frozen source views = 200 cases'
    assert 'po_xfeat_oof.csv' in wf
    assert 'evaluate_selective_gate.py' in wf
    assert 'adjudicate_operating_point.py' in wf
    assert 'holdout' not in wf.lower()
    assert "candidate_or_budget_tuning_allowed':False" in src
    print('9/9 R2.9-A contract tests PASS')

if __name__=='__main__':main()
