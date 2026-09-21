from __future__ import annotations
import json,subprocess
from pathlib import Path

STAGE="R2.10-D3-A2-SPEC-ZERO-REVIEW-QA"
EXPECTED_PROTOCOL_BLOB="9d4dbe57973cb1e3761b3c1f70c677024173d312"
EXPECTED_RUBRIC_BLOB="7fcf162f106542777aeb7b6f89411223c26e1f13"
EXPECTED_COMPONENTS={
 "contracts/r2_10_d3_a2_input_binding.json":"0cd6b9bf2eb4b7f7c1d88b783cb4b082e7d2430c",
 "contracts/r2_10_d3_a2_bundle_materialization.json":"29bdbfe539dfa650ca86caef63f50d5de2dab295",
 "r2_10_d3/materialize_d3_a2_blinded_bundle.py":"9095e9fe36afb4816832854e2a4c9c0e3a5f5d7e",
 "r2_10_d3/test_d3_a2_bundle_materialization.py":"bc2a734bc75581211c53391ebd06f4bf06ecc7db",
 "contracts/r2_10_d3_a2_label_collection.json":"f65b8c6dddd10c10fdd596e7615f9437e43f1017",
 "r2_10_d3/prepare_d3_a2_label_template.py":"f2afdb0c980bb1e416711b0cdbbe7a1abab072e7",
 "r2_10_d3/validate_d3_a2_labels.py":"16bc1b7cad3ad993cca769057e9bbe3adaec4fd7",
 "r2_10_d3/test_d3_a2_label_collection.py":"fef46b50961e5b9d5e77d6047f698e0ea79845b7",
 "contracts/r2_10_d3_a2_integrity_contamination.json":"e1fb386f815af99b001c42093e55bb103c16555f",
 "contracts/r2_10_d3_a2_reviewer_attestation_template.json":"86ee2bbcf4ddd2ec99e3439181542c89cc271bdd",
 "r2_10_d3/audit_d3_a2_bundle_integrity.py":"38f1d469acbdc9654c1ba1dbdbc865c1763ebd4a",
 "r2_10_d3/audit_d3_a2_label_integrity.py":"ff0753c60d5e97f774c24bef52d5b053f3d97378",
 "r2_10_d3/test_d3_a2_integrity_gates.py":"727333921d0fc4c379a285879049a72fd3cac8a9"
}
def req(v,m):
    if not v: raise RuntimeError(m)
def jread(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def blob(root,p):
    q=subprocess.run(["git","-C",str(root),"hash-object",str(p)],capture_output=True,text=True)
    req(q.returncode==0,q.stderr);return q.stdout.strip()
def main():
    root=Path(__file__).resolve().parent.parent
    checks=[]
    def ck(name,fn):
        try: checks.append({"check":name,"status":"PASS","detail":fn()})
        except Exception as e: checks.append({"check":name,"status":"FAIL","error":str(e)})
    lockp=root/"contracts/r2_10_d3_a2_spec_lock.json"
    protocolp=root/"docs/R2_10_D3_A2_BLINDED_REVIEW_PROTOCOL.md"
    def exact_blobs():
        req(blob(root,protocolp)==EXPECTED_PROTOCOL_BLOB,"protocol blob drift")
        for p,s in EXPECTED_COMPONENTS.items(): req(blob(root,root/p)==s,f"component drift: {p}")
        return {"protocol":EXPECTED_PROTOCOL_BLOB,"components":len(EXPECTED_COMPONENTS)}
    ck("exact_component_blobs",exact_blobs)
    def input_binding():
        x=jread(root/"contracts/r2_10_d3_a2_input_binding.json")
        req(x["status"]=="D3_A2_INPUT_BINDING_PASS","input binding not PASS")
        req(x["d3_a1"]["reviewer_rubric_git_blob_sha"]==EXPECTED_RUBRIC_BLOB,"rubric binding drift")
        req(x["source_rgba"]["workstation_manifest_sha256"]=="706f2a2edfe3207f0d93e36cdd7d20d02fa1d169eb3c9eca96d96e8657f551d7","source manifest drift")
        req(x["neutral_render_set"]["render_set_sha256"]=="07683aa9838217ca9605bc4f3b969a04990302ec0c794c2e88b6c689e72eb22e","render set drift")
        req(all(v is False for v in x["current_authorization"].values()),"input stage prematurely authorized")
        return "D3-A1/source/render identities exact"
    ck("input_binding",input_binding)
    def bundle_spec():
        x=jread(root/"contracts/r2_10_d3_a2_bundle_materialization.json")
        req(x["status"]=="BLINDED_BUNDLE_MATERIALIZATION_SPEC_FROZEN","bundle spec not frozen")
        req(x["filesystem_separation"]["roots_must_be_distinct"] is True and x["filesystem_separation"]["private_mapping_inside_reviewer_root"] is False,"filesystem blindness drift")
        req("NO source/render hashes" in x["reviewer_case_layout"]["reviewer_manifest"],"reviewer manifest hash leak guard missing")
        req(x["current_authorization"]["execution"] is False and x["current_authorization"]["fresh_case_exposure"] is False,"bundle execution prematurely authorized")
        s=(root/"r2_10_d3/materialize_d3_a2_blinded_bundle.py").read_text(encoding="utf-8")
        for forbidden in ["joint_score","dino_rank","xfeat_rank","historical review label","GT mesh"]:
            req(forbidden not in s,f"materializer references forbidden signal: {forbidden}")
        req('auth.get("authorized") is True' in s,"materializer missing authorization fail-closed guard")
        req('"source":"source.png"' in s and '"views":[f"view_' in s,"opaque reviewer manifest implementation missing")
        return "copy-only, authorization-gated, hashes private-only"
    ck("bundle_materialization_spec",bundle_spec)
    def label_spec():
        x=jread(root/"contracts/r2_10_d3_a2_label_collection.json")
        req(x["status"]=="LABEL_COLLECTION_PROTOCOL_FROZEN","label protocol not frozen")
        req(x["reviewer_input"]["primary_label_template_columns"]==["review_id","review_label"],"primary columns drift")
        req(x["reviewer_input"]["allowed_labels"]==["accept","borderline","reject"],"label set drift")
        req(x["primary_review"]["numeric_confidence_forbidden"] is True,"numeric confidence enabled")
        req(x["canonicalization"]["case_id_mapping_before_integrity_audit"] is False,"mapping before audit enabled")
        req(all(v is False for v in x["current_authorization"].values()),"label protocol prematurely authorized")
        s=(root/"r2_10_d3/validate_d3_a2_labels.py").read_text(encoding="utf-8")
        req('"canonical_labels_sha256":sha(co)' in s,"canonical CSV SHA not frozen")
        req('"case_id_mapping_joined":False' in s and '"candidate_scores_attached":False' in s,"validator attaches private/candidate data")
        return "opaque exact100 labels only"
    ck("label_collection_spec",label_spec)
    def integrity_spec():
        x=jread(root/"contracts/r2_10_d3_a2_integrity_contamination.json")
        req(x["status"]=="INTEGRITY_CONTAMINATION_GATES_FROZEN","integrity contract not frozen")
        req(x["contamination"]["exact100_rule"].startswith("any contaminated case prevents exact100"),"exact100 contamination rule drift")
        req(x["post_review_label_audit"]["mapping_join_before_pass"] is False and x["post_review_label_audit"]["discrimination_before_pass"] is False,"post-review boundary drift")
        b=(root/"r2_10_d3/audit_d3_a2_bundle_integrity.py").read_text(encoding="utf-8")
        req("EXPECTED_MANIFEST_SHA" in b and "EXPECTED_D2A_SHA" in b and "blind_key" in b,"bundle auditor not independently rebound")
        req('"human_review_authorized":False' in b,"bundle audit self-authorizes review")
        l=(root/"r2_10_d3/audit_d3_a2_label_integrity.py").read_text(encoding="utf-8")
        req('"mapping_join_authorized":False' in l and '"discrimination_evaluation_authorized":False' in l,"label audit self-authorizes downstream")
        req("canonical_labels_sha256" in l and "private mapping changed after bundle audit" in l,"label audit binding incomplete")
        return "pre-review and post-review independent gates frozen"
    ck("integrity_contamination_gates",integrity_spec)
    def protocol_boundary():
        t=protocolp.read_text(encoding="utf-8")
        for q in ["SPECIFICATION FROZEN / EXECUTION UNAUTHORIZED / QA PENDING",
                  "bundle_materialization_authorized=true",
                  "human_review_authorized=false",
                  "D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS",
                  "D3_A2_OPAQUE_LABEL_INTEGRITY_AUDIT_PASS",
                  "no Hxxx→case_id join"]:
            req(q in t,f"protocol missing boundary: {q}")
        return "phased authorization boundary present"
    ck("protocol_boundary",protocol_boundary)
    def lock_guard():
        x=jread(lockp)
        req(x["status"]=="D3_A2_SPEC_LOCK_FROZEN_PENDING_ZERO_REVIEW_QA","lock status drift")
        req(x["protocol"]["git_blob_sha"]==EXPECTED_PROTOCOL_BLOB,"protocol binding mismatch")
        req(x["components"]==EXPECTED_COMPONENTS,"component map drift")
        req(all(v is False for v in x["authorization_state"].values()),"spec lock authorization unexpectedly true")
        inv=x["invariants"]
        for k in ["exact100","exact26","copy_only","primary_labels_opaque","case_specific_contamination_disqualifying","no_silent_substitution"]:
            req(inv[k] is True,f"required invariant false: {k}")
        for k in ["rerendering","score_access","reviewer_case_mapping_exposed","reviewer_canonical_hashes_exposed","reviewer_network_content","numeric_confidence","mapping_join_before_label_integrity_pass","discrimination_before_label_integrity_pass","threshold_selection","risk_evaluation","holdout_access"]:
            req(inv[k] is False,f"forbidden invariant true: {k}")
        return "immutable spec lock exact; all auth false"
    ck("immutable_spec_lock",lock_guard)
    def zero_review_surface():
        forbidden_paths=[
          "r2_10_d3_a2_bundle_result.json","d3_a2_labels_canonical.csv",
          "d3_a2_label_collection_result.json","d3_a2_bundle_integrity_audit.json",
          "d3_a2_label_integrity_audit.json"
        ]
        present=[p for p in forbidden_paths if (root/p).exists()]
        req(not present,f"execution artifact unexpectedly present in repo checkout: {present}")
        return "no D3-A2 execution result artifact in checkout"
    ck("zero_review_execution_surface",zero_review_surface)
    failed=[x for x in checks if x["status"]!="PASS"]
    verdict="D3_A2_SPEC_ZERO_REVIEW_QA_PASS" if not failed else "D3_A2_SPEC_ZERO_REVIEW_QA_FAIL"
    report={"stage":STAGE,"status":"COMPLETE","verdict":verdict,"checks_passed":sum(x["status"]=="PASS" for x in checks),
            "checks_failed":len(failed),"failed_checks":failed,"protocol_git_blob_sha":EXPECTED_PROTOCOL_BLOB,
            "component_git_blobs":EXPECTED_COMPONENTS,"fresh_case_opened":False,"reviewer_bundle_materialized":False,
            "human_review_performed":False,"labels_created":False,"candidate_scores_read":False,"holdout_accessed":False,
            "d3_a2_spec_close_eligible":verdict=="D3_A2_SPEC_ZERO_REVIEW_QA_PASS",
            "execution_authorized":False}
    print(json.dumps(report,indent=2))
    return 0 if report["d3_a2_spec_close_eligible"] else 3
if __name__=="__main__": raise SystemExit(main())
