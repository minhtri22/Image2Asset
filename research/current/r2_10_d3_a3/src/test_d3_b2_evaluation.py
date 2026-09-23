from __future__ import annotations

import csv
import importlib.util
import json
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("d3b2_eval", HERE / "run_d3_b2_evaluation.py")
ev = importlib.util.module_from_spec(spec)
assert spec.loader is not None
import sys
sys.modules["d3b2_eval"] = ev
spec.loader.exec_module(ev)


def synthetic_rows(score_fn=None):
    rows = []
    for c in range(20):
        cohort = "D3-A2" if c < 10 else "D3-A3"
        obj = f"O{c:02d}"
        for j in range(10):
            u = j % 3
            score = float(u if score_fn is None else score_fn(c, j, u))
            rows.append({
                "case_id": f"C{c:02d}_{j:02d}",
                "cohort": cohort,
                "object_id": obj,
                "cluster_id": f"{cohort}::{obj}",
                "score": score,
                "utility": u,
            })
    return rows


def test_ordinal_concordance_direction_ties_and_relations():
    rows = [
        {"case_id":"a","cluster_id":"X","score":0.0,"utility":0},
        {"case_id":"b","cluster_id":"X","score":1.0,"utility":1},
        {"case_id":"c","cluster_id":"Y","score":2.0,"utility":2},
        {"case_id":"d","cluster_id":"Y","score":2.0,"utility":1},
    ]
    cross, den = ev.ordinal_concordance(rows, relation="cross")
    # eligible cross: a-c correct, a-d correct, b-c correct; b-d score order correct (1<2, 1==1 is utility tie -> ineligible)
    assert den == 3.0
    assert cross == 1.0
    same, sden = ev.ordinal_concordance(rows, relation="same")
    # X: a-b correct. Y: c-d score tie with different utility => 0.5.
    assert sden == 2.0
    assert same == 0.75


def test_duplicate_cluster_bootstrap_uses_original_identity_weights():
    rows = synthetic_rows()
    clusters = ev.cluster_order(rows)
    num, den = ev.cross_cluster_pair_matrices(rows, clusters)
    counts = np.zeros(20, dtype=np.int64)
    counts[0] = 3
    counts[1] = 2
    counts[2] = 1
    weights = {clusters[i]: int(counts[i]) for i in range(20)}
    direct, direct_den = ev.ordinal_concordance(rows, relation="cross", cluster_weights=weights)
    matrix = ev.weighted_cross_from_counts(num, den, counts)[0]
    assert np.isclose(direct, matrix, atol=0.0, rtol=0.0)
    # Repeated draws of cluster 0 do not create same-origin "cross-object" pairs.
    only_one = np.zeros(20, dtype=np.int64); only_one[0] = 20
    failed=False
    try:
        ev.weighted_cross_from_counts(num, den, only_one)
    except RuntimeError:
        failed=True
    assert failed


def test_paired_bootstrap_is_deterministic_and_fast_matrix_semantics():
    arm = synthetic_rows()
    control = synthetic_rows(lambda c,j,u: -u)
    a = ev.weighted_bootstrap_deltas(arm, control, resamples=128, seed=2026092301)
    b = ev.weighted_bootstrap_deltas(arm, control, resamples=128, seed=2026092301)
    assert np.array_equal(a, b)
    assert len(a) == 128
    assert np.all(np.isfinite(a))
    assert np.all(a > 0)


def test_percentile_ci_linear():
    x=np.arange(100,dtype=np.float64)
    lo,hi=ev.percentile_ci(x)
    q=np.quantile(x,[0.025,0.975],method="linear")
    assert lo==float(q[0]) and hi==float(q[1])


def test_mapping_join_uses_opaque_id_mapping_not_row_order():
    plane=[]
    labels_by={}
    mappings_by={}
    for cohort,prefix,start in [("D3-A2","H",0),("D3-A3","R",100)]:
        labels={}
        mapping={}
        for i in range(1,101):
            rid=f"{prefix}{i:03d}"
            cid=f"case_{start+i:03d}"
            labels[rid]=i%3
            # reverse case mapping order deliberately
            mapping[rid]=f"case_{start+(101-i):03d}"
        labels_by[cohort]=labels
        mappings_by[cohort]=mapping
        # score plane follows case order, not opaque ID order
        inverse={v:k for k,v in mapping.items()}
        for k in range(1,101):
            cid=f"case_{start+k:03d}"
            rid=inverse[cid]
            plane.append({
                "case_id":cid,"cohort":cohort,"object_id":f"O{(k-1)//10:02d}",
                "score":"0.0"
            })
    joined=ev.join_utilities(plane,labels_by_cohort=labels_by,mappings_by_cohort=mappings_by)
    for r in joined:
        cohort=r["cohort"]; cid=r["case_id"]
        rid=next(k for k,v in mappings_by[cohort].items() if v==cid)
        assert r["utility"]==labels_by[cohort][rid]


def test_inactive_authorization_fails_before_data_access():
    base={
        "stage":ev.AUTH_STAGE,
        "authorization_token":ev.AUTH_TOKEN,
        "governance":{
            "evaluation_scope_authorized":True,
            "evaluation_execution_authorized":False,
            "fresh_validation_authorized":False,
            "threshold_product_risk_authorized":False,
            "holdout_access_authorized":False,
            "holdout100":"SEALED",
        },
        "evaluator_blob":"E","launcher_blob":"L"
    }
    failed=False
    try:
        ev.validate_active_authorization(base,evaluator_blob="E",launcher_blob="L")
    except RuntimeError:
        failed=True
    assert failed
    base["governance"]["evaluation_execution_authorized"]=True
    ev.validate_active_authorization(base,evaluator_blob="E",launcher_blob="L")


def test_gates_and_selection():
    arm = synthetic_rows()
    ctrl = synthetic_rows(lambda c,j,u: -u)
    r=ev.evaluate_arm(arm,ctrl,resamples=128,seed=2026092301)
    assert r["gates"]["B2-G2"] is True
    assert r["gates"]["B2-G3"] is True
    assert r["gates"]["B2-G5"] is True
    assert r["gates"]["B2-G6"] is True
    # G4 should also be true for perfect vs reversed synthetic data.
    assert r["gates"]["B2-G4"] is True
    assert r["survives"] is True

    results={"A":dict(r),"B":dict(r),"C":dict(r)}
    # exact tie must resolve by A<B<C complexity.
    sel=ev.select_survivor(results)
    assert sel["survivor"]=="A"

    for a in results:
        results[a]=dict(results[a])
        results[a]["survives"]=False
    sel=ev.select_survivor(results)
    assert sel["verdict"]=="D3_B2_REPRESENTATION_COMPLEMENTARITY_NOT_SUPPORTED"
    assert sel["survivor"] is None


def test_secondary_metrics_not_in_gate_evaluator_source():
    src=(HERE/"run_d3_b2_evaluation.py").read_text(encoding="utf-8")
    assert "roc_auc" not in src
    assert "correlation" not in src
    assert "evaluation_execution_authorized" in src
    execute = src[src.index("def execute("):]
    assert execute.index("validate_active_authorization(") < execute.index("validate_score_planes(")
    assert "LABEL_GIT_BLOBS" in execute


def test_cli_prints_full_output_path():
    src=(HERE/"run_d3_b2_evaluation.py").read_text(encoding="utf-8")
    assert "PRIMARY ARTIFACT :" in src
    assert "UPLOAD THIS FILE :" in src
    assert ".resolve()" in src
