from __future__ import annotations
import hashlib, importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
TARGET=HERE/"run_d3_a3_m3_bounded_continuation.py"
spec=importlib.util.spec_from_file_location("m3f2",TARGET)
m=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity():
    assert m.STAGE=="R2.10-D3-A3-M3-F2"
    assert m.PASS_VERDICT=="D3_A3_M3_BOUNDED_CONTINUATION_RENDER_PASS"
    assert m.AUTH_TOKEN=="R2.10-D3-A3-M3-F2-9a7b18fb"
    assert m.EXPECTED_PLAN_SHA=="9a7b18fb15edd0a271876c14146d4beeff202d647781f7cc2a02767fd1049d66"
    assert m.EXPECTED_CANONICAL_PLAN_SHA=="55a3fcee089799731fc0c68be88949480ba810e51947457e24efdc4955f1e71b"

def test_exact_counts():
    assert m.EXPECTED_EXISTING_PNGS==2420
    assert m.EXPECTED_TEMP_CASES==7
    assert m.EXPECTED_TEMP_PNGS==182
    assert m.EXPECTED_NEW_CANONICAL==180
    assert len(m.VIEW_IDS)==26

def test_plan_digest_contract():
    plan={"a":1,"canonical_plan_sha256":"x","rendering_authorized":False,
          "scoring_authorized":False,"review_authorized":False,"holdout100":"SEALED"}
    expected=hashlib.sha256(b'{"a":1}').hexdigest()
    assert m.canonical_plan_digest(plan)==expected

def test_no_canonical_admission_code():
    src=TARGET.read_text(encoding="utf-8")
    assert "copy2(" not in src
    assert "copyfile(" not in src
    assert "shutil.copy" not in src
    assert "os.replace" not in src
    assert "rename(" not in src
    assert "unlink(" not in src

def test_no_scoring_review_code():
    src=TARGET.read_text(encoding="utf-8")
    assert "AutoModel" not in src
    assert "XFeat(" not in src
    assert "score_observable(" not in src
