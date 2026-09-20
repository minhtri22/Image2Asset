from __future__ import annotations
import argparse,csv,json,math,subprocess
from pathlib import Path

PARENT_BLOB='32c18d81369abd6b2d4433371b381ad4c49811ba'

def git_blob(path):return subprocess.check_output(['git','hash-object',str(path)],text=True).strip()

def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def percentile(vals,q):
    vals=sorted(float(v) for v in vals)
    x=(len(vals)-1)*q;lo=int(math.floor(x));hi=int(math.ceil(x))
    if lo==hi:return vals[lo]
    w=x-lo;return vals[lo]*(1-w)+vals[hi]*w

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo-root',required=True);ap.add_argument('--matrix',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    repo=Path(a.repo_root).resolve()
    parent=repo/'evidence/r2_8_a/R2_8_A_RESULT.json'
    if git_blob(parent)!=PARENT_BLOB:raise RuntimeError('R2.8-A parent blob mismatch')
    pobj=json.loads(parent.read_text(encoding='utf-8'))
    if pobj.get('classification')!='MULTI_TARGET_COMPLEMENTARITY':raise RuntimeError('R2.8-A parent classification mismatch')
    rows=read_csv(a.matrix)
    if len(rows)!=120:raise RuntimeError('matrix row mismatch')
    d=[float(r['dino_score']) for r in rows];x=[float(r['xfeat_score']) for r in rows]
    dq25,dq75=percentile(d,.25),percentile(d,.75);xq25,xq75=percentile(x,.25),percentile(x,.75)
    diqr=dq75-dq25;xiqr=xq75-xq25
    if diqr<=0 or xiqr<=0:raise RuntimeError('non-positive IQR')
    out={'stage':'R2.8-B','phase':'LABEL_FREE_GATE_FREEZE','rule':'choose family ordering with larger abs(pair score delta)/family IQR','dino_q25':dq25,'dino_q75':dq75,'dino_iqr':diqr,'xfeat_q25':xq25,'xfeat_q75':xq75,'xfeat_iqr':xiqr,'rows':120,'labels_accessed':False,'holdout_accessed':False,'weights_fitted':False}
    Path(a.out).write_text(json.dumps(out,indent=2),encoding='utf-8')
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
