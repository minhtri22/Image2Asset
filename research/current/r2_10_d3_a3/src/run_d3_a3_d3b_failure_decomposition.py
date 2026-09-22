from __future__ import annotations
import argparse, csv, hashlib, json, math
from collections import Counter, defaultdict
from pathlib import Path

STAGE="R2.10-D3-A3-D3B-FAILURE-DECOMPOSITION"
PASS_VERDICT="D3_A3_D3B_FAILURE_DECOMPOSITION_COMPLETE"
EXPECTED_D3B_RESULT_SHA="f4a312364302d39313f33555777e5c780e79df219b53cc8bcd73038bcc69003d"
EXPECTED_SCORE_CSV_SHA="0dd7921e81b3a93e0e1da622814f5061850a1a696855405c0824f2c07b20f265"
EXPECTED_MAPPING_SHA="b30c53d62c721e5bc5a8a657409b427a2341c1e28982bac29efc04dcf8dc9e9a"
EXPECTED_LABELSET_SHA="0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e"
LABEL_UTILITY={"reject":0,"borderline":1,"accept":2}
SCORE_FIELDS=["dino_rank","xfeat_rank","joint_score"]

def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read_json(p:Path):
    return json.loads(p.read_text(encoding="utf-8"))

def load_csv(p:Path):
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def require(v:bool,msg:str):
    if not v: raise RuntimeError(msg)

def labels_digest(rows:list[dict])->str:
    return hashlib.sha256("".join(f"{r['review_id']}\0{r['review_label']}\n" for r in rows).encode()).hexdigest()

def quantile(vals:list[float],q:float):
    if not vals:return None
    s=sorted(vals); x=(len(s)-1)*q; lo=math.floor(x); hi=math.ceil(x)
    if lo==hi:return s[lo]
    return s[lo]*(hi-x)+s[hi]*(x-lo)

def summarize(vals:list[float])->dict:
    return {"n":len(vals),"min":min(vals) if vals else None,"q25":quantile(vals,.25),
            "median":quantile(vals,.5),"q75":quantile(vals,.75),"max":max(vals) if vals else None}

def concordance(rows:list[dict],score_field:str,pair_mode:str="all",reverse:bool=False)->dict:
    conc=disc=ties=eligible=0
    for i in range(len(rows)):
        for j in range(i+1,len(rows)):
            a,b=rows[i],rows[j]
            if a["utility"]==b["utility"]: continue
            same=a["object_id"]==b["object_id"]
            if pair_mode=="same_object" and not same: continue
            if pair_mode=="cross_object" and same: continue
            sa=float(a[score_field]); sb=float(b[score_field])
            if reverse: sa=-sa; sb=-sb
            eligible+=1
            dy=a["utility"]-b["utility"]; ds=sa-sb
            if ds==0: ties+=1
            elif dy*ds>0: conc+=1
            else: disc+=1
    return {"value":(conc+0.5*ties)/eligible if eligible else None,
            "eligible_pairs":eligible,"concordant":conc,"discordant":disc,"score_ties":ties}

def binary_auc(rows:list[dict],score_field:str,positive_fn,reverse=False)->dict:
    pos=[float(r[score_field]) for r in rows if positive_fn(r)]
    neg=[float(r[score_field]) for r in rows if not positive_fn(r)]
    if reverse: pos=[-x for x in pos]; neg=[-x for x in neg]
    wins=ties=0
    for p in pos:
        for n in neg:
            if p>n:wins+=1
            elif p==n:ties+=1
    denom=len(pos)*len(neg)
    return {"value":(wins+0.5*ties)/denom if denom else None,"positive":len(pos),"negative":len(neg),"pair_ties":ties}

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--d3b-result",default=r"D:\I2A\r2_10_d3_a3_d3b\d3_b_discrimination_result.json")
    ap.add_argument("--score-csv",default=r"D:\I2A\r2_10_d3_a3_d3b\d3_a3_candidate_joint_scores.csv")
    ap.add_argument("--private-mapping",default=r"D:\I2A\r2_10_d3_a3_review_package\private\private_mapping.json")
    ap.add_argument("--labels",default=r"evidence\r2_10\d3\a3\d3_a3_primary_review_labels.csv")
    ap.add_argument("--out",default=r"D:\I2A\r2_10_d3_a3_d3b\d3_b_failure_decomposition.json")
    a=ap.parse_args()

    resultp=Path(a.d3b_result); scorep=Path(a.score_csv); mappingp=Path(a.private_mapping); labelsp=Path(a.labels); outp=Path(a.out)
    require(resultp.is_file() and sha256_file(resultp)==EXPECTED_D3B_RESULT_SHA,"D3-B result SHA mismatch")
    require(scorep.is_file() and sha256_file(scorep)==EXPECTED_SCORE_CSV_SHA,"candidate score CSV SHA mismatch")
    require(mappingp.is_file() and sha256_file(mappingp)==EXPECTED_MAPPING_SHA,"private mapping SHA mismatch")

    d3b=read_json(resultp)
    require(d3b.get("classification")=="DISCRIMINATION_NOT_SUPPORTED","D3-B classification mismatch")
    require(d3b.get("threshold_selection_performed") is False and d3b.get("holdout100")=="SEALED","downstream boundary mismatch")

    labels=load_csv(labelsp)
    require(len(labels)==100 and [r["review_id"] for r in labels]==[f"R{i:03d}" for i in range(1,101)],"label IDs/order mismatch")
    require(labels_digest(labels)==EXPECTED_LABELSET_SHA,"label-set digest mismatch")
    label_by={r["review_id"]:r["review_label"] for r in labels}

    mapping=read_json(mappingp).get("mapping",[])
    require(len(mapping)==100,"mapping row count mismatch")
    score_rows=load_csv(scorep)
    require(len(score_rows)==100,"score row count mismatch")
    score_by={r["case_id"]:r for r in score_rows}
    require(len(score_by)==100,"duplicate score case IDs")

    rows=[]
    for m in mapping:
        rid=m["review_id"]; cid=m["case_id"]
        require(rid in label_by and cid in score_by,f"join mismatch: {rid}/{cid}")
        s=score_by[cid]; lab=label_by[rid]
        rows.append({
          "review_id":rid,"case_id":cid,"object_id":s["object_id"],"review_label":lab,"utility":LABEL_UTILITY[lab],
          "dino_rank":float(s["dino_rank"]),"xfeat_rank":float(s["xfeat_rank"]),
          "joint_score":float(s["joint_score"]),"bottleneck":s["bottleneck"]
        })
    require(len(rows)==100,"joined row count mismatch")

    components={}
    for sf in SCORE_FIELDS:
        components[sf]={
          "all_pairs":concordance(rows,sf),
          "same_object_pairs":concordance(rows,sf,"same_object"),
          "cross_object_pairs":concordance(rows,sf,"cross_object"),
          "reverse_orientation_diagnostic":concordance(rows,sf,reverse=True),
          "auc_accept_vs_rest":binary_auc(rows,sf,lambda r:r["review_label"]=="accept"),
          "auc_nonreject_vs_reject":binary_auc(rows,sf,lambda r:r["review_label"]!="reject"),
          "by_label":{lab:summarize([r[sf] for r in rows if r["review_label"]==lab]) for lab in ("reject","borderline","accept")}
        }

    by_object={}
    for obj in sorted({r["object_id"] for r in rows}):
        rr=[r for r in rows if r["object_id"]==obj]
        by_object[obj]={
          "n":len(rr),"label_counts":dict(Counter(r["review_label"] for r in rr)),
          "joint_concordance_within_object":concordance(rr,"joint_score"),
          "scores":{sf:summarize([r[sf] for r in rr]) for sf in SCORE_FIELDS}
        }

    bottleneck_by_label={}
    for lab in ("reject","borderline","accept"):
        bottleneck_by_label[lab]=dict(Counter(r["bottleneck"] for r in rows if r["review_label"]==lab))

    pair_discord=Counter()
    for i in range(len(rows)):
        for j in range(i+1,len(rows)):
            a,b=rows[i],rows[j]
            if a["utility"]==b["utility"]: continue
            dy=a["utility"]-b["utility"]; ds=a["joint_score"]-b["joint_score"]
            if ds!=0 and dy*ds<0:
                key=" | ".join(sorted([a["object_id"],b["object_id"]]))
                pair_discord[key]+=1

    result={
      "stage":STAGE,"status":"COMPLETE","verdict":PASS_VERDICT,
      "basis":{"d3b_result_sha256":EXPECTED_D3B_RESULT_SHA,"candidate_score_csv_sha256":EXPECTED_SCORE_CSV_SHA,
               "private_mapping_sha256":EXPECTED_MAPPING_SHA,"label_set_sha256":EXPECTED_LABELSET_SHA},
      "classification_scope":"EXPLORATORY_FAILURE_DECOMPOSITION_ONLY",
      "confirmatory_candidate_status":"CLOSED_DISCRIMINATION_NOT_SUPPORTED",
      "components":components,
      "bottleneck_by_label":bottleneck_by_label,
      "per_object":by_object,
      "top_joint_discordant_object_pairs":[{"object_pair":k,"discordant_pairs":v} for k,v in pair_discord.most_common(15)],
      "diagnostic_flags":{
        "joint_below_chance":components["joint_score"]["all_pairs"]["value"]<0.5,
        "joint_reverse_above_chance":components["joint_score"]["reverse_orientation_diagnostic"]["value"]>0.5,
        "dino_below_chance":components["dino_rank"]["all_pairs"]["value"]<0.5,
        "xfeat_below_chance":components["xfeat_rank"]["all_pairs"]["value"]<0.5
      },
      "forbidden_interpretation":"Reverse-orientation and component diagnostics are exploratory only; they do not authorize score flipping, alternate fusion, threshold selection, or same-cohort candidate rescue.",
      "candidate_tuning_performed":False,"alternate_fusion_searched":False,"threshold_selection_performed":False,
      "risk_budget_evaluation_performed":False,"holdout_accessed":False,"holdout100":"SEALED"
    }
    outp.parent.mkdir(parents=True,exist_ok=True)
    outp.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({
      "stage":STAGE,"verdict":PASS_VERDICT,
      "joint_concordance":components["joint_score"]["all_pairs"]["value"],
      "dino_concordance":components["dino_rank"]["all_pairs"]["value"],
      "xfeat_concordance":components["xfeat_rank"]["all_pairs"]["value"],
      "same_object_joint":components["joint_score"]["same_object_pairs"]["value"],
      "cross_object_joint":components["joint_score"]["cross_object_pairs"]["value"],
      "reverse_joint_diagnostic":components["joint_score"]["reverse_orientation_diagnostic"]["value"],
      "result":str(outp),"result_sha256":sha256_file(outp),"holdout100":"SEALED"
    },indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
