from __future__ import annotations
import argparse,csv,json,math,random,subprocess
from collections import defaultdict
from pathlib import Path

RANK={'reject':0,'borderline':1,'accept':2}
LABEL_BLOB='d3d8ef96fdf1e71b954f241062f17d4c436c582e'

def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def git_blob(path):return subprocess.check_output(['git','hash-object',str(path)],text=True).strip()

def pv(a,b):return 1.0 if a>b else (0.5 if a==b else 0.0)

def cells_for_boundary(rows,positive,invert=False):
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    objs=sorted(by);cells=[]
    for i,oa in enumerate(objs):
        for ob in objs[i:]:
            pairs=[]
            if oa==ob:
                P=[r for r in by[oa] if positive(r['review_label'])];N=[r for r in by[oa] if not positive(r['review_label'])]
                pairs=[(p,n) for p in P for n in N]
            else:
                for po,no in ((oa,ob),(ob,oa)):
                    P=[r for r in by[po] if positive(r['review_label'])];N=[r for r in by[no] if not positive(r['review_label'])]
                    pairs += [(p,n) for p in P for n in N]
            if pairs:
                vals=[]
                for p,n in pairs:
                    dd=p['dino_score']-n['dino_score'];xx=p['xfeat_score']-n['xfeat_score']
                    if invert:dd=-dd;xx=-xx
                    vals.append((pv(dd,0.0),pv(xx,0.0)))
                cells.append(vals)
    return cells

def cells_for_ordinal(rows):
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    objs=sorted(by);cells=[]
    for i,oa in enumerate(objs):
        for ob in objs[i:]:
            pairs=[]
            if oa==ob:
                rr=by[oa]
                pairs=[(rr[x],rr[y]) for x in range(len(rr)) for y in range(x+1,len(rr)) if RANK[rr[x]['review_label']]!=RANK[rr[y]['review_label']]]
            else:
                pairs=[(a,b) for a in by[oa] for b in by[ob] if RANK[a['review_label']]!=RANK[b['review_label']]]
            if pairs:
                vals=[]
                for a,b in pairs:
                    hi,lo=(a,b) if RANK[a['review_label']]>RANK[b['review_label']] else (b,a)
                    vals.append((pv(hi['dino_score'],lo['dino_score']),pv(hi['xfeat_score'],lo['xfeat_score'])))
                cells.append(vals)
    return cells

def summarize(cells):
    keys=['dino','xfeat','oracle','dino_better','xfeat_better','equal','dino_strict_only','xfeat_strict_only','both_strict','neither_strict']
    cell_sums={k:[] for k in keys}
    for vals in cells:
        acc={k:0.0 for k in keys}
        for d,x in vals:
            acc['dino']+=d;acc['xfeat']+=x;acc['oracle']+=max(d,x)
            acc['dino_better']+=1.0 if d>x else 0.0
            acc['xfeat_better']+=1.0 if x>d else 0.0
            acc['equal']+=1.0 if d==x else 0.0
            acc['dino_strict_only']+=1.0 if d==1.0 and x<1.0 else 0.0
            acc['xfeat_strict_only']+=1.0 if x==1.0 and d<1.0 else 0.0
            acc['both_strict']+=1.0 if d==1.0 and x==1.0 else 0.0
            acc['neither_strict']+=1.0 if d<1.0 and x<1.0 else 0.0
        n=len(vals)
        for k in keys:cell_sums[k].append(acc[k]/n)
    out={k:sum(v)/len(v) for k,v in cell_sums.items()}
    out['better_single']=max(out['dino'],out['xfeat'])
    out['oracle_gain']=out['oracle']-out['better_single']
    out['object_pair_cells']=len(cells)
    return out

def bundles(rows):
    return {
      'accept_vs_nonaccept':summarize(cells_for_boundary(rows,lambda y:y=='accept',False)),
      'reject_vs_nonreject':summarize(cells_for_boundary(rows,lambda y:y=='reject',True)),
      'ordinal':summarize(cells_for_ordinal(rows))
    }

def percentile(vals,q):
    vals=sorted(v for v in vals if v is not None and math.isfinite(v))
    if not vals:return None
    x=(len(vals)-1)*q;lo=int(math.floor(x));hi=int(math.ceil(x))
    if lo==hi:return vals[lo]
    w=x-lo;return vals[lo]*(1-w)+vals[hi]*w

def bootstrap(rows,n=2000,seed=20260922):
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    objs=sorted(by);rng=random.Random(seed);store={k:[] for k in ('accept_vs_nonaccept','reject_vs_nonreject','ordinal')}
    for _ in range(n):
        sample=[]
        for j in range(len(objs)):
            obj=rng.choice(objs)
            for r in by[obj]:
                q=dict(r);q['object_id']=f'boot{j}:{obj}';sample.append(q)
        b=bundles(sample)
        for k in store:store[k].append(b[k]['oracle_gain'])
    return {k:[percentile(v,0.025),percentile(v,0.975)] for k,v in store.items()}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo-root',required=True);ap.add_argument('--unlabeled-dir',required=True);ap.add_argument('--out-dir',required=True);a=ap.parse_args()
    repo=Path(a.repo_root).resolve();ud=Path(a.unlabeled_dir).resolve();out=Path(a.out_dir).resolve();out.mkdir(parents=True,exist_ok=True)
    label_path=repo/'inputs/FROZEN_REVIEW_LABELS_METRICS.csv'
    if git_blob(label_path)!=LABEL_BLOB:raise RuntimeError('label table blob mismatch')
    rows=read_csv(ud/'COMPLEMENTARITY_UNLABELED.csv')
    if len(rows)!=120:raise RuntimeError('unlabeled matrix row mismatch')
    labels={r['review_id']:r for r in read_csv(label_path)}
    merged=[]
    for r in rows:
        q=dict(r);lab=labels.get(r['review_id'])
        if lab is None:raise RuntimeError(f"missing label {r['review_id']}")
        if lab.get('split')=='holdout':raise RuntimeError('HOLDOUT CONTAMINATION')
        if q['case_id']!=lab['case_id'] or q['object_id']!=lab['object_id']:raise RuntimeError(f"label metadata mismatch {r['review_id']}")
        q['dino_score']=float(q['dino_score']);q['xfeat_score']=float(q['xfeat_score']);q['review_label']=lab['review_label'];merged.append(q)
    b=bundles(merged);ci=bootstrap(merged,2000,20260922)
    supported=[]
    for k in b:
        b[k]['oracle_gain_ci95']=ci[k];b[k]['complementarity_supported']=ci[k][0] is not None and ci[k][0]>0
        if b[k]['complementarity_supported']:supported.append(k)
    n=len(supported)
    classification='NO_ROBUST_COMPLEMENTARITY' if n==0 else ('TARGET_SPECIFIC_COMPLEMENTARITY' if n==1 else 'MULTI_TARGET_COMPLEMENTARITY')
    result={'stage':'R2.8-A','status':'ADJUDICATED','classification':classification,'supported_targets':supported,'targets':b,'bootstrap':{'resamples':2000,'seed':20260922,'unit':'object identity'},'diagnostic_only':True,'fusion_candidate_allowed':False,'weighted_sum_fitted':False,'holdout100':'SEALED','next_action':('proceed PO-XFEAT-MVC-v1 fresh-confirmation planning; do not open DINO-XFeat fusion' if n==0 else 'eligible to design a prospective explainable gating hypothesis; no tuning on current 120 labels; fresh identities required')}
    (out/'R2_8_A_RESULT.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
