from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("phase_s", HERE / "run_d3_b2_phase_s.py")
phase_s = importlib.util.module_from_spec(spec)
assert spec.loader is not None
import sys
sys.modules["phase_s"] = phase_s
spec.loader.exec_module(phase_s)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _render_digest(rows):
    payload = "".join(f"{r['case_id']}\0{r['view_id']}\0{r['png_sha256']}\n" for r in rows).encode()
    return hashlib.sha256(payload).hexdigest()


def _fixture(root: Path, cohort: str, prefix: str):
    source_root = root / f"{cohort}_src"; render_root = root / f"{cohort}_renders"
    source_root.mkdir(); render_root.mkdir()
    objects = tuple(f"{prefix}{i:02d}_obj" for i in range(10))
    cases=[]; renders=[]
    for oi,obj in enumerate(objects):
        for j in range(10):
            cid=f"{prefix}{oi:02d}_{j:02d}"
            src_rel=f"images/{cid}.png"
            cases.append({"id":cid,"object_id":obj,"input_png":src_rel,"png_sha256":f"{oi*10+j:064x}"[-64:]})
            for vi,vid in enumerate(phase_s.VIEWS):
                renders.append({"case_id":cid,"view_id":vid,"png_sha256":f"{100000+oi*260+j*26+vi:064x}"[-64:],"bytes":1})
    manifest=root/f"{cohort}_manifest.json"; manifest.write_text(json.dumps({"cases":cases},indent=2)+"\n",encoding="utf-8")
    inv=root/f"{cohort}_renders.json"; inv.write_text(json.dumps({"renders":renders},indent=2)+"\n",encoding="utf-8")
    profile=phase_s.CohortProfile(cohort,_sha(manifest),_sha(inv),_render_digest(renders),objects)
    recs=phase_s.resolve_cohort(profile=profile,source_manifest=manifest,source_root=source_root,render_inventory=inv,render_root=render_root,verify_bytes=False)
    return profile,recs,manifest,inv


def _write_control(path: Path, records, offset: float):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["case_id","object_id","joint_score"])
        w.writeheader()
        for i,r in enumerate(records):
            w.writerow({"case_id":r.case_id,"object_id":r.object_id,"joint_score":repr(offset+i/1000.0)})
    return _sha(path)


def _abc_rows(records, delta):
    out=[]
    for i,r in enumerate(records):
        out.append({"case_id":r.case_id,"cohort":r.cohort,"object_id":r.object_id,"score":0.1+delta+i/10000.0,"best_view":phase_s.VIEWS[i%26]})
    return out


def test_bulk_resolver_and_20_fold_loocv():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        _,a2,_,_=_fixture(root,"D3-A2","A")
        _,a3,_,_=_fixture(root,"D3-A3","B")
        records=phase_s.combined_records(a2,a3)
        assert len(records)==200
        folds=phase_s.make_loocv(records)
        assert len(folds)==20
        assert [x[0] for x in folds][:2]==[f"D3-A2::A00_obj",f"D3-A2::A01_obj"]
        for held,train,test in folds:
            assert len(train)==190 and len(test)==10
            assert all(r.cluster_id!=held for r in train)
            assert all(r.cluster_id==held for r in test)


def test_resolver_hash_fail_closed():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); profile,_,manifest,inv=_fixture(root,"SYNTH","X")
        bad=phase_s.CohortProfile(profile.name,"0"*64,profile.render_inventory_sha256,profile.render_set_sha256,profile.objects)
        failed=False
        try:
            phase_s.resolve_cohort(profile=bad,source_manifest=manifest,source_root=root,render_inventory=inv,render_root=root,verify_bytes=False)
        except RuntimeError:
            failed=True
        assert failed


def test_runtime_guard_exact_and_mismatch():
    assert phase_s.validate_runtime_facts(python_version="3.12.10",numpy_version="1.26.4",torch_version="2.13.0+xpu",device_name=phase_s.EXPECTED_DEVICE)
    for kwargs in [
        dict(python_version="3.12.9",numpy_version="1.26.4",torch_version="2.13.0",device_name=phase_s.EXPECTED_DEVICE),
        dict(python_version="3.12.10",numpy_version="2.0",torch_version="2.13.0",device_name=phase_s.EXPECTED_DEVICE),
        dict(python_version="3.12.10",numpy_version="1.26.4",torch_version="2.12.0",device_name=phase_s.EXPECTED_DEVICE),
        dict(python_version="3.12.10",numpy_version="1.26.4",torch_version="2.13.0",device_name="OTHER"),
    ]:
        failed=False
        try: phase_s.validate_runtime_facts(**kwargs)
        except RuntimeError: failed=True
        assert failed


def test_inactive_authorization_blocks_before_science():
    auth={"stage":"R2.10-D3-B2-PHASE-S-AUTHORIZATION","authorized":False,"authorization_token":phase_s.RESERVED_TOKEN,
          "pre_execution_lock_blob":phase_s.PRELOCK_BLOB,"executor_blob":"e","launcher_blob":"l",
          "spent_labels_authorized":False,"private_mapping_authorized":False,"holdout100":"SEALED"}
    failed=False
    try: phase_s.validate_active_authorization(auth,executor_blob="e",launcher_blob="l")
    except RuntimeError: failed=True
    assert failed
    auth["authorized"]=True
    assert phase_s.validate_active_authorization(auth,executor_blob="e",launcher_blob="l")


def test_control_recovery_identity_and_no_fake_best_view():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); _,a2,_,_=_fixture(root,"D3-A2","A")
        cp=root/"control.csv"; sha=_write_control(cp,a2,0.2)
        rows=phase_s.recover_control_rows(path=cp,cohort="D3-A2",expected_sha256=sha,required_records=a2,source_name="stub")
        assert len(rows)==100
        assert set(rows[0])==set(phase_s.CONTROL_COLUMNS)
        assert "best_view" not in rows[0]
        failed=False
        try: phase_s.recover_control_rows(path=cp,cohort="D3-A2",expected_sha256="0"*64,required_records=a2,source_name="stub")
        except RuntimeError: failed=True
        assert failed


def test_output_schema_and_score_freeze():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); _,a2,_,_=_fixture(root,"D3-A2","A"); _,a3,_,_=_fixture(root,"D3-A3","B")
        records=phase_s.combined_records(a2,a3)
        c2=root/"c2.csv"; c3=root/"c3.csv"; s2=_write_control(c2,a2,0.2); s3=_write_control(c3,a3,0.3)
        control=phase_s.recover_control_rows(path=c2,cohort="D3-A2",expected_sha256=s2,required_records=a2,source_name="s2")+phase_s.recover_control_rows(path=c3,cohort="D3-A3",expected_sha256=s3,required_records=a3,source_name="s3")
        planes={"A":_abc_rows(records,0.0),"B":_abc_rows(records,0.01),"C":_abc_rows(records,0.02),"CONTROL":control}
        folds={f"F{i:02d}":{"pca_sha256":f"{i:064x}"[-64:],"ridge_sha256":f"{i+100:064x}"[-64:]} for i in range(20)}
        freeze=phase_s.freeze_phase_s_outputs(out_root=root/"out",records=records,planes=planes,fold_digests=folds,provenance={"mode":"SYNTHETIC_ONLY"})
        assert freeze["case_count"]==200 and freeze["object_clusters"]==20
        assert set(freeze["planes"])=={"A","B","C","CONTROL"}
        assert len({v["sha256"] for v in freeze["planes"].values()})==4
        assert (root/"out"/"d3_b2_score_freeze.json").is_file()
        assert json.loads((root/"out"/"d3_b2_score_freeze.json").read_text())["labels_read_before_freeze"] is False


def test_score_freeze_rejects_downstream_fields_and_fake_view():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); _,a2,_,_=_fixture(root,"D3-A2","A"); _,a3,_,_=_fixture(root,"D3-A3","B")
        records=phase_s.combined_records(a2,a3)
        c2=root/"c2.csv"; c3=root/"c3.csv"; s2=_write_control(c2,a2,0.2); s3=_write_control(c3,a3,0.3)
        control=phase_s.recover_control_rows(path=c2,cohort="D3-A2",expected_sha256=s2,required_records=a2,source_name="s2")+phase_s.recover_control_rows(path=c3,cohort="D3-A3",expected_sha256=s3,required_records=a3,source_name="s3")
        planes={"A":_abc_rows(records,0),"B":_abc_rows(records,.01),"C":_abc_rows(records,.02),"CONTROL":control}
        folds={f"F{i:02d}":{"pca_sha256":f"{i:064x}"[-64:],"ridge_sha256":f"{i+100:064x}"[-64:]} for i in range(20)}
        planes["A"][0]["best_view"]="FAKE"
        failed=False
        try: phase_s.freeze_phase_s_outputs(out_root=root/"bad1",records=records,planes=planes,fold_digests=folds,provenance={})
        except RuntimeError: failed=True
        assert failed
        planes["A"]=_abc_rows(records,0); planes["A"][0]["review_label"]="reject"
        failed=False
        try: phase_s.freeze_phase_s_outputs(out_root=root/"bad2",records=records,planes=planes,fold_digests=folds,provenance={})
        except RuntimeError: failed=True
        assert failed


def test_cluster_cache_identity_binds_inputs_and_provenance():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); _,a2,_,_=_fixture(root,"D3-A2","A")
        cluster=a2[:10]
        x=phase_s.cluster_cache_identity(cluster,{"executor_blob":"e1","runtime":"r1"})
        y=phase_s.cluster_cache_identity(cluster,{"executor_blob":"e1","runtime":"r1"})
        z=phase_s.cluster_cache_identity(cluster,{"executor_blob":"e2","runtime":"r1"})
        assert x["identity_sha256"]==y["identity_sha256"]
        assert x["identity_sha256"]!=z["identity_sha256"]
        changed=list(cluster)
        r=changed[0]
        changed[0]=phase_s.CaseRecord(r.cohort,r.case_id,r.object_id,r.source_path,"f"*64,r.renders)
        w=phase_s.cluster_cache_identity(changed,{"executor_blob":"e1","runtime":"r1"})
        assert x["identity_sha256"]!=w["identity_sha256"]


def test_cli_has_no_label_or_mapping_inputs_and_science_is_not_default_qa():
    src=(HERE/"run_d3_b2_phase_s.py").read_text(encoding="utf-8")
    assert 'add_argument("--labels"' not in src
    assert 'add_argument("--private-mapping"' not in src
    assert "validate_active_authorization(auth" in src
    assert "launcher_blob = git_blob(repo, launcher_path)" in src
    assert src.index("validate_active_authorization(auth") < src.index("resolve_cohort(", src.index("def execute_phase_s"))


def test_prelock_and_reserved_token_constants():
    assert phase_s.PRELOCK_BLOB=="1165fe3c740fed3f802532f4992e326c838d6943"
    assert phase_s.RESERVED_TOKEN=="R2.10-D3-B2-S-85246348"
    assert len(phase_s.VIEWS)==26
    assert "best_view" not in phase_s.CONTROL_COLUMNS
