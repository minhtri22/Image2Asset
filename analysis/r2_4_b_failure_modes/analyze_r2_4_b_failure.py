from __future__ import annotations
import csv,json,hashlib,sys
from collections import defaultdict,Counter
from pathlib import Path

RANK={'reject':0,'borderline':1,'accept':2}

def read_csv(p):
    with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def pair(a,b):return 1.0 if a>b else 0.5 if a==b else 0.0
def mean(xs):return sum(xs)/len(xs) if xs else None

def stats(xs):
    xs=sorted(xs)
    if not xs:return None
    n=len(xs)
    return {'n':n,'mean':mean(xs),'min':xs[0],'median':xs[n//2] if n%2 else (xs[n//2-1]+xs[n//2])/2,'max':xs[-1]}

def pairwise(rows,hi,lo):
    H=[float(r['score']) for r in rows if r['review_label']==hi]
    L=[float(r['score']) for r in rows if r['review_label']==lo]
    return mean([pair(h,l) for h in H for l in L]),len(H)*len(L)

def obj_bal_pair(rows,hi,lo):
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    objs=sorted(by);cells=[]
    for i,oa in enumerate(objs):
        for ob in objs[i:]:
            vals=[]
            if oa==ob:
                H=[float(r['score']) for r in by[oa] if r['review_label']==hi]
                L=[float(r['score']) for r in by[oa] if r['review_label']==lo]
                vals=[pair(h,l) for h in H for l in L]
            else:
                for ho,loobj in ((oa,ob),(ob,oa)):
                    H=[float(r['score']) for r in by[ho] if r['review_label']==hi]
                    L=[float(r['score']) for r in by[loobj] if r['review_label']==lo]
                    vals.extend(pair(h,l) for h in H for l in L)
            if vals:cells.append(mean(vals))
    return mean(cells),len(cells)

def within_auc(g,positive,invert=False):
    P=[r for r in g if r['review_label']==positive]
    N=[r for r in g if r['review_label']!=positive]
    if not P or not N:return None
    vals=[]
    for p in P:
        ps=float(p['score']);ps=-ps if invert else ps
        for n in N:
            ns=float(n['score']);ns=-ns if invert else ns
            vals.append(pair(ps,ns))
    return mean(vals)

def within_ord(g):
    vals=[]
    for i,a in enumerate(g):
        for b in g[i+1:]:
            if RANK[a['review_label']]==RANK[b['review_label']]:continue
            hi,lo=(a,b) if RANK[a['review_label']]>RANK[b['review_label']] else (b,a)
            vals.append(pair(float(hi['score']),float(lo['score'])))
    return mean(vals)

def cross_within_cells(rows,kind):
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    objs=sorted(by);cross=[];within=[]
    for i,oa in enumerate(objs):
        for ob in objs[i:]:
            vals=[]
            if kind in ('accept','reject'):
                pos=kind;invert=kind=='reject'
                groups=[(oa,oa)] if oa==ob else [(oa,ob),(ob,oa)]
                for po,no in groups:
                    P=[r for r in by[po] if r['review_label']==pos]
                    N=[r for r in by[no] if r['review_label']!=pos]
                    for p in P:
                        ps=float(p['score']);ps=-ps if invert else ps
                        for n in N:
                            ns=float(n['score']);ns=-ns if invert else ns
                            vals.append(pair(ps,ns))
            else:
                if oa==ob:
                    rr=by[oa];pairs=[(rr[x],rr[y]) for x in range(len(rr)) for y in range(x+1,len(rr))]
                else:pairs=[(a,b) for a in by[oa] for b in by[ob]]
                for a,b in pairs:
                    if RANK[a['review_label']]==RANK[b['review_label']]:continue
                    hi,lo=(a,b) if RANK[a['review_label']]>RANK[b['review_label']] else (b,a)
                    vals.append(pair(float(hi['score']),float(lo['score'])))
            if vals:(within if oa==ob else cross).append(mean(vals))
    return {'within_cell_count':len(within),'within_cell_mean':mean(within),'cross_cell_count':len(cross),'cross_cell_mean':mean(cross)}

def eta_squared(rows,key):
    scores=[float(r['score']) for r in rows];grand=mean(scores)
    total=sum((x-grand)**2 for x in scores)
    by=defaultdict(list)
    for r in rows:by[r[key]].append(float(r['score']))
    between=sum(len(xs)*(mean(xs)-grand)**2 for xs in by.values())
    return between/total if total else None

def sha256(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def main(root,out):
    root=Path(root);rows=read_csv(root/'po_dino_oof.csv')
    for r in rows:r['score']=float(r['score'])
    q=json.loads((root/'QUALITY_GATE_EVAL.json').read_text())
    prov=json.loads((root/'po_dino_scores_unlabeled.csv.provenance.json').read_text())
    frontier=read_csv(root/'RISK_COVERAGE_FRONTIER.csv')
    labels={lab:stats([r['score'] for r in rows if r['review_label']==lab]) for lab in RANK}
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    within={'accept':[],'reject':[],'ordinal':[]}
    for g in by.values():
        a=within_auc(g,'accept',False); r=within_auc(g,'reject',True); o=within_ord(g)
        if a is not None:within['accept'].append(a)
        if r is not None:within['reject'].append(r)
        if o is not None:within['ordinal'].append(o)
    sorted_rows=sorted(rows,key=lambda r:r['score'])
    views=Counter(r['best_view'] for r in rows)
    feasible=[]
    for p in frontier:
        pe=float(p['publish_error']);re=float(p['reject_error']);cov=float(p['coverage'])
        if pe<=.05 and re<=.10 and cov>=.50:feasible.append(p)
    result={
      'candidate':'PO-DINO-MVC-v1',
      'verdict':'FAIL_GROUP_DISCRIMINATION_GATE',
      'canonical_evaluator':q,
      'provenance':prov,
      'file_sha256':{p.name:sha256(p) for p in root.iterdir() if p.is_file()},
      'label_score_stats':labels,
      'pairwise_ordering':{
        'pooled_accept_gt_borderline':dict(zip(('value','row_pairs'),pairwise(rows,'accept','borderline'))),
        'pooled_accept_gt_reject':dict(zip(('value','row_pairs'),pairwise(rows,'accept','reject'))),
        'pooled_borderline_gt_reject':dict(zip(('value','row_pairs'),pairwise(rows,'borderline','reject'))),
        'object_balanced_accept_gt_borderline':dict(zip(('value','object_pair_cells'),obj_bal_pair(rows,'accept','borderline'))),
        'object_balanced_accept_gt_reject':dict(zip(('value','object_pair_cells'),obj_bal_pair(rows,'accept','reject'))),
        'object_balanced_borderline_gt_reject':dict(zip(('value','object_pair_cells'),obj_bal_pair(rows,'borderline','reject'))),
      },
      'within_object_metric_means':{k:{'objects_defined':len(v),'mean':mean(v)} for k,v in within.items()},
      'cross_vs_within_object_cells':{k:cross_within_cells(rows,k) for k in ('accept','reject','ordinal')},
      'variance_explained_eta_squared':{'object_id':eta_squared(rows,'object_id'),'review_label':eta_squared(rows,'review_label')},
      'score_extremes':{'highest_10':sorted(rows,key=lambda r:r['score'],reverse=True)[:10],'lowest_10':sorted_rows[:10]},
      'best_view_frequency':dict(views.most_common()),
      'diagnostic_only_provisional_5_10_50':{'feasible_frontier_points':len(feasible),'operationalized':False},
      'interpretation':{
        'boundary_collapse':'BORDERLINE vs REJECT ordering is approximately chance/inverted while ACCEPT separation is materially stronger.',
        'object_morphology_confound':'Object identity explains substantially more score variance than review label; within-object metrics are weak while cross-object cells are stronger.',
        'max_view_hypothesis':'UNRESOLVED: only best_view and max score were archived; full 26-view score vectors are required to test opportunistic max-view matching.',
        'representation_vs_aggregation':'UNRESOLVED: current evidence cannot distinguish DINO representation insufficiency from max-view aggregation loss.'
      }
    }
    Path(out).write_text(json.dumps(result,indent=2),encoding='utf-8')

if __name__=='__main__':main(sys.argv[1],sys.argv[2])
