from __future__ import annotations
import argparse,csv,json,subprocess
from pathlib import Path

DINO_BLOB='dfd906b0739a516b72e7b0e4400e7f889c58ec20'
XFEAT_BLOB='ccfb907b534c30c7c391f542de4396ecd24188b1'

def git_blob(path):
    return subprocess.check_output(['git','hash-object',str(path)],text=True).strip()

def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo-root',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    repo=Path(a.repo_root).resolve()
    dp=repo/'evidence/r2_4_b_fmd/CASE_SUMMARIES_UNLABELED.csv'
    xp=repo/'evidence/r2_7_a/po_xfeat_scores_unlabeled.csv'
    if git_blob(dp)!=DINO_BLOB:raise RuntimeError('DINO reference blob mismatch')
    if git_blob(xp)!=XFEAT_BLOB:raise RuntimeError('XFeat reference blob mismatch')
    d=read_csv(dp);x=read_csv(xp)
    if len(d)!=120 or len(x)!=120:raise RuntimeError('reference population mismatch')
    di={r['review_id']:r for r in d};xi={r['review_id']:r for r in x}
    if set(di)!=set(xi):raise RuntimeError('reference review-id mismatch')
    for rid in di:
        if di[rid]['case_id']!=xi[rid]['case_id'] or di[rid]['object_id']!=xi[rid]['object_id']:
            raise RuntimeError(f'metadata mismatch {rid}')
    ds=sorted(float(r['max']) for r in d)
    xs=sorted(float(r['score']) for r in x)
    out={
      'stage':'R2.10-A',
      'candidate_id':'PO-DINO-XFEAT-CONJ-v1',
      'purpose':'label_free_ecdf_reference',
      'cdf_definition':'(count(ref < s) + 0.5*count(ref == s))/120',
      'dino_reference_sorted':ds,
      'xfeat_reference_sorted':xs,
      'rows':120,
      'labels_accessed':False,
      'holdout_accessed':False,
      'weights_fitted':False,
      'fresh_data_accessed':False
    }
    Path(a.out).write_text(json.dumps(out,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in out.items() if not k.endswith('_sorted')},indent=2))

if __name__=='__main__':main()
