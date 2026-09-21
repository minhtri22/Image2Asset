from __future__ import annotations
import argparse,csv,hashlib,json
from pathlib import Path
ALLOWED={"accept","borderline","reject"};EXPECTED=[f"H{i:03d}" for i in range(1,101)]
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def req(v,m):
    if not v:raise RuntimeError(m)
def label_digest(rows):return hashlib.sha256("".join(f"{a}\0{b}\n" for a,b in rows).encode()).hexdigest()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--labels",required=True);ap.add_argument("--label-result",required=True);ap.add_argument("--bundle-audit",required=True)
    ap.add_argument("--private-mapping",required=True);ap.add_argument("--attestation",required=True);ap.add_argument("--out",required=True);a=ap.parse_args()
    with Path(a.labels).open("r",encoding="utf-8",newline="") as f:
        r=csv.DictReader(f);req(r.fieldnames==["review_id","review_label"],"label columns drift");rows=[(x["review_id"],x["review_label"]) for x in r]
    req(len(rows)==100 and [x[0] for x in rows]==EXPECTED,"exact100/order mismatch");req(all(x[1] in ALLOWED for x in rows),"invalid label")
    lr=json.loads(Path(a.label_result).read_text(encoding="utf-8"));req(lr.get("verdict")=="D3_A2_OPAQUE_LABEL_COLLECTION_COMPLETE","label result not complete")
    d=label_digest(rows);req(lr.get("label_set_sha256")==d,"label-set digest mismatch")
    req(lr.get("canonical_labels_sha256")==sha(a.labels),"canonical label CSV SHA mismatch")
    req(lr.get("case_id_mapping_joined") is False and lr.get("candidate_scores_attached") is False,"label result attached private/candidate data")
    ba=json.loads(Path(a.bundle_audit).read_text(encoding="utf-8"));req(ba.get("verdict")=="D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS","bundle audit not PASS")
    req(ba.get("private_mapping_sha256")==sha(a.private_mapping),"private mapping changed after bundle audit")
    at=json.loads(Path(a.attestation).read_text(encoding="utf-8"))
    req(at.get("stage")=="R2.10-D3-A2-REVIEWER-ATTESTATION","attestation stage mismatch")
    req(at.get("rubric_git_blob_sha")=="7fcf162f106542777aeb7b6f89411223c26e1f13","rubric attestation mismatch")
    req(at.get("bundle_integrity_report_sha256")==sha(a.bundle_audit),"bundle audit attestation mismatch")
    for k in ["completed_primary_pass","aggregate_d2e_outputs_previously_known"]:req(at.get(k) is True,f"attestation true field missing: {k}")
    for k in ["case_specific_candidate_score_or_rank_seen","private_mapping_accessed","gt_or_historical_label_seen","post_hoc_relabeling_for_candidate_performance"]:
        req(at.get(k) is False,f"case-specific contamination attested: {k}")
    report={"stage":"R2.10-D3-A2-LABEL-INTEGRITY-AUDIT","status":"COMPLETE","verdict":"D3_A2_OPAQUE_LABEL_INTEGRITY_AUDIT_PASS",
            "row_count":100,"label_set_sha256":d,"canonical_labels_sha256":sha(a.labels),"private_mapping_sha256":sha(a.private_mapping),
            "reviewer_attestation_sha256":sha(a.attestation),"case_specific_contamination":False,
            "mapping_join_authorized":False,"candidate_score_attachment_authorized":False,"discrimination_evaluation_authorized":False}
    Path(a.out).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
