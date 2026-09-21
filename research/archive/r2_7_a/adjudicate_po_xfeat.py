from __future__ import annotations
import argparse,json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--evaluation',required=True);ap.add_argument('--provenance',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    ev=json.loads(Path(a.evaluation).read_text(encoding='utf-8'));pr=json.loads(Path(a.provenance).read_text(encoding='utf-8'))
    if pr.get('candidate_id')!='PO-XFEAT-MVC-v1':raise RuntimeError('candidate provenance mismatch')
    if pr.get('labels_accessed_during_scoring') is not False or pr.get('holdout_accessed') is not False:raise RuntimeError('candidate scoring provenance violates governance')
    if ev.get('rows')!=120 or ev.get('objects')!=20:raise RuntimeError('evaluation population mismatch')
    passed=ev.get('group_discrimination_eligible') is True
    verdict='PASS_GROUP_DISCRIMINATION_GATE' if passed else 'FAIL_GROUP_DISCRIMINATION_GATE'
    out={'stage':'R2.7-A','candidate_id':'PO-XFEAT-MVC-v1','status':'ADJUDICATED','verdict':verdict,'group_discrimination_eligible':passed,'metrics':ev['metrics'],'cluster_bootstrap':ev['cluster_bootstrap'],'risk_budget_complete':ev.get('operating_point_budget_complete',False),'selected_operating_point':ev.get('selected_operating_point'),'candidate_closed':not passed,'fresh_confirmation_planning_eligible':passed,'dino_xfeat_complementarity_study_next':True,'fusion_candidate_allowed':False,'holdout100':'SEALED'}
    Path(a.out).write_text(json.dumps(out,indent=2),encoding='utf-8')
    print(json.dumps({'candidate':'PO-XFEAT-MVC-v1','verdict':verdict,'holdout100':'SEALED','fusion_candidate_allowed':False},indent=2))

if __name__=='__main__':main()
