from __future__ import annotations
import argparse,csv,json,os,subprocess,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
REPO=HERE.parent
R2B=REPO/'r2_4_b'/'scripts'
for p in (HERE,R2B):
    if str(p) not in sys.path:sys.path.insert(0,str(p))

from po_dino_lib import crop_square_rgba,DIRECTIONS
from xfeat_lib import mutual_nn_no_cutoff,safe_stats

PINNED_COMMIT='e92685f57f8318b18725c5c8c0bd28c7fe188d9a'
PINNED_WEIGHT_BLOB='9da942e9c7406b8add3746bf98d4b1840233cd92'
TOP_K=1024
DETECTION_THRESHOLD=0.05

def run_git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()

def verify_xfeat_repo(repo):
    repo=Path(repo).resolve()
    head=run_git(repo,'rev-parse','HEAD')
    blob=run_git(repo,'hash-object','weights/xfeat.pt')
    if head!=PINNED_COMMIT:
        raise RuntimeError(f'XFeat HEAD mismatch: expected {PINNED_COMMIT}, got {head}')
    if blob!=PINNED_WEIGHT_BLOB:
        raise RuntimeError(f'XFeat weights blob mismatch: expected {PINNED_WEIGHT_BLOB}, got {blob}')
    return repo,head,blob

def to_xfeat_tensor(img,torch,device):
    a=np.asarray(img.convert('RGB'),dtype=np.float32)/255.0
    x=torch.from_numpy(np.transpose(a,(2,0,1)))[None].to(device)
    return x

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--case-manifest',required=True)
    ap.add_argument('--dataset-root',required=True)
    ap.add_argument('--renders-root',required=True)
    ap.add_argument('--xfeat-repo',required=True)
    ap.add_argument('--out-dir',required=True)
    a=ap.parse_args()

    xrepo,head,blob=verify_xfeat_repo(a.xfeat_repo)
    if str(xrepo) not in sys.path:sys.path.insert(0,str(xrepo))
    import torch
    from modules.xfeat import XFeat

    device='cpu'
    model=XFeat(weights=str(xrepo/'weights'/'xfeat.pt'),top_k=TOP_K,detection_threshold=DETECTION_THRESHOLD)
    model=model.to(device)
    model.dev=torch.device(device)
    model.net=model.net.to(device).eval()

    with Path(a.case_manifest).open(encoding='utf-8-sig',newline='') as f:
        cases=list(csv.DictReader(f))
    if len(cases)!=120:
        raise RuntimeError(f'expected 120 cases, got {len(cases)}')

    pair_rows=[]
    by_case=defaultdict(list)
    for ci,r in enumerate(cases,1):
        srcp=Path(a.dataset_root)/'staged500'/'images'/f"{r['case_id']}.png"
        simg,_=crop_square_rgba(Image.open(srcp),out_size=256,grayscale=False)
        sx=to_xfeat_tensor(simg,torch,device)
        with torch.inference_mode():
            so=model.detectAndCompute(sx,top_k=TOP_K,detection_threshold=DETECTION_THRESHOLD)[0]
        sk=so['keypoints'].detach().cpu().numpy()
        sd=so['descriptors'].detach().cpu().numpy()

        for view_id,_ in DIRECTIONS:
            rp=Path(a.renders_root)/r['review_id']/f'{view_id}.png'
            rim,_=crop_square_rgba(Image.open(rp),out_size=256,grayscale=False)
            rx=to_xfeat_tensor(rim,torch,device)
            with torch.inference_mode():
                ro=model.detectAndCompute(rx,top_k=TOP_K,detection_threshold=DETECTION_THRESHOLD)[0]
            rk=ro['keypoints'].detach().cpu().numpy()
            rd=ro['descriptors'].detach().cpu().numpy()
            _,_,ms=mutual_nn_no_cutoff(sd,rd)
            st=safe_stats(ms)
            nm=int(len(ms)); ns=int(len(sk)); nr=int(len(rk))
            row={
                'review_id':r['review_id'],'case_id':r['case_id'],'object_id':r['object_id'],'view_id':view_id,
                'source_keypoints':ns,'render_keypoints':nr,'mutual_matches':nm,
                'mean_match_cosine':st['mean'],'median_match_cosine':st['median'],'q10_match_cosine':st['q10'],
                'source_match_coverage':None if ns==0 else nm/ns,
                'render_match_coverage':None if nr==0 else nm/nr,
            }
            pair_rows.append(row);by_case[r['review_id']].append(row)
        print(f"[{ci}/{len(cases)}] {r['review_id']} source_kpts={len(sk)} max_matches={max(x['mutual_matches'] for x in by_case[r['review_id']])}",flush=True)

    if len(pair_rows)!=3120:
        raise RuntimeError(f'expected 3120 pair rows, got {len(pair_rows)}')

    case_rows=[]
    unmatchable=[]
    for r in cases:
        rr=by_case[r['review_id']]
        best=max(rr,key=lambda x:(x['mutual_matches'],x['median_match_cosine'] if x['median_match_cosine'] is not None else -999))
        counts=np.array([x['mutual_matches'] for x in rr],dtype=np.float64)
        max_matches=int(np.max(counts))
        mechanically=max_matches>=8
        if not mechanically:unmatchable.append(r['review_id'])
        case_rows.append({
            'review_id':r['review_id'],'case_id':r['case_id'],'object_id':r['object_id'],
            'views_with_any_match':sum(x['mutual_matches']>0 for x in rr),
            'max_mutual_matches':max_matches,
            'median_mutual_matches':float(np.median(counts)),
            'max_source_match_coverage':max((x['source_match_coverage'] or 0.0) for x in rr),
            'max_render_match_coverage':max((x['render_match_coverage'] or 0.0) for x in rr),
            'best_match_cosine_median':max((x['median_match_cosine'] if x['median_match_cosine'] is not None else -1.0) for x in rr),
            'max_match_view':best['view_id'],
            'mechanically_matchable_ge8':mechanically,
        })

    verdict='FEASIBLE_FOR_CANDIDATE_DESIGN' if not unmatchable else 'REPRESENTATION_FEASIBILITY_FAILURE'
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    def write_csv(path,rows):
        with Path(path).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    write_csv(out/'XFEAT_PAIR_FEASIBILITY.csv',pair_rows)
    write_csv(out/'XFEAT_CASE_FEASIBILITY.csv',case_rows)
    result={
        'stage':'R2.6-XF0','status':'COMPLETE','verdict':verdict,
        'cases':120,'pairs':3120,'mechanically_matchable_cases':120-len(unmatchable),
        'unmatchable_review_ids':unmatchable,
        'mechanical_matchability_rule':'at least one of 26 views has >=8 mutual NN correspondences',
        'review_labels_accessed':False,'gt_mesh_metrics_accessed':False,'holdout_accessed':False,
        'candidate_promoted':False,
    }
    (out/'XF0_RESULT.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    prov={
        'stage':'R2.6-XF0','purpose':'label_free_representation_feasibility',
        'xfeat_repo_commit':head,'xfeat_weight_git_blob_sha1':blob,
        'top_k':TOP_K,'detection_threshold':DETECTION_THRESHOLD,'device':'cpu',
        'cases':120,'views_per_case':26,'pairs':3120,
        'review_labels_accessed':False,'gt_mesh_metrics_accessed':False,'holdout_accessed':False,
    }
    (out/'XF0_PROVENANCE.json').write_text(json.dumps(prov,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
