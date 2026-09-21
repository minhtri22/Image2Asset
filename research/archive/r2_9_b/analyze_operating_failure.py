from __future__ import annotations
import argparse,csv,json,sys
from pathlib import Path

def load_eval(repo):
    sys.path.insert(0,str(repo/'analysis'/'quality_gate_eval'))
    import evaluate_selective_gate as e
    return e

def write_csv(path,rows):
    if not rows:
        path.write_text('',encoding='utf-8');return
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo-root',required=True);ap.add_argument('--out-dir',required=True);a=ap.parse_args()
    repo=Path(a.repo_root).resolve();out=Path(a.out_dir).resolve();out.mkdir(parents=True,exist_ok=True)
    e=load_eval(repo)
    rows=e.read_predictions(repo/'evidence'/'r2_7_a'/'po_xfeat_oof.csv')
    if len(rows)!=120:raise RuntimeError('expected 120 rows')
    ts=e.candidate_thresholds(rows)
    pts=[]
    for i,lo in enumerate(ts):
        for hi in ts[i+1:]:
            m=e.decision_metrics(rows,lo,hi)
            if m['published'] and m['rejected']:pts.append(m)
    if len(pts)!=7140:raise RuntimeError(f'expected 7140 threshold pairs, got {len(pts)}')
    pe=[p for p in pts if p['publish_error']<=0.05]
    re=[p for p in pts if p['reject_error']<=0.10]
    both=[p for p in pts if p['publish_error']<=0.05 and p['reject_error']<=0.10]
    full=[p for p in both if p['coverage']>=0.50]
    if not pe: blocker='PUBLISH_SIDE_STRUCTURAL_BLOCKER'
    elif not re: blocker='REJECT_SIDE_STRUCTURAL_BLOCKER'
    elif not both: blocker='JOINT_SIDE_RISK_BLOCKER'
    elif not full: blocker='COVERAGE_BLOCKER'
    else:blocker='UNEXPECTED_FEASIBLE_POINT'
    cov50=[p for p in pts if p['coverage']>=0.50]
    ordered=sorted(rows,key=lambda r:(-r['score'],r['review_id']))
    tail=[]
    counts={'accept':0,'borderline':0,'reject':0}
    for k,r in enumerate(ordered,1):
        counts[r['review_label']]+=1
        tail.append({'k':k,'threshold_score':r['score'],'accept':counts['accept'],'borderline':counts['borderline'],'reject':counts['reject'],'publish_error':1-counts['accept']/k})
    result={
      'stage':'R2.9-B','status':'COMPLETE','classification':blocker,
      'threshold_pairs':len(pts),
      'risk_budget':{'max_publish_error':0.05,'max_reject_error':0.10,'min_coverage':0.50},
      'min_publish_error_any':min(p['publish_error'] for p in pts),
      'min_publish_error_cov50':min(p['publish_error'] for p in cov50),
      'min_reject_error_any':min(p['reject_error'] for p in pts),
      'min_reject_error_cov50':min(p['reject_error'] for p in cov50),
      'counts':{
        'publish_side_ok':len(pe),'reject_side_ok':len(re),
        'both_side_risks_ok':len(both),'full_budget_ok':len(full)
      },
      'canonical_topk':{str(k):tail[k-1] for k in (1,5,10,20,40,60,120)},
      'fresh_confirmation_authorized':False,
      'candidate_or_budget_tuning_allowed':False,
      'holdout100':'SEALED'
    }
    write_csv(out/'ALL_THRESHOLD_PAIRS.csv',pts);write_csv(out/'PUBLISH_TAIL_ALL_K.csv',tail)
    (out/'R2_9_B_RESULT.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
