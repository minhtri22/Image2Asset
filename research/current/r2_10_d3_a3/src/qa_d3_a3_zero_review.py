from __future__ import annotations
import argparse,ast,hashlib,json,subprocess
from pathlib import Path

def _repo_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / ".git").exists():
            return p
    raise RuntimeError("cannot locate repository root")

ROOT=_repo_root(Path(__file__).resolve())
LOCK=ROOT/"governance"/"contracts"/"r2_10_d3_a3_spec_lock.json"

EXPECTED_IDS=[
"051_large_clamp","052_extra_large_clamp","054_softball","055_baseball",
"056_tennis_ball","057_racquetball","058_golf_ball","059_chain",
"061_foam_brick","062_dice"
]
EXPECTED_VIEWS=["v00","v02","v04","v06","v08","v10","v12","v14","v16","v18"]
SPENT={
"022_windex_bottle","030_fork","031_spoon","032_knife","033_spatula",
"038_padlock","040_large_marker","042_adjustable_wrench","043_phillips_screwdriver","044_flat_screwdriver"
}

def load_json(rel):
    return json.loads((ROOT/rel).read_text(encoding="utf-8"))

def blob_sha(rel):
    return subprocess.check_output(["git","hash-object",str(ROOT/rel)],text=True).strip()

def literal_assignment(path,name):
    tree=ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id==name:
                    return ast.literal_eval(node.value)
    raise RuntimeError(f"missing literal assignment {name} in {path}")

def case_digest(ids,views):
    payload="".join(f"{obj}__{view}\n" for obj in ids for view in views).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",default=None)
    a=ap.parse_args()

    lock=json.loads(LOCK.read_text(encoding="utf-8"))
    modality=load_json("governance/contracts/r2_10_d3_a3_reviewer_modality.json")
    presentation=load_json("governance/contracts/r2_10_d3_a3_presentation.json")
    cohort=load_json("governance/contracts/r2_10_d3_a3_fresh_cohort_lock.json")
    contamination=load_json("governance/contracts/r2_10_d3_a3_contamination.json")
    availability=load_json("evidence/r2_10_d3_a3_availability_audit_result.json")
    availability_auth=load_json("governance/contracts/r2_10_d3_a3_availability_authorization.json")
    acquire_path=ROOT/"research"/"current"/"r2_10_d3_a3"/"src"/"acquire_d3_a3_fresh_sources.py"
    acquire_src=acquire_path.read_text(encoding="utf-8")
    acquire_objects=literal_assignment(acquire_path,"OBJECTS")
    acquire_expected=literal_assignment(acquire_path,"EXPECTED")
    acquire_views=literal_assignment(acquire_path,"VIEWS")

    checks=[]

    def check(name,ok,detail):
        checks.append({"name":name,"pass":bool(ok),"detail":detail})

    exact_blobs=True
    blob_details={}
    for key,comp in lock["components"].items():
        actual=blob_sha(comp["path"])
        good=actual==comp["git_blob_sha"]
        exact_blobs=exact_blobs and good
        blob_details[key]={"expected":comp["git_blob_sha"],"actual":actual,"pass":good}
    check("component_git_blobs_exact",exact_blobs,blob_details)

    check(
      "reviewer_modality_exact",
      modality.get("status")=="REVIEWER_MODALITY_FROZEN"
      and modality.get("primary_reviewer",{}).get("modality")=="assistant_visual_reviewer"
      and modality.get("primary_reviewer",{}).get("model_identity")=="GPT-5.6 Sol"
      and modality.get("primary_reviewer",{}).get("reviewers")==1
      and modality.get("primary_reviewer",{}).get("passes")==1
      and modality.get("primary_reviewer",{}).get("replacement_after_outcome") is False,
      modality.get("primary_reviewer")
    )

    check(
      "assistant_label_semantics_not_human_claim",
      modality.get("interpretation",{}).get("label_class")=="assistant-rubric utility labels"
      and modality.get("interpretation",{}).get("human_utility_claim_authorized") is False,
      modality.get("interpretation")
    )

    pres=presentation.get("presentation",{})
    forbidden=set(presentation.get("forbidden",[]))
    check(
      "presentation_evidence_semantics_locked",
      presentation.get("status")=="PRESENTATION_SEMANTICS_FROZEN"
      and presentation.get("evidence_semantics_unchanged") is True
      and pres.get("original_frame_always_visible") is True
      and pres.get("deterministic_zoom_allowed") is True
      and "rerendering" in forbidden
      and "interactive GLB rotation" in forbidden
      and "case-specific enhancement" in forbidden,
      {"presentation":pres,"forbidden":sorted(forbidden)}
    )

    check(
      "availability_pass_and_selection_exact",
      availability.get("verdict")=="D3_A3_FRESH_COHORT_AVAILABILITY_PASS"
      and availability.get("reachable_with_positive_size")==12
      and availability.get("selected_first10_canonical")==EXPECTED_IDS,
      {"verdict":availability.get("verdict"),"selected":availability.get("selected_first10_canonical")}
    )

    no_science=all(availability.get(k) is False for k in [
      "archive_download_performed","extraction_performed","image_inspection_performed",
      "reconstruction_performed","scoring_performed","review_labels_accessed",
      "private_mapping_accessed","holdout_accessed"
    ])
    check("availability_probe_was_zero_science",no_science,{k:availability.get(k) for k in [
      "archive_download_performed","extraction_performed","image_inspection_performed",
      "reconstruction_performed","scoring_performed","review_labels_accessed",
      "private_mapping_accessed","holdout_accessed"
    ]})

    check(
      "exact_fresh_identity_set",
      cohort.get("identities")==EXPECTED_IDS and len(set(cohort.get("identities",[])))==10
      and SPENT.isdisjoint(set(cohort.get("identities",[]))),
      cohort.get("identities")
    )

    frozen_views=[v["view_id"] for v in cohort.get("views",[])]
    digest=case_digest(EXPECTED_IDS,EXPECTED_VIEWS)
    check(
      "exact100_ordered_case_set_digest",
      cohort.get("case_count")==100 and cohort.get("views_per_identity")==10
      and frozen_views==EXPECTED_VIEWS
      and cohort.get("ordered_case_id_sha256")==digest
      and digest=="03cb37fd9319aa68a7406a6ce592d164d5d79d6c3b932481fe8b04eee991f5ac",
      {"views":frozen_views,"computed_digest":digest}
    )

    check(
      "source_hash_binding_required_before_review",
      cohort.get("source_file_hash_binding",{}).get("status")=="PENDING_SELECTIVE_ACQUISITION"
      and cohort.get("source_file_hash_binding",{}).get("required_before_primary_review") is True
      and cohort.get("source_file_hash_binding",{}).get("source_manifest_sha256") is None,
      cohort.get("source_file_hash_binding")
    )

    check(
      "contamination_gate_bound_to_same_case_set",
      contamination.get("exact_cohort_binding",{}).get("identities")==EXPECTED_IDS
      and contamination.get("exact_cohort_binding",{}).get("ordered_case_id_sha256")==digest
      and contamination.get("no_same_cohort_rescue") is True
      and contamination.get("d3_b_before_label_integrity_pass") is False,
      contamination.get("exact_cohort_binding")
    )

    check(
      "source_acquisition_runner_exact",
      acquire_objects==EXPECTED_IDS
      and [v["view_id"] for v in acquire_views]==EXPECTED_VIEWS
      and acquire_expected==cohort.get("expected_archive_sizes_bytes"),
      {"objects":acquire_objects,"views":[v["view_id"] for v in acquire_views]}
    )

    boundary_markers=[
      '"rgba_generation_performed":False',
      '"reconstruction_performed":False',
      '"neutral_rendering_performed":False',
      '"scoring_performed":False',
      '"review_labels_accessed":False',
      '"private_mapping_accessed":False',
      '"gt_utility_metrics_accessed":False',
      '"holdout_accessed":False'
    ]
    check(
      "source_acquisition_runner_source_only",
      all(x in acquire_src for x in boundary_markers),
      boundary_markers
    )

    check(
      "availability_authorization_closed",
      availability_auth.get("status")=="CONSUMED_COMPLETE_PASS"
      and availability_auth.get("authorized") is False,
      {"status":availability_auth.get("status"),"authorized":availability_auth.get("authorized")}
    )

    inv=lock.get("frozen_invariants",{})
    no_exec=all(inv.get(k) is False for k in [
      "current_execution_authorized","reconstruction_authorized","neutral_rendering_authorized",
      "scoring_authorized","review_authorized","label_validation_authorized","d3_b_authorized"
    ])
    check("all_post_spec_execution_still_closed",no_exec,{k:inv.get(k) for k in [
      "current_execution_authorized","reconstruction_authorized","neutral_rendering_authorized",
      "scoring_authorized","review_authorized","label_validation_authorized","d3_b_authorized"
    ]})

    check(
      "holdout_sealed_everywhere",
      inv.get("holdout100")=="SEALED"
      and contamination.get("holdout100")=="SEALED"
      and cohort.get("spent_and_excluded",{}).get("holdout100")=="SEALED"
      and availability_auth.get("downstream",{}).get("holdout100")=="SEALED",
      "holdout100=SEALED"
    )

    failed=[q for q in checks if not q["pass"]]
    verdict="D3_A3_ZERO_REVIEW_QA_PASS" if not failed else "D3_A3_ZERO_REVIEW_QA_FAIL"
    out={
      "stage":"R2.10-D3-A3.5",
      "status":"COMPLETE",
      "verdict":verdict,
      "checks_passed":len(checks)-len(failed),
      "checks_failed":len(failed),
      "check_count":len(checks),
      "checks":checks,
      "fresh_image_access_performed":False,
      "source_acquisition_performed":False,
      "reconstruction_performed":False,
      "scoring_performed":False,
      "review_performed":False,
      "holdout_accessed":False
    }
    print(json.dumps(out,indent=2))
    if a.out:
        Path(a.out).write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
    raise SystemExit(0 if verdict=="D3_A3_ZERO_REVIEW_QA_PASS" else 2)

if __name__=="__main__":
    main()
