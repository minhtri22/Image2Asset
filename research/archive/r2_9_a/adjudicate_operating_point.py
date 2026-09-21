from __future__ import annotations
import argparse,json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--evaluation',required=True)
    ap.add_argument('--out',required=True)
    a=ap.parse_args()
    ev=json.loads(Path(a.evaluation).read_text(encoding='utf-8'))
    if ev.get('contract_version')!='QG-TARGET-EVAL-v1.1':
        raise RuntimeError('contract version mismatch')
    if ev.get('rows')!=120 or ev.get('objects')!=20:
        raise RuntimeError('development population mismatch')
    disc=ev.get('group_discrimination_eligible') is True
    budget=ev.get('operating_point_budget_complete') is True
    op=ev.get('selected_operating_point')
    if not budget:
        raise RuntimeError('risk budget unexpectedly incomplete')
    passed=disc and op is not None
    verdict='PASS_OPERATING_POINT_QUALIFICATION' if passed else 'OPERATING_POINT_NOT_QUALIFIED'
    out={
      'stage':'R2.9-A',
      'candidate_id':'PO-XFEAT-MVC-v1',
      'status':'ADJUDICATED',
      'verdict':verdict,
      'group_discrimination_eligible':disc,
      'risk_budget_version':'PRODUCT-RISK-BUDGET-v1.0',
      'risk_budget':{'max_publish_error':0.05,'max_reject_error':0.10,'min_coverage':0.50},
      'selected_operating_point':op,
      'fresh_confirmation_eligible':passed,
      'holdout100':'SEALED',
      'candidate_or_budget_tuning_allowed':False
    }
    Path(a.out).write_text(json.dumps(out,indent=2),encoding='utf-8')
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
