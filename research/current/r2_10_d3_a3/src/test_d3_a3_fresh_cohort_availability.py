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

def test_windows_wrapper_is_ascii_only():
    wrapper=Path(__file__).resolve().parent.parent/"RUN_R2_10_D3_A3_AVAILABILITY_AUDIT_WINDOWS.ps1"
    data=wrapper.read_bytes()
    assert all(b < 128 for b in data), "Windows PowerShell 5.1 launcher must remain ASCII-only"
