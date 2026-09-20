from __future__ import annotations
import argparse,csv,json,math,subprocess
from collections import defaultdict
from pathlib import Path

PINS={
'evidence/r2_4_b_fmd/CASE_SUMMARIES_UNLABELED.csv':'dfd906b0739a516b72e7b0e4400e7f889c58ec20',
'evidence/r2_4_b_fmd/PER_VIEW_SCORES.csv':'86cb8ba407d03e0910947118338e09ea162b5fcd',
'evidence/r2_7_a/po_xfeat_scores_unlabeled.csv':'ccfb907b534c30c7c391f542de4396ecd24188b1',
'evidence/r2_7_a/po_xfeat_pair_scores_unlabeled.csv':'4f6b46c61e135581dbf2368f3486733480273ce1',
}

def git_blob(path):
    return subprocess.check_output(['git','hash-object',str(path)],text=True).strip()

def verify_pins(repo):
    for rel,exp in PINS.items():
        p=repo/rel
        got=git_blob(p)
        if got!=exp:raise RuntimeError(f'blob mismatch {rel}: expected {exp}, got {got}')

def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def avg_ranks(vals):
    order=sorted(range(len(vals)),key=lambda i:vals[i])
    ranks=[0.0]*len(vals);i=0
    while i<len(order):
        j=i+1
        while j<len(order) and vals[order[j]]==vals[order[i]]:j+=1
        rank=(i+j-1)/2.0+1.0
        for k in range(i,j):ranks[order[k]]=rank
        i=j
    return ranks

def pearson(a,b):
    if len(a)!=len(b) or len(a)<2:return None
    ma=sum(a)/len(a);mb=sum(b)/len(b)
    da=[x-ma for x in a];db=[x-mb for x in b]
    den=math.sqrt(sum(x*x for x in da)*sum(y*y for y in db))
    if den==0:return None
    return sum(x*y for x,y in zip(da,db))/den

def spearman(a,b):
    return pearson(avg_ranks(a),avg_ranks(b))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo-root',required=True);ap.add_argument('--out-dir',required=True);a=ap.parse_args()
    repo=Path(a.repo_root).resolve();out=Path(a.out_dir).resolve();out.mkdir(parents=True,exist_ok=True)
    verify_pins(repo)
    dc=read_csv(repo/'evidence/r2_4_b_fmd/CASE_SUMMARIES_UNLABELED.csv')
    dp=read_csv(repo/'evidence/r2_4_b_fmd/PER_VIEW_SCORES.csv')
    xs=read_csv(repo/'evidence/r2_7_a/po_xfeat_scores_unlabeled.csv')
    xp=read_csv(repo/'evidence/r2_7_a/po_xfeat_pair_scores_unlabeled.csv')
    if len(dc)!=120 or len(dp)!=3120 or len(xs)!=120 or len(xp)!=3120:raise RuntimeError('input population mismatch')
    dino={r['review_id']:r for r in dc};xfeat={r['review_id']:r for r in xs}
    if len(dino)!=120 or len(xfeat)!=120 or set(dino)!=set(xfeat):raise RuntimeError('case alignment mismatch')
    dviews=defaultdict(list)
    for r in dp:dviews[r['review_id']].append(r)
    rows=[]
    for rid in sorted(dino):
        d=dino[rid];x=xfeat[rid]
        if d['case_id']!=x['case_id'] or d['object_id']!=x['object_id']:raise RuntimeError(f'metadata mismatch {rid}')
        vv=dviews[rid]
        if len(vv)!=26:raise RuntimeError(f'DINO view count mismatch {rid}')
        best=sorted(vv,key=lambda r:(-float(r['view_score']),r['view_id']))[0]
        if abs(float(best['view_score'])-float(d['max']))>1e-12:raise RuntimeError(f'DINO max reproduction mismatch {rid}')
        rows.append({'review_id':rid,'case_id':d['case_id'],'object_id':d['object_id'],'dino_score':float(d['max']),'dino_best_view':best['view_id'],'xfeat_score':float(x['score']),'xfeat_best_view':x['best_view']})
    fields=list(rows[0])
    with (out/'COMPLEMENTARITY_UNLABELED.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    da=[r['dino_score'] for r in rows];xa=[r['xfeat_score'] for r in rows]
    by=defaultdict(list)
    for r in rows:by[r['object_id']].append(r)
    within=[]
    for obj,rr in sorted(by.items()):
        s=spearman([r['dino_score'] for r in rr],[r['xfeat_score'] for r in rr])
        if s is not None:within.append(s)
    within_sorted=sorted(within)
    med=None if not within_sorted else (within_sorted[len(within_sorted)//2] if len(within_sorted)%2 else (within_sorted[len(within_sorted)//2-1]+within_sorted[len(within_sorted)//2])/2)
    stats={'stage':'R2.8-A','phase':'LABEL_FREE','rows':120,'objects':len(by),'pearson':pearson(da,xa),'spearman':spearman(da,xa),'within_object_spearman_defined':len(within),'within_object_spearman_mean':None if not within else sum(within)/len(within),'within_object_spearman_median':med,'best_view_exact_agreement':sum(r['dino_best_view']==r['xfeat_best_view'] for r in rows)/len(rows),'labels_accessed':False,'holdout_accessed':False,'fusion_performed':False}
    (out/'COMPLEMENTARITY_UNLABELED.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    print(json.dumps(stats,indent=2))

if __name__=='__main__':main()
