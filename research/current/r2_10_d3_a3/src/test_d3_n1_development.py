from __future__ import annotations
import importlib.util, math
from pathlib import Path
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d3_n1_development.py"
spec=importlib.util.spec_from_file_location("d3n1",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_design_constants_locked():
    assert m.DESIGN_DOC_BLOB=="7bac67a960fb9f1f090c3bae5f7dd61903f81510"
    assert m.DESIGN_LOCK_BLOB=="229f414f4719532a777eda28f2c1732560072e7f"
    assert len(m.POSITIVE_CONTROLS)==6
    assert m.NEGATIVE_COUNT==6
    assert m.PILOT_OBJECTS==["022_windex_bottle","030_fork"]

def test_negative_permutation_deterministic_histogram_preserving():
    arr=np.zeros((16,16,3),dtype=np.uint8)
    vals=np.arange(64,dtype=np.uint8)
    arr[4:12,4:12,0]=vals.reshape(8,8)
    arr[4:12,4:12,1]=255-vals.reshape(8,8)
    arr[4:12,4:12,2]=vals.reshape(8,8)//2
    mask=np.zeros((16,16),dtype=np.float32); mask[4:12,4:12]=1.0
    im=Image.fromarray(arr,"RGB")
    h="a"*64
    a=np.asarray(m.negative_permutation(im,mask,h,1))
    b=np.asarray(m.negative_permutation(im,mask,h,1))
    assert np.array_equal(a,b)
    fg=mask>=0.5
    assert sorted(map(tuple,a[fg]))==sorted(map(tuple,arr[fg]))
    assert not np.array_equal(a[fg],arr[fg])

def test_calibration_exact():
    ctrl={"positive":[.8,.82,.84,.86,.88,.9],"negative":[.1,.2,.15,.12,.18,.11]}
    r=m.calibrate(.53,ctrl)
    assert r["valid"] is True
    assert math.isclose(r["H"],.85,abs_tol=1e-12)
    assert math.isclose(r["L"],.2,abs_tol=1e-12)
    assert math.isclose(r["C"],(.53-.2)/(.85-.2),abs_tol=1e-12)

def test_scpc_identity_is_one():
    x=np.zeros((32,32),dtype=bool); x[5:25,8:23]=True; x[10:15,12:16]=False
    g,iou,bf1=m.scpc_pair(x,x)
    assert math.isclose(iou,1.0)
    assert math.isclose(bf1,1.0)
    assert math.isclose(g,1.0)

def test_concordance_ordering():
    rows=[
      {"utility":0,"cluster_id":"a","s":0.1},
      {"utility":1,"cluster_id":"a","s":0.4},
      {"utility":2,"cluster_id":"b","s":0.9},
    ]
    assert m.concordance(rows,"s","all")["value"]==1.0
    assert m.concordance(rows,"s","same")["value"]==1.0

def test_label_boundary_occurs_after_score_freeze_in_source():
    src=TARGET.read_text(encoding="utf-8")
    freeze=src.index('development_score_freeze.json')
    label=src.index('load_csv(Path(a.d3a2_labels))')
    mapping=src.index('Path(a.d3a2_mapping)')
    assert freeze < label
    assert freeze < mapping
    assert '"candidate_freeze_performed":False' in src

def test_no_fresh_or_holdout_execution_path():
    src=TARGET.read_text(encoding="utf-8")
    assert "fresh_validation_performed" in src
    assert '"holdout_accessed":False' in src
    assert "candidate_freeze_eligible" in src

def test_historical_runtime_artifact_paths_preserved():
    src=TARGET.read_text(encoding="utf-8")
    # REPO-GOV-V2 moved untracked runtime evidence into the ignored local legacy root.
    base='evidence\\local\\legacy-root\\'
    assert f'default=r"{base}r2_10_d2_a_render_result.json"' in src
    assert f'default=r"{base}r2_10_d2_b_dino_raw_scores.csv"' in src
    assert f'default=r"{base}r2_10_d2_c_xfeat_raw_scores.csv"' in src
    assert f'default=r"{base}r2_10_d2_e_joint_scores.csv"' in src
    assert 'repo_gov_v2_local_artifacts.json' in src
    assert 'bd3d938bcd461d64fc0ac85ac7e0d52a4293eda0' in src
    # These argparse bindings are required by the pre-model render-corpus integrity checks.
    assert '"--d3a2-render-result"' in src
    assert '"--d3a3-render-inventory"' in src
