from pathlib import Path
for name in ["audit_d3_a2_bundle_integrity.py","audit_d3_a2_label_integrity.py"]:
    s=(Path(__file__).resolve().parent/name).read_text(encoding="utf-8")
    assert "joint_score" not in s and "dino_rank" not in s and "xfeat_rank" not in s
assert "human_review_authorized\":False" in (Path(__file__).resolve().parent/"audit_d3_a2_bundle_integrity.py").read_text()
assert "mapping_join_authorized\":False" in (Path(__file__).resolve().parent/"audit_d3_a2_label_integrity.py").read_text()
assert "EXPECTED_MANIFEST_SHA" in (Path(__file__).resolve().parent/"audit_d3_a2_bundle_integrity.py").read_text()
assert "canonical_labels_sha256" in (Path(__file__).resolve().parent/"audit_d3_a2_label_integrity.py").read_text()
print("6/6 D3-A2 integrity-gate static contract tests PASS")
