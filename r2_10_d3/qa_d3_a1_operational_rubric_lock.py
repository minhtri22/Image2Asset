from __future__ import annotations
import argparse,json,subprocess
from pathlib import Path

STAGE="R2.10-D3-A1-ZERO-FRESH-QA"
EXPECTED_R22_BLOB="effe59ec3caba763b826503d70b4a38d20607ccd"
EXPECTED_RENDERER_BLOB="0fb056cd1982769720e7a8f085e19f424858d2f5"
EXPECTED_COMPONENTS={
 "contracts/r2_10_d3_a1_r2_2_semantic_binding.json":"af456d0d3c7b04fda844c4a02d5f5300fd69c7c9",
 "docs/R2_10_D3_A1_HISTORICAL_RUBRIC_RECOVERY.md":"d7f1bd629ac17b0ce6abcf4118df28dd3091fcf8",
 "contracts/r2_10_d3_a1_operational_definitions.json":"8d537f6efaf0ac4ad970f061e4e991c0fe96d321",
 "contracts/r2_10_d3_a1_reviewer_evidence_bundle.json":"1a7b01808be8a33f026453145118404b70163a20",
 "contracts/r2_10_d3_a1_decision_rules.json":"21bb9cd06910a643675b8773811bf2dcbf699028",
 "contracts/r2_10_d3_a1_blinding_uncertainty.json":"7928a744e687c8465a3720039cce54815a8308aa",
 "docs/R2_10_D3_A1_OPERATIONAL_REVIEWER_RUBRIC.md":"7fcf162f106542777aeb7b6f89411223c26e1f13"
}
EXPECTED_LABELS={
 "accept":"safe for automatic publish as preview/generative 3D without major geometry repair",
 "borderline":"must abstain; manual review, retry, or fallback is required",
 "reject":"must not publish automatically"
}

def require(x:bool,msg:str):
    if not x: raise RuntimeError(msg)

def jread(p:Path):
    return json.loads(p.read_text(encoding="utf-8"))

def git_blob(root:Path,p:Path)->str:
    q=subprocess.run(["git","-C",str(root),"hash-object",str(p)],capture_output=True,text=True)
    require(q.returncode==0,q.stderr.strip())
    return q.stdout.strip()

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",default="")
    a=ap.parse_args()
    root=Path(__file__).resolve().parent.parent
    checks=[]
    def ck(name,fn):
        try:
            detail=fn()
            checks.append({"check":name,"status":"PASS","detail":detail})
        except Exception as e:
            checks.append({"check":name,"status":"FAIL","error":str(e)})

    r22p=root/"contracts/quality_gate_target_evaluation_v1.json"
    semp=root/"contracts/r2_10_d3_a1_r2_2_semantic_binding.json"
    recp=root/"docs/R2_10_D3_A1_HISTORICAL_RUBRIC_RECOVERY.md"
    defp=root/"contracts/r2_10_d3_a1_operational_definitions.json"
    bunp=root/"contracts/r2_10_d3_a1_reviewer_evidence_bundle.json"
    rulep=root/"contracts/r2_10_d3_a1_decision_rules.json"
    blindp=root/"contracts/r2_10_d3_a1_blinding_uncertainty.json"
    rubricp=root/"docs/R2_10_D3_A1_OPERATIONAL_REVIEWER_RUBRIC.md"
    lockp=root/"contracts/r2_10_d3_a1_operational_reviewer_rubric_lock.json"

    def exact_blobs():
        require(git_blob(root,r22p)==EXPECTED_R22_BLOB,"R2.2 blob drift")
        for rel,sha in EXPECTED_COMPONENTS.items():
            require(git_blob(root,root/rel)==sha,f"component blob drift: {rel}")
        return {"r2_2":EXPECTED_R22_BLOB,"components":EXPECTED_COMPONENTS}
    ck("exact_component_blobs",exact_blobs)

    def semantic_identity():
        r22=jread(r22p); sem=jread(semp)
        require(r22["version"]=="QG-TARGET-EVAL-v1.0","R2.2 version drift")
        require(r22["status"]=="FROZEN_PROTOCOL","R2.2 not frozen")
        require(r22["scope"]=="reconstruction-quality-conditioned-on-clean-segmentation","scope drift")
        require(r22["target"]["labels"]==EXPECTED_LABELS,"R2.2 label semantics drift")
        require(sem["governing_contract"]["git_blob_sha"]==EXPECTED_R22_BLOB,"semantic binding blob mismatch")
        require(sem["target"]["labels"]==EXPECTED_LABELS,"semantic binding label mismatch")
        require(sem["target"]["semantic_redefinition_allowed"] is False,"semantic redefinition enabled")
        require(sem["review_governance"]["fresh100_case_inspection_authorized"] is False,"fresh case inspection enabled")
        require(sem["review_governance"]["fresh_label_materialization_authorized"] is False,"label materialization enabled")
        return EXPECTED_LABELS
    ck("exact_r2_2_semantics",semantic_identity)

    def recovery_boundary():
        txt=recp.read_text(encoding="utf-8")
        require("RECOVERY_PARTIAL_SCHEMA_ONLY" in txt,"recovery adjudication missing")
        require("No fresh100 case image/render/GLB was opened" in txt,"zero-fresh recovery declaration missing")
        require("does not preserve a sufficiently explicit operational procedure" in txt,"recovery gap not explicit")
        return "RECOVERY_PARTIAL_SCHEMA_ONLY"
    ck("bounded_recovery_boundary",recovery_boundary)

    def definitions_guard():
        d=jread(defp)
        require(d["status"]=="OPERATIONAL_DEFINITIONS_FROZEN","definitions not frozen")
        for k,v in d["guards"].items():
            if k=="semantic_redefinition_allowed": require(v is False,"semantic redefinition allowed")
            else: require(v is True,f"definition guard false: {k}")
        require(d["governance"]["fresh100_case_inspection_authorized"] is False,"fresh inspection enabled")
        require(d["governance"]["label_materialization_authorized"] is False,"labels enabled")
        require("major_geometry_repair" in d["definitions"],"major geometry repair undefined")
        require("hidden_surface_uncertainty" in d["definitions"],"hidden uncertainty undefined")
        return list(d["definitions"].keys())
    ck("operational_definitions_anti_drift",definitions_guard)

    def evidence_bundle_guard():
        b=jread(bunp)
        require(b["status"]=="REVIEWER_EVIDENCE_BUNDLE_FROZEN","bundle not frozen")
        g=b["generated_asset_evidence"]
        require(g["renderer_git_blob_sha"]==EXPECTED_RENDERER_BLOB,"renderer drift")
        require(g["expected_views_per_case"]==26,"not exact26")
        require(g["camera"]=="orthographic","camera drift")
        require(b["presentation_contract"]["interactive_glb_primary_review"] is False,"interactive primary review enabled")
        require(b["target_scope_notes"]["geometry_primary"] is True,"geometry not primary")
        require(b["target_scope_notes"]["appearance_material_primary"] is False,"appearance became target")
        required={"DINO raw score","DINO rank","XFeat raw score","XFeat rank","joint score",
                  "bottleneck identity","candidate threshold","risk/coverage result",
                  "historical review label","GT mesh","GT-derived metrics","object_id","case_id"}
        require(required.issubset(set(b["forbidden_reviewer_fields"])),"forbidden reviewer fields incomplete")
        gov=b["governance"]
        require(all(gov[k] is False for k in ["fresh100_bundle_materialization_authorized","fresh100_case_inspection_authorized","label_materialization_authorized"]),"bundle prematurely authorized")
        return {"views":26,"renderer":EXPECTED_RENDERER_BLOB}
    ck("reviewer_evidence_bundle",evidence_bundle_guard)

    def decision_guard():
        r=jread(rulep)
        require(r["status"]=="THREE_STATE_DECISION_RULES_FROZEN","rules not frozen")
        require(r["accept_rule"]["label"]=="accept" and r["reject_rule"]["label"]=="reject" and r["borderline_rule"]["label"]=="borderline","label mismatch")
        require(r["precedence"]==[
          "if affirmative major-repair evidence exists -> reject",
          "else if every accept requirement is affirmatively satisfied -> accept",
          "else -> borderline"
        ],"decision precedence drift")
        require("numeric candidate-score cutoffs" in r["forbidden_logic"],"score cutoff not forbidden")
        require("GT-metric cutoffs" in r["forbidden_logic"],"GT cutoff not forbidden")
        require("object-identity-specific exceptions" in r["forbidden_logic"],"object exceptions not forbidden")
        require(r["governance"]["fresh100_case_inspection_authorized"] is False,"fresh inspection enabled")
        require(r["governance"]["label_materialization_authorized"] is False,"labels enabled")
        return r["precedence"]
    ck("three_state_decision_rules",decision_guard)

    def blindness_guard():
        b=jread(blindp)
        require(b["status"]=="BLINDNESS_UNCERTAINTY_RULES_FROZEN","blindness not frozen")
        require(b["reviewer_model"]["primary_reviewers"]==1 and b["reviewer_model"]["primary_passes"]==1,"reviewer protocol drift")
        require(b["reviewer_model"]["post_hoc_relabeling_for_candidate_performance"] is False,"posthoc relabeling enabled")
        require(b["presentation_order"]["salt"]=="R2.10-D3-A2-BLIND-ORDER-v1","order salt drift")
        require(b["presentation_order"]["score_independent"] is True and b["presentation_order"]["label_independent"] is True,"order not independent")
        require(b["uncertainty_policy"]["moderate_or_uncertain_repair_burden"]=="borderline","uncertainty not borderline")
        require(b["uncertainty_policy"]["reviewer_confidence_numeric_score"]=="FORBIDDEN","numeric reviewer confidence allowed")
        require("all 100" in b["contamination_policy"]["pass_requirement"],"exact100 blindness gate missing")
        require(all(v is False for v in b["current_authorization"].values()),"downstream authorization unexpectedly true")
        return {"salt":b["presentation_order"]["salt"],"all_auth_false":True}
    ck("blindness_uncertainty_contamination",blindness_guard)

    def reviewer_document_guard():
        txt=rubricp.read_text(encoding="utf-8")
        for phrase in [
          "safe for automatic publish as preview/generative 3D without major geometry repair",
          "Borderline is the mandatory default for unresolved utility uncertainty",
          "one primary blinded human reviewer",
          "exactly 26 canonical neutral multiview renders"
        ]:
            require(phrase in txt,f"reviewer rubric missing: {phrase}")
        for forbidden in [
          "1eecdb59755745cda65bc015028367828b03a97538e769c4dcb67b0c2cef3831",
          "cfa0db5e466bc285fb5e25b122c680a709730a5f818550548eea134248db0520",
          "0.9333333333333333",
          "DINO=92",
          "XFeat=7"
        ]:
            require(forbidden not in txt,f"aggregate candidate output leaked into rubric: {forbidden}")
        return "reviewer-facing rubric contains product rules but no known D2-E aggregate values"
    ck("reviewer_document_anti_candidate_leak",reviewer_document_guard)

    def lock_guard():
        q=jread(lockp)
        require(q["stage"]=="R2.10-D3-A1.7","lock stage mismatch")
        require(q["status"]=="RUBRIC_LOCK_FROZEN_PENDING_INDEPENDENT_ZERO_FRESH_QA","lock status mismatch")
        require(q["governing_r2_2"]["git_blob_sha"]==EXPECTED_R22_BLOB,"lock R2.2 mismatch")
        cmap={x["path"]:x["git_blob_sha"] for x in q["components"]}
        require(cmap==EXPECTED_COMPONENTS,"lock component map mismatch")
        inv=q["invariants"]
        false_keys=["utility_semantics_redefined","target_scope_redefined","candidate_score_rule_in_rubric",
                    "threshold_rule_in_rubric","risk_budget_rule_in_rubric","gt_dependent_review_rule",
                    "object_identity_specific_exception","primary_interactive_glb_review",
                    "fresh100_case_inspection_performed","fresh_label_materialization_performed",
                    "label_attachment_performed","holdout_accessed"]
        require(all(inv[k] is False for k in false_keys),"lock false invariant violated")
        true_keys=["reviewer_score_blind","borderline_is_abstention","uncertainty_defaults_to_borderline","exact26_neutral_views"]
        require(all(inv[k] is True for k in true_keys),"lock true invariant violated")
        require(all(v is False for v in q["downstream_authorization"].values()),"lock downstream auth unexpectedly true")
        require(q["aggregate_candidate_output_exposure"]["orchestration_layer_seen"] is True,"aggregate exposure not acknowledged")
        return {"components":len(cmap),"downstream_all_false":True}
    ck("immutable_rubric_lock",lock_guard)

    # Ensure this QA implementation itself cannot silently touch workstation/fresh/label data.
    # Tokens are assembled dynamically so this assertion does not self-match its own literals.
    src=Path(__file__).read_text(encoding="utf-8")
    def self_zero_fresh():
        forbidden=[
          "D"+":",
          "fresh_"+"dev100_r2_10",
          "r2_10_d2_e_"+"joint_scores.csv",
          "r2_10_d2_d_"+"dino_rank.csv",
          "r2_10_d2_d_"+"xfeat_rank.csv",
          "FROZEN_REVIEW_"+"LABELS_METRICS.csv"
        ]
        require(all(x not in src for x in forbidden),"QA source contains workstation/fresh/label data access token")
        return "repo-contract-only QA"
    ck("qa_self_zero_fresh",self_zero_fresh)

    failed=[x for x in checks if x["status"]!="PASS"]
    verdict="D3_A1_OPERATIONAL_REVIEWER_RUBRIC_LOCK_PASS" if not failed else "D3_A1_OPERATIONAL_REVIEWER_RUBRIC_LOCK_FAIL"
    report={
      "stage":STAGE,
      "status":"COMPLETE",
      "verdict":verdict,
      "checks_passed":sum(x["status"]=="PASS" for x in checks),
      "checks_failed":len(failed),
      "failed_checks":failed,
      "r2_2_git_blob_sha":EXPECTED_R22_BLOB,
      "reviewer_rubric_git_blob_sha":EXPECTED_COMPONENTS["docs/R2_10_D3_A1_OPERATIONAL_REVIEWER_RUBRIC.md"],
      "component_git_blobs":EXPECTED_COMPONENTS,
      "fresh100_case_inspection_performed":False,
      "fresh_label_materialization_performed":False,
      "label_attachment_performed":False,
      "candidate_score_read_performed":False,
      "gt_metric_read_performed":False,
      "holdout_accessed":False,
      "d3_a1_close_eligible":verdict=="D3_A1_OPERATIONAL_REVIEWER_RUBRIC_LOCK_PASS",
      "d3_a2_authorized":False
    }
    if a.out:
        Path(a.out).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0 if report["d3_a1_close_eligible"] else 3

if __name__=="__main__":
    raise SystemExit(main())
