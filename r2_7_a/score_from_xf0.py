from __future__ import annotations
import argparse,csv,hashlib,json,math
from collections import defaultdict
from pathlib import Path

EXPECTED_COMMIT='e92685f57f8318b18725c5c8c0bd28c7fe188d9a'
EXPECTED_WEIGHT_BLOB='9da942e9c7406b8add3746bf98d4b1840233cd92'
EXPECTED_TOP_K=1024
EXPECTED_THRESHOLD=0.05

def sha256_file(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()

def coverage_sym(mutual_matches,source_keypoints,render_keypoints):
    nm=int(mutual_matches);ns=int(source_keypoints);nr=int(render_keypoints)
    if nm<=0 or ns<=0 or nr<=0:return 0.0
    return float(nm)/math.sqrt(float(ns)*float(nr))

def candidate_view_score(mutual_matches,source_keypoints,render_keypoints,median_match_cosine):
    nm=int(mutual_matches)
    if nm<=0:return 0.0
    med=float(median_match_cosine)
    if not math.isfinite(med):raise ValueError('non-finite median_match_cosine')
    return coverage_sym(nm,source_keypoints,render_keypoints)*med

def expected_view_ids():
    return {f"d{x:+d}{y:+d}{z:+d}" for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if not (x==0 and y==0 and z==0)}

def validate_json_inputs(result,prov):
    required_result={'stage':'R2.6-XF0','status':'COMPLETE','verdict':'FEASIBLE_FOR_CANDIDATE_DESIGN','cases':120,'pairs':3120,'mechanically_matchable_cases':120,'review_labels_accessed':False,'gt_mesh_metrics_accessed':False,'holdout_accessed':False,'candidate_promoted':False}
    for k,v in required_result.items():
        if result.get(k)!=v:raise RuntimeError(f'XF0 result mismatch {k}: expected {v!r}, got {result.get(k)!r}')
    required_prov={'stage':'R2.6-XF0','xfeat_repo_commit':EXPECTED_COMMIT,'xfeat_weight_git_blob_sha1':EXPECTED_WEIGHT_BLOB,'top_k':EXPECTED_TOP_K,'detection_threshold':EXPECTED_THRESHOLD,'cases':120,'views_per_case':26,'pairs':3120,'review_labels_accessed':False,'gt_mesh_metrics_accessed':False,'holdout_accessed':False}
    for k,v in required_prov.items():
        if prov.get(k)!=v:raise RuntimeError(f'XF0 provenance mismatch {k}: expected {v!r}, got {prov.get(k)!r}')

def score_rows(pair_rows):
    required={'review_id','case_id','object_id','view_id','source_keypoints','render_keypoints','mutual_matches','median_match_cosine'}
    if len(pair_rows)!=3120:raise RuntimeError(f'expected 3120 pair rows, got {len(pair_rows)}')
    if not pair_rows or not required.issubset(pair_rows[0]):raise RuntimeError(f'missing pair columns: {sorted(required-set(pair_rows[0]) if pair_rows else required)}')
    views=expected_view_ids();by=defaultdict(list);seen=set();diagnostic=[]
    for row in pair_rows:
        key=(row['review_id'],row['view_id'])
        if key in seen:raise RuntimeError(f'duplicate pair row: {key}')
        seen.add(key)
        if row['view_id'] not in views:raise RuntimeError(f"unexpected view_id {row['view_id']}")
        ns=int(row['source_keypoints']);nr=int(row['render_keypoints']);nm=int(row['mutual_matches'])
        if min(ns,nr,nm)<0:raise RuntimeError(f"negative counts at {key}")
        if nm>min(ns,nr):raise RuntimeError(f"mutual_matches exceeds keypoint count at {key}")
        med_raw=row['median_match_cosine']
        if nm>0:
            if med_raw in ('',None):raise RuntimeError(f'missing median cosine at {key}')
            med=float(med_raw)
            if not math.isfinite(med) or med < -1.000001 or med > 1.000001:raise RuntimeError(f'invalid median cosine at {key}: {med}')
        else:med=0.0
        cov=coverage_sym(nm,ns,nr);vs=candidate_view_score(nm,ns,nr,med)
        q={'review_id':row['review_id'],'case_id':row['case_id'],'object_id':row['object_id'],'view_id':row['view_id'],'source_keypoints':ns,'render_keypoints':nr,'mutual_matches':nm,'median_match_cosine':med,'coverage_sym':cov,'view_score':vs}
        diagnostic.append(q);by[row['review_id']].append(q)
    if len(by)!=120:raise RuntimeError(f'expected 120 review IDs, got {len(by)}')
    out=[]
    for rid in sorted(by):
        rr=by[rid]
        if len(rr)!=26 or {x['view_id'] for x in rr}!=views:raise RuntimeError(f'{rid}: expected exact frozen 26-view set')
        if len({x['case_id'] for x in rr})!=1 or len({x['object_id'] for x in rr})!=1:raise RuntimeError(f'{rid}: inconsistent case/object metadata')
        best=sorted(rr,key=lambda x:(-x['view_score'],-x['mutual_matches'],-x['median_match_cosine'],x['view_id']))[0]
        out.append({'review_id':rid,'case_id':best['case_id'],'object_id':best['object_id'],'score':best['view_score'],'outer_fold':best['object_id'],'best_view':best['view_id']})
    return out,diagnostic

def write_csv(path,rows):
    with Path(path).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--pair-csv',required=True);ap.add_argument('--xf0-result',required=True);ap.add_argument('--xf0-provenance',required=True);ap.add_argument('--candidate-contract',required=True);ap.add_argument('--out',required=True);ap.add_argument('--pair-out',required=True)
    a=ap.parse_args()
    result=json.loads(Path(a.xf0_result).read_text(encoding='utf-8'));prov=json.loads(Path(a.xf0_provenance).read_text(encoding='utf-8'));contract=json.loads(Path(a.candidate_contract).read_text(encoding='utf-8'))
    if contract.get('candidate_id')!='PO-XFEAT-MVC-v1' or contract.get('status')!='PREREGISTERED_NOT_RUN':raise RuntimeError('candidate contract identity/status mismatch')
    validate_json_inputs(result,prov)
    with Path(a.pair_csv).open(encoding='utf-8-sig',newline='') as f:pair_rows=list(csv.DictReader(f))
    scores,diagnostic=score_rows(pair_rows);write_csv(a.out,scores);write_csv(a.pair_out,diagnostic)
    vals=[x['score'] for x in scores]
    p={'stage':'R2.7-A','candidate_id':'PO-XFEAT-MVC-v1','purpose':'candidate_scoring_label_free','score_formula':'max_26_views((mutual_matches/sqrt(source_keypoints*render_keypoints))*median_match_cosine)','xfeat_repo_commit':prov['xfeat_repo_commit'],'xfeat_weight_git_blob_sha1':prov['xfeat_weight_git_blob_sha1'],'top_k':prov['top_k'],'detection_threshold':prov['detection_threshold'],'cases':120,'views_per_case':26,'pair_rows':3120,'labels_accessed_during_scoring':False,'gt_mesh_metrics_accessed':False,'holdout_accessed':False,'other_model_features_accessed':False,'input_sha256':{'XFEAT_PAIR_FEASIBILITY.csv':sha256_file(a.pair_csv),'XF0_RESULT.json':sha256_file(a.xf0_result),'XF0_PROVENANCE.json':sha256_file(a.xf0_provenance),'candidate_contract':sha256_file(a.candidate_contract)},'score_min':min(vals),'score_max':max(vals)}
    Path(str(a.out)+'.provenance.json').write_text(json.dumps(p,indent=2),encoding='utf-8')
    print(f'PO-XFEAT SCORE PASS 120 cases / 3120 pairs: {a.out}',flush=True)

if __name__=='__main__':main()
