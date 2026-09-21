from pathlib import Path
import ast

ROOT=Path(__file__).resolve().parent.parent
QA=Path(__file__).with_name("qa_d3_a3_zero_review.py")
SRC=QA.read_text(encoding="utf-8")

def test_qa_script_parses():
    ast.parse(SRC)

def test_qa_has_no_dataset_or_network_access():
    lower=SRC.lower()
    assert "urllib" not in lower
    assert "requests" not in lower
    assert "dataset-root" not in lower

def test_qa_required_verdict_literal():
    assert "D3_A3_ZERO_REVIEW_QA_PASS" in SRC
    assert "fresh_image_access_performed" in SRC
    assert "holdout_accessed" in SRC
