from __future__ import annotations
import argparse,csv,json
from pathlib import Path
import numpy as np
from r2_1_b_lib import *

def read(p):return list(csv.DictReader(open(p,encoding="utf-8-sig")))
def vec(r,fs):return [float(r[x]) for x in fs]

def eval_model(train,val,fs,name):
    X=np.array([vec(r,fs) for r in train]);y=np.array([1 if r["review_label"]=="accept" else 0 for r in train])
    Xv=np.array([vec(r,fs) for r in val]);yv=np.array([1 if r["review_label"]=="accept" else 0 for r in val])
    m=fit_logistic(X,y);pt=predict(m,X);pv=predict(m,Xv)
    t,cm=choose_threshold(y,pt);vm=cls_metrics(yv,(pv>=t).astype(int))
    return {"name":name,"features":fs,"threshold_from_calibration":t,
            "calibration_auc":auc(y,pt),"validation_auc":auc(yv,pv),
            "calibration_balanced_accuracy":cm["balanced_accuracy"],
            "validation_balanced_accuracy":vm["balanced_accuracy"],
            "validation_reject_recall":vm["reject_recall"],
            "validation_reject_precision":vm["reject_precision"],
            "validation_confusion":{k:vm[k] for k in ("TP","TN","FP","FN")}}

def looo(rows,fs):
    ys=[];ps=[]
    for obj in sorted(set(r["object_id"] for r in rows)):
        tr=[r for r in rows if r["object_id"]!=obj];te=[r for r in rows if r["object_id"]==obj]
        y=np.array([1 if r["review_label"]=="accept" else 0 for r in tr])
        if len(set(y))<2:continue
        m=fit_logistic(np.array([vec(r,fs) for r in tr]),y)
        ps.extend(predict(m,np.array([vec(r,fs) for r in te])).tolist())
        ys.extend([1 if r["review_label"]=="accept" else 0 for r in te])
    return auc(np.array(ys),np.array(ps))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--frozen-table",required=True)
    ap.add_argument("--features",required=True)
    ap.add_argument("--out-dir",required=True)
    a=ap.parse_args()
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    rows=read(a.frozen_table);ff={r["review_id"]:r for r in read(a.features)}
    merged=[]
    for r in rows:
        if r["review_id"] not in ff:raise SystemExit(f"missing feature row {r['review_id']}")
        q=dict(r);q.update(ff[r["review_id"]]);merged.append(q)
    if any(r["split"]=="holdout" for r in merged):raise SystemExit("HOLDOUT CONTAMINATION")
    binary=[r for r in merged if r["review_label"] in ("accept","reject")]
    cal=[r for r in binary if r["split"]=="calibration"];val=[r for r in binary if r["split"]=="validation"]
    models=[
        eval_model(cal,val,BASE_FEATURES,"M0_baseline_3d"),
        eval_model(cal,val,PART_FEATURES,"M1b_part_topology"),
        eval_model(cal,val,BASE_FEATURES+PART_FEATURES,"M2b_combined"),
    ]
    for m in models:m["calibration_looo_auc"]=looo(cal,m["features"])
    m0,m1,m2=models

    inc={
        "validation_auc":m2["validation_auc"]-m0["validation_auc"],
        "calibration_looo_auc":m2["calibration_looo_auc"]-m0["calibration_looo_auc"],
        "validation_balanced_accuracy":m2["validation_balanced_accuracy"]-m0["validation_balanced_accuracy"],
        "validation_reject_recall":m2["validation_reject_recall"]-m0["validation_reject_recall"],
    }
    pass_gate=(inc["validation_auc"]>=0.03 and inc["calibration_looo_auc"]>=0.02
               and (inc["validation_balanced_accuracy"]>=0.03 or inc["validation_reject_recall"]>=0.10)
               and m1["validation_auc"]>=0.60)
    fail_gate=(inc["validation_auc"]<=0.01 and inc["calibration_looo_auc"]<=0.01 and m1["validation_auc"]<0.60)
    status="PASS_PROMOTE" if pass_gate else ("FAIL_PART_TOPOLOGY" if fail_gate else "INCONCLUSIVE")
    decision=("promote part-topology feature group to quality-gate candidate" if status=="PASS_PROMOTE"
              else "reject part-topology group for current gate; stop and review quality-gate strategy" if status=="FAIL_PART_TOPOLOGY"
              else "do not promote; stop for explicit review before any further feature family")

    fields=["name","calibration_auc","calibration_looo_auc","validation_auc","calibration_balanced_accuracy",
            "validation_balanced_accuracy","validation_reject_recall","validation_reject_precision","threshold_from_calibration"]
    with open(out/"model_comparison.csv","w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for m in models:w.writerow({k:m[k] for k in fields})

    dirs={f:-1 for f in PART_FEATURES}
    ycal=np.array([1 if r["review_label"]=="accept" else 0 for r in cal])
    yval=np.array([1 if r["review_label"]=="accept" else 0 for r in val])
    ur=[]
    for feat,d in dirs.items():
        ur.append({"feature":feat,
                   "calibration_auc_expected_direction":auc(ycal,np.array([float(r[feat])*d for r in cal])),
                   "validation_auc_expected_direction":auc(yval,np.array([float(r[feat])*d for r in val]))})
    with open(out/"univariate_diagnostics.csv","w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(ur[0]));w.writeheader();w.writerows(ur)

    verdict={
        "stage":"R2.1-B",
        "objective":"test whether local visible part/topology preservation adds utility-predictive value beyond global 3D metrics",
        "status":status,
        "scope":{"reviewed_cases":len(merged),"binary_cases":len(binary),"calibration_binary":len(cal),
                 "validation_binary":len(val),"excluded_borderline":len(merged)-len(binary),"holdout_used":False},
        "models":models,
        "incremental_M2b_minus_M0":inc,
        "predeclared_gate":{
            "pass":"val AUC +>=0.03; calibration LOOO +>=0.02; and val balanced accuracy +>=0.03 or reject recall +>=0.10; M1b val AUC>=0.60",
            "fail":"val AUC uplift <=0.01; calibration LOOO uplift <=0.01; M1b val AUC<0.60",
            "otherwise":"INCONCLUSIVE",
        },
        "decision":decision,
    }
    (out/"R2_1_B_VERDICT.json").write_text(json.dumps(verdict,indent=2),encoding="utf-8")
    md=f"""# R2.1-B Analysis

## Result
**{status}**

```text
M0 validation AUC          {m0['validation_auc']:.4f}
M1b validation AUC         {m1['validation_auc']:.4f}
M2b validation AUC         {m2['validation_auc']:.4f}

M0 calibration LOOO        {m0['calibration_looo_auc']:.4f}
M2b calibration LOOO       {m2['calibration_looo_auc']:.4f}

M2b-M0 validation AUC      {inc['validation_auc']:+.4f}
M2b-M0 calibration LOOO    {inc['calibration_looo_auc']:+.4f}
M2b-M0 val bal-accuracy    {inc['validation_balanced_accuracy']:+.4f}
M2b-M0 reject recall       {inc['validation_reject_recall']:+.4f}
```

## Decision
{decision}.

R2.1-B changed only the measurement feature family and reused the exact best-view direction frozen by R2.1-A.d.
No reconstruction, labels, split, or holdout was changed.
"""
    (out/"R2_1_B_ANALYSIS.md").write_text(md,encoding="utf-8")
    la=f"""## R2.1-B — Visible part-topology adequacy

Status: **{status}**

Changed variable: local visible part/topology measurement only.
Best projection direction: frozen from R2.1-A.d.
Holdout used: NO.

M0 validation AUC: {m0['validation_auc']:.4f}
M1b validation AUC: {m1['validation_auc']:.4f}
M2b validation AUC: {m2['validation_auc']:.4f}
M2b-M0 validation AUC: {inc['validation_auc']:+.4f}
M2b-M0 calibration LOOO: {inc['calibration_looo_auc']:+.4f}

Decision: {decision}.
"""
    (out/"lineage_append_r2_1_b.md").write_text(la,encoding="utf-8")
    print(json.dumps({"status":status,"M0_val_auc":m0["validation_auc"],"M1b_val_auc":m1["validation_auc"],
                      "M2b_val_auc":m2["validation_auc"],"incremental":inc},indent=2))
if __name__=="__main__":main()
