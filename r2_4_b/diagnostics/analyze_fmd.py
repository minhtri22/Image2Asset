from __future__ import annotations
import argparse,csv,importlib.util,json,random,sys
from collections import defaultdict
from pathlib import Path
import numpy as np

PERF_SUMMARIES=('max','mean','median','q25','q10')
HFM3_SUMMARIES=('max','median','q25')
BOOTSTRAP_SEED=20260920
N_BOOT=2000
MAX_REPRO_TOL=1e-6
RANK={'reject':0,'borderline':1,'accept':2}

def expected_view_ids():
    return {
        f'd{x:+d}{y:+d}{z:+d}'
        for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1)
        if not (x==0 and y==0 and z==0)
    }

def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def write_csv(path,rows):
    if not rows:return
    with Path(path).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

def load_evaluator(repo_root):
    p=Path(repo_root)/'analysis'/'quality_gate_eval'/'evaluate_selective_gate.py'
    spec=importlib.util.spec_from_file_location('qg_eval',p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def summarize_scores(values):
    a=np.asarray(values,dtype=np.float64)
    if a.size!=26:raise ValueError(f'expected 26 view scores, got {a.size}')
    s=np.sort(a)
    return {
        'max':float(s[-1]),
        'mean':float(np.mean(a)),
        'median':float(np.median(a)),
        'q25':float(np.quantile(a,0.25,method='linear')),
        'q10':float(np.quantile(a,0.10,method='linear')),
        'min':float(s[0]),
        'std':float(np.std(a,ddof=0)),
        'range':float(s[-1]-s[0]),
        'top1_minus_top2':float(s[-1]-s[-2]),
        'top1_minus_median':float(s[-1]-np.median(a)),
    }

def freeze_case_summaries(per_view_rows):
    required={'review_id','case_id','object_id','view_id','view_score'}
    if not per_view_rows or not required.issubset(per_view_rows[0]):
        raise ValueError('invalid per-view schema')
    by=defaultdict(list)
    for r in per_view_rows:by[r['review_id']].append(r)
    if len(by)!=120:raise RuntimeError(f'expected 120 review ids, got {len(by)}')
    expected=expected_view_ids();out=[]
    for rid in sorted(by):
        rr=by[rid]
        case_ids={r['case_id'] for r in rr};objs={r['object_id'] for r in rr};views={r['view_id'] for r in rr}
        if len(rr)!=26 or views!=expected:raise RuntimeError(f'{rid}: frozen 26-view set mismatch')
        if len(case_ids)!=1 or len(objs)!=1:raise RuntimeError(f'{rid}: inconsistent case/object metadata')
        row={'review_id':rid,'case_id':next(iter(case_ids)),'object_id':next(iter(objs))}
        row.update(summarize_scores([float(r['view_score']) for r in rr]))
        out.append(row)
    return out

def attach_summary_score(oof_rows,summaries,key):
    sm={r['review_id']:r for r in summaries}
    if set(sm)!={r['review_id'] for r in oof_rows}:raise RuntimeError('OOF/per-view review_id mismatch')
    out=[]
    for r in oof_rows:
        q=dict(r);q['score']=float(sm[r['review_id']][key]);out.append(q)
    return out

def consistency_gate(oof_rows,summaries):
    sm={r['review_id']:r for r in summaries}
    bad=[]
    for r in oof_rows:
        d=abs(float(r['score'])-float(sm[r['review_id']]['max']))
        if d>MAX_REPRO_TOL:bad.append((r['review_id'],d,float(r['score']),float(sm[r['review_id']]['max'])))
    if bad:
        rid,d,old,new=bad[0]
        raise RuntimeError(f'max reproduction FAIL: {len(bad)} case(s); first={rid} abs_diff={d} archived={old} regenerated={new}')
    return max(abs(float(r['score'])-float(sm[r['review_id']]['max'])) for r in oof_rows)

def metric_value(bundle,which):
    if which=='reject':return bundle['reject_vs_nonreject']['object_balanced_auc']
    if which=='ordinal':return bundle['ordinal']['object_balanced_concordance']
    raise ValueError(which)

def paired_diff_bootstrap(ev,base_rows,alt_rows,which,n_boot=N_BOOT,seed=BOOTSTRAP_SEED):
    by_base=defaultdict(list);by_alt=defaultdict(list)
    for r in base_rows:by_base[r['object_id']].append(r)
    for r in alt_rows:by_alt[r['object_id']].append(r)
    objs=sorted(by_base)
    if objs!=sorted(by_alt):raise RuntimeError('paired bootstrap object mismatch')
    rng=random.Random(seed);diffs=[]
    for _ in range(n_boot):
        sb=[];sa=[]
        draws=[rng.choice(objs) for _ in objs]
        for j,obj in enumerate(draws):
            for source,target in ((by_base,sb),(by_alt,sa)):
                for r in source[obj]:
                    q=dict(r);q['object_id']=f'boot{j}:{obj}';target.append(q)
        vb=metric_value(ev.metric_bundle(sb),which)
        va=metric_value(ev.metric_bundle(sa),which)
        diffs.append(va-vb)
    return {
        'n_boot':n_boot,'seed':seed,
        'point_difference':metric_value(ev.metric_bundle(alt_rows),which)-metric_value(ev.metric_bundle(base_rows),which),
        'ci95':[ev.percentile(diffs,0.025),ev.percentile(diffs,0.975)]
    }

def eta_squared(rows):
    scores=[float(r['score']) for r in rows];grand=sum(scores)/len(scores)
    total=sum((x-grand)**2 for x in scores)
    def eta(key):
        by=defaultdict(list)
        for r in rows:by[r[key]].append(float(r['score']))
        between=sum(len(v)*(sum(v)/len(v)-grand)**2 for v in by.values())
        return between/total if total else None
    return {'object_id':eta('object_id'),'review_label':eta('review_label')}

def pair_value(a,b):return 1.0 if a>b else 0.5 if a==b else 0.0

def cross_within(rows,kind):
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    objs=sorted(by);within=[];cross=[]
    for i,oa in enumerate(objs):
        for ob in objs[i:]:
            vals=[]
            if kind=='reject':
                groups=[(oa,oa)] if oa==ob else [(oa,ob),(ob,oa)]
                for po,no in groups:
                    P=[r for r in by[po] if r['review_label']=='reject']
                    N=[r for r in by[no] if r['review_label']!='reject']
                    for p in P:
                        for n in N:vals.append(pair_value(-float(p['score']),-float(n['score'])))
            elif kind=='ordinal':
                if oa==ob:
                    rr=by[oa];pairs=[(rr[x],rr[y]) for x in range(len(rr)) for y in range(x+1,len(rr))]
                else:pairs=[(a,b) for a in by[oa] for b in by[ob]]
                for a,b in pairs:
                    if RANK[a['review_label']]==RANK[b['review_label']]:continue
                    hi,lo=(a,b) if RANK[a['review_label']]>RANK[b['review_label']] else (b,a)
                    vals.append(pair_value(float(hi['score']),float(lo['score'])))
            else:raise ValueError(kind)
            if vals:(within if oa==ob else cross).append(sum(vals)/len(vals))
    return {
        'within_cell_count':len(within),'within_cell_mean':sum(within)/len(within),
        'cross_cell_count':len(cross),'cross_cell_mean':sum(cross)/len(cross)
    }

def hfm3_diagnostics(rows_by_summary):
    out={};support=True
    for key in HFM3_SUMMARIES:
        rows=rows_by_summary[key]
        eta=eta_squared(rows);rej=cross_within(rows,'reject');ordv=cross_within(rows,'ordinal')
        conditions={
            'object_eta_gt_label_eta':eta['object_id']>eta['review_label'],
            'reject_within_lt_cross':rej['within_cell_mean']<rej['cross_cell_mean'],
            'ordinal_within_lt_cross':ordv['within_cell_mean']<ordv['cross_cell_mean'],
        }
        support=support and all(conditions.values())
        out[key]={'eta_squared':eta,'reject_cells':rej,'ordinal_cells':ordv,'conditions':conditions}
    return {'supported':support,'summaries':out}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--repo-root',required=True)
    ap.add_argument('--per-view',required=True)
    ap.add_argument('--archived-oof',required=True)
    ap.add_argument('--out-dir',required=True)
    a=ap.parse_args()

    ev=load_evaluator(a.repo_root)
    per=read_csv(a.per_view);oof=ev.read_predictions(Path(a.archived_oof))
    summaries=freeze_case_summaries(per)
    max_diff=consistency_gate(oof,summaries)

    outdir=Path(a.out_dir);outdir.mkdir(parents=True,exist_ok=True)
    write_csv(outdir/'CASE_SUMMARIES_UNLABELED.csv',summaries)

    rows_by={k:attach_summary_score(oof,summaries,k) for k in PERF_SUMMARIES}
    evals={}
    for k,rows in rows_by.items():
        metrics=ev.metric_bundle(rows)
        boot=ev.cluster_bootstrap(rows,n_boot=N_BOOT,seed=BOOTSTRAP_SEED)
        evals[k]={'metrics':metrics,'cluster_bootstrap':boot}

    paired={}
    for alt in ('median','q25'):
        paired[alt]={
            'reject':paired_diff_bootstrap(ev,rows_by['max'],rows_by[alt],'reject'),
            'ordinal':paired_diff_bootstrap(ev,rows_by['max'],rows_by[alt],'ordinal'),
        }

    hfm2=all(paired[alt][metric]['ci95'][0]>0 for alt in ('median','q25') for metric in ('reject','ordinal'))
    hfm1=(not hfm2) and all(
        evals[k]['cluster_bootstrap']['reject_ob_auc_ci95'][0]<=0.5
        and evals[k]['cluster_bootstrap']['ordinal_ob_concordance_ci95'][0]<=0.5
        for k in PERF_SUMMARIES
    )
    hfm3=hfm3_diagnostics(rows_by)

    result={
        'stage':'R2.4-B-FMD',
        'status':'DIAGNOSTIC_COMPLETE',
        'parent_candidate':'PO-DINO-MVC-v1',
        'parent_candidate_remains_closed':True,
        'max_reproduction':{'tolerance':MAX_REPRO_TOL,'max_abs_diff':max_diff,'pass':True},
        'diagnostic_summaries':evals,
        'paired_max_vs_robust':paired,
        'hypotheses':{
            'H-FM1_representation_tested_summary_insufficiency':{'supported':hfm1},
            'H-FM2_max_view_opportunism':{'supported':hfm2},
            'H-FM3_object_morphology_confound':hfm3,
        },
        'governance':{
            'candidate_promotion_allowed':False,
            'new_score_selection_allowed':False,
            'fresh_identity_confirmation_required_for_any_new_candidate':True,
            'holdout100':'SEALED',
        }
    }
    (outdir/'FMD_RESULT.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({
        'max_reproduction_pass':True,
        'H-FM1':hfm1,
        'H-FM2':hfm2,
        'H-FM3':hfm3['supported'],
        'candidate_promotion_allowed':False,
        'holdout100':'SEALED',
    },indent=2))

if __name__=='__main__':main()
