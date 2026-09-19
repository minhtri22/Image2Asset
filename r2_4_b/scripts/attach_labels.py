from __future__ import annotations
import argparse,csv

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--scores',required=True);ap.add_argument('--frozen-table',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    scores=list(csv.DictReader(open(a.scores,encoding='utf-8-sig')))
    frozen={r['review_id']:r for r in csv.DictReader(open(a.frozen_table,encoding='utf-8-sig'))}
    out=[]
    for s in scores:
        f=frozen.get(s['review_id'])
        if f is None:raise SystemExit(f"missing label for {s['review_id']}")
        if f.get('split')=='holdout':raise SystemExit('HOLDOUT CONTAMINATION')
        q=dict(s);q['review_label']=f['review_label'];out.append(q)
    fields=['review_id','case_id','object_id','review_label','score','outer_fold','best_view']
    with open(a.out,'w',newline='',encoding='utf-8-sig') as h:
        w=csv.DictWriter(h,fieldnames=fields);w.writeheader();w.writerows(out)
    print(f'LABEL ATTACH PASS {len(out)}')
if __name__=='__main__':main()
