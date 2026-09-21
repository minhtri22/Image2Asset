from __future__ import annotations
import argparse,csv,importlib.util,json
from pathlib import Path

BOOTSTRAP_SEED=20260921
N_BOOT=2000
REPRO_TOL=1e-6

def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def load_evaluator(repo_root):
    p=Path(repo_root)/'analysis'/'quality_gate_eval'/'evaluate_selective_gate.py'
    spec=importlib.util.spec_from_file_location('qg_eval',p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--repo-root',required=True)
    ap.add_argument('--scd',required=True)
    ap.add_argument('--archived-oof',required=True)
    ap.add_argument('--out-dir',required=True)
    a=ap.parse_args()

    ev=load_evaluator(a.repo_root)
    rows=read_csv(a.scd)
    if len(rows)!=120:raise RuntimeError(f'expected 120 SCD rows, got {len(rows)}')
    oof=ev.read_predictions(Path(a.archived_oof))
    labels={r['review_id']:r for r in oof}
    if set(labels)!={r['review_id'] for r in rows}:raise RuntimeError('SCD/OOF review_id mismatch')

    max_diff=0.0;pred=[]
    for r in rows:
        d=abs(float(r['recomputed_view_score'])-float(r['parent_view_score']))
        max_diff=max(max_diff,d)
        if d>REPRO_TOL:raise RuntimeError(f"{r['review_id']}: parent score reproduction FAIL {d}")
        base=labels[r['review_id']]
        q=dict(base)
        q['score']=float(r['spatial_coherence'])
        pred.append(q)

    metrics=ev.metric_bundle(pred)
    boot=ev.cluster_bootstrap(pred,n_boot=N_BOOT,seed=BOOTSTRAP_SEED)
    reject_lo=boot['reject_ob_auc_ci95'][0]
    ordinal_lo=boot['ordinal_ob_concordance_ci95'][0]
    supported=reject_lo is not None and ordinal_lo is not None and reject_lo>0.5 and ordinal_lo>0.5

    result={
        'stage':'R2.5-A-SCD',
        'status':'DIAGNOSTIC_COMPLETE',
        'hypothesis':'H-SCD1_missing_spatial_coherence_signal',
        'supported':supported,
        'parent_candidate_remains_closed':True,
        'consistency':{'tolerance':REPRO_TOL,'max_abs_diff':max_diff,'pass':True},
        'metrics':metrics,
        'cluster_bootstrap':boot,
        'support_rule':{
            'reject_lower_ci_gt_0_5':reject_lo>0.5,
            'ordinal_lower_ci_gt_0_5':ordinal_lo>0.5,
        },
        'governance':{
            'candidate_promotion_allowed':False,
            'new_score_selection_allowed':False,
            'fresh_identity_confirmation_required_for_any_new_candidate':True,
            'holdout100':'SEALED',
        }
    }
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    (out/'SCD_RESULT.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({
        'H-SCD1':supported,
        'reject_ci95':boot['reject_ob_auc_ci95'],
        'ordinal_ci95':boot['ordinal_ob_concordance_ci95'],
        'candidate_promotion_allowed':False,
        'holdout100':'SEALED',
    },indent=2))

if __name__=='__main__':main()
