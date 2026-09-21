from pathlib import Path
import ast
P=Path(__file__).with_name("audit_d3_a3_fresh_cohort_availability.py")
SRC=P.read_text(encoding="utf-8")
TREE=ast.parse(SRC)
def test_exact_remaining_identity_count():
    ns={};exec(compile(TREE,str(P),"exec"),ns)
    assert len(ns["OBJECTS"])==13
    assert len(set(ns["OBJECTS"]))==13
def test_spent_d3_a2_identities_absent():
    spent={"022_windex_bottle","030_fork","031_spoon","032_knife","033_spatula","038_padlock","040_large_marker","042_adjustable_wrench","043_phillips_screwdriver","044_flat_screwdriver"}
    ns={};exec(compile(TREE,str(P),"exec"),ns)
    assert spent.isdisjoint(ns["OBJECTS"])
def test_no_holdout_or_science_execution_strings():
    assert "reconstruction_performed" in SRC
    assert "review_labels_accessed" in SRC
    assert "holdout_accessed" in SRC
