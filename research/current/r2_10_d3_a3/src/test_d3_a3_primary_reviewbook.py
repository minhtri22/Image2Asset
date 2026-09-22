from __future__ import annotations

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "build_d3_a3_primary_reviewbook.py"
spec = importlib.util.spec_from_file_location("m5reviewbook", TARGET)
m = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)

def test_frozen_identity():
    assert m.STAGE == "R2.10-D3-A3-M5-PRIMARY-REVIEWBOOK"
    assert m.PASS_VERDICT == "D3_A3_PRIMARY_REVIEWBOOK_EXPORT_PASS"
    assert m.AUTH_TOKEN == "R2.10-D3-A3-M5-PRIMARY-REVIEW-v1"
    assert m.EXPECTED_CASES == 100

def test_exact_review_id_order():
    assert m.REVIEW_IDS[0] == "R001"
    assert m.REVIEW_IDS[-1] == "R100"
    assert len(m.REVIEW_IDS) == 100
    assert len(set(m.REVIEW_IDS)) == 100

def test_frozen_package_bindings():
    assert m.EXPECTED_REVIEWER_BUNDLE_DIGEST == "61f00c26f1f4a6e66e8c26210a496330ce3bd9192adf544ef5392c90ac2a17e6"
    assert m.EXPECTED_REVIEWER_ZIP_SHA256 == "4b8bf884e8699d655446573a1bdd8709a24ab5be322c0bec8052d4fefc7f6786"

def test_reviewbook_is_presentation_only():
    src = TARGET.read_text(encoding="utf-8")
    assert "private_mapping" in src  # only negative governance fields/checks
    assert '"private_mapping_accessed": False' in src
    assert '"review_performed": False' in src
    assert '"labels_materialized": False' in src
    assert "score_observable" not in src
