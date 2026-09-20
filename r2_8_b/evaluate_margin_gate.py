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

def gate_diff(d,x,diqr,xiqr):
    sd=abs(d)/diqr;sx=abs(x)/xiqr
    if abs(sd-sx)<=1e-15:
        if (d>0 and x>0) or (d<0 and x<0):return d
        if d==0 and x==0:return 0.0
        return 0.0
    return d if sd>sx else x

def boundary_cells(rows,positive,invert,diqr,xiqr):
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
                    d=p['dino_score']-n['dino_score'];x=p['xfeat_score']-n['xfeat_score'];g=gate_diff(d,x,diqr,xiqr)
                    if invert:d=-d;x=-x;g=-g
                    vals.append((pv(d,0),pv(x,0),pv(g,0)))
                cells.append(vals)
    return cells

def ordinal_cells(rows,diqr,xiqr):
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    objs=sorted(by);cells=[]
    for i,oa in enumerate(objs):
        for ob in objs[i:]:
            if oa==ob:
                rr=by[oa];pairs=[(rr[x],rr[y]) for x in range(len(rr)) for y in range(x+1,len(rr)) if RANK[rr[x]['review_label']]!=RANK[rr[y]['review_label']]]
            else:
                pairs=[(a,b) for a in by[oa] for b in by[ob] if RANK[a['review_label']]!=RANK[b['review_label']]]
            if pairs:
                vals=[]
                for a,b in pairs:
                    hi,lo=(a,b) if RANK[a['review_label']]>RANK[b['review_label']] else (b,a)
                    d=hi['dino_score']-lo['dino_score'];x=hi['xfeat_score']-lo['xfeat_score'];g=gate_diff(d,x,diqr,xiqr)
                    vals.append((pv(d,0),pv(x,0),pv(g,0)))
                cells.append(vals)
    return cells

def summarize(cells):
    ds=[];xs=[];gs=[];os=[];sel_d=[];sel_x=[];sel_t=[]
    for vals in cells:
        ds.append(sum(v[0] for v in vals)/len(vals));xs.append(sum(v[1] for v in vals)/len(vals));gs.append(sum(v[2] for v in vals)/len(vals));os.append(sum(max(v[0],v[1]) for v in vals)/len(vals))
    d=sum(ds)/len(ds);x=sum(xs)/len(xs);g=sum(gs)/len(gs);o=sum(os)/len(os);best=max(d,x);og=o-best;gg=g-best
    return {'dino':d,'xfeat':x,'gate':g,'oracle':o,'better_single':best,'gated_gain':gg,'oracle_gain':og,'oracle_gap_remaining':o-g,'oracle_gain_capture_fraction':None if og<=0 else gg/og,'object_pair_cells':len(cells)}

def bundles(rows,diqr,xiqr):
    return {
      'accept_vs_nonaccept':summarize(boundary_cells(rows,lambda y:y=='accept',False,diqr,xiqr)),
      'reject_vs_nonreject':summarize(boundary_cells(rows,lambda y:y=='reject',True,diqr,xiqr)),
      'ordinal':summarize(ordinal_cells(rows,diqr,xiqr))
    }

def percentile(vals,q):
    vals=sorted(v for v in vals if v is not None and math.isfinite(v))
    if not vals:return None
    x=(len(vals)-1)*q;lo=int(math.floor(x));hi=int(math.ceil(x))
    if lo==hi:return vals[lo]
    w=x-lo;return vals[lo]*(1-w)+vals[hi]*w

def bootstrap(rows,diqr,xiqr,n=2000,seed=20260923):
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    objs=sorted(by);rng=random.Random(seed);store={k:[] for k in ('accept_vs_nonaccept','reject_vs_nonreject','ordinal')}
    for _ in range(n):
        sample=[]
        for j in range(len(objs)):
            obj=rng.choice(objs)
            for r in by[obj]:
                q=dict(r);q['object_id']=f'boot{j}:{obj}';sample.append(q)
        b=bundles(sample,diqr,xiqr)
        for k in store:store[k].append(b[k]['gated_gain'])
    return {k:[percentile(v,.025),percentile(v,.975)] for k,v in store.items()}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo-root',required=True);ap.add_argument('--matrix',required=True);ap.add_argument('--gate',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    repo=Path(a.repo_root).resolve();label_path=repo/'inputs/FROZEN_REVIEW_LABELS_METRICS.csv'
    if git_blob(label_path)!=LABEL_BLOB:raise RuntimeError('label blob mismatch')
    gate=json.loads(Path(a.gate).read_text(encoding='utf-8'))
    if gate.get('labels_accessed') is not False:raise RuntimeError('gate was not label-free')
    diqr=float(gate['dino_iqr']);xiqr=float(gate['xfeat_iqr'])
    rows=read_csv(a.matrix);labels={r['review_id']:r for r in read_csv(label_path)};merged=[]
    for r in rows:
        lab=labels.get(r['review_id'])
        if lab is None:raise RuntimeError(f"missing label {r['review_id']}")
        if lab.get('split')=='holdout':raise RuntimeError('HOLDOUT CONTAMINATION')
        q=dict(r);q['dino_score']=float(q['dino_score']);q['xfeat_score']=float(q['xfeat_score']);q['review_label']=lab['review_label'];merged.append(q)
    b=bundles(merged,diqr,xiqr);ci=bootstrap(merged,diqr,xiqr)
    supported=[]
    for k in b:
        b[k]['gated_gain_ci95']=ci[k];b[k]['gating_observability_supported']=ci[k][0] is not None and ci[k][0]>0
        if b[k]['gating_observability_supported']:supported.append(k)
    n=len(supported);classification='MARGIN_GATE_NOT_QUALIFIED' if n==0 else ('TARGET_SPECIFIC_MARGIN_GATE_SIGNAL' if n==1 else 'MULTI_TARGET_MARGIN_GATE_SIGNAL')
    out={'stage':'R2.8-B','status':'ADJUDICATED','classification':classification,'supported_targets':supported,'gate_rule':gate,'targets':b,'bootstrap':{'resamples':2000,'seed':20260923,'unit':'object identity','gate_scales':'fixed label-free IQRs'},'diagnostic_only':True,'production_candidate':False,'fusion_candidate_allowed':False,'holdout100':'SEALED','next_action':('close standardized-margin gate; do not search alternatives on current 120 labels; proceed XFeat-alone fresh confirmation or preregister a new gate only on fresh identities' if n==0 else 'eligible to design a transitive per-case explainable gating candidate prospectively; current 120 labels may not tune it; fresh identities required')}
    Path(a.out).write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps(out,indent=2))

if __name__=='__main__':main()
