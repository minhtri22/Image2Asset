from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "d3_n2_p1_msp.py"
spec = importlib.util.spec_from_file_location("d3_n2_p1_msp", TARGET)
m = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(m)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()

    checks: list[dict[str, str]] = []
    def check(name: str, ok: bool) -> None:
        checks.append({"check": name, "result": "PASS" if ok else "FAIL"})

    source = TARGET.read_text(encoding="utf-8")
    check("python_exact_3_12_10", sys.version_info[:3] == (3, 12, 10))
    check("trimesh_exact_4_0_5", m.trimesh.__version__ == m.REQUIRED_TRIMESH_VERSION == "4.0.5")
    check("spec_doc_blob_bound", m.SPEC_DOC_BLOB == "da4f1131df91d99195390ae71a69a6f72bee0182")
    check("spec_lock_blob_bound", m.SPEC_LOCK_BLOB == "d9141be23d850a705b1fdfbbbcbd3987ec85aa37")
    check("spec_qa_blob_bound", m.SPEC_QA_BLOB == "744a14be5e3e3ca7b78ab258fcc6a5e091029b8b")
    check("exact_ten_reasons", len(m.RISK_REASONS) == 10 and len(set(m.RISK_REASONS)) == 10)
    check("self_intersection_explicitly_excluded", m.SELF_INTERSECTION_STATUS == "NOT_MEASURED_V0")
    check("loader_process_false", 'trimesh.load(path, force="scene", process=False)' in source)
    check("no_process_true", "process=True" not in source)
    check("no_mesh_repair_api", all(x not in source for x in ("merge_vertices(", "fill_holes(", "fix_normals(", "trimesh.repair")))
    check("no_remesh_path", "remesh" not in source)
    check("no_torch_import", "import torch" not in source and "from torch" not in source)
    check("no_scientific_corpus_binding", "D3-A2" not in source and "D3-A3" not in source)
    check("no_spent_label_binding", "primary_review_labels" not in source and "assistant_review_diagnostic" not in source)
    check("only_synthetic_cli_authorized", "Only --synthetic-only is authorized" in source)

    first = m.run_synthetic_suite()
    second = m.run_synthetic_suite()
    check("synthetic_suite_pass", first["checks_failed"] == 0 and first["verdict"] == "D3_N2_P1_SYNTHETIC_SUITE_PASS")
    check("synthetic_repeat_byte_identical", m.canonical_json_bytes(first) == m.canonical_json_bytes(second))
    check("baseline_clean", first["cases"]["BASELINE"]["MSP_HARD_RISK"] == 0)
    for case_id, reason in (
        ("I1_ISOLATED_VERTEX", "ISOLATED_VERTEX"),
        ("I2_REPEATED_INDEX_DEGENERATE_FACE", "DEGENERATE_FACE"),
        ("I3_DUPLICATE_FACE", "DUPLICATE_FACE"),
        ("I4_BOUNDARY_HOLE", "BOUNDARY_EDGE"),
        ("I5_NONMANIFOLD_EDGE", "NONMANIFOLD_EDGE"),
        ("I6_WINDING_CONFLICT", "WINDING_CONFLICT"),
        ("I7_TINY_ORPHAN_COMPONENT", "ORPHAN_FRAGMENT"),
    ):
        row = first["cases"][case_id]
        check(f"{case_id}_expected_reason", bool(row["reasons"][reason]) and row["MSP_HARD_RISK"] == 1)

    check("scientific_mesh_execution_false", first["scientific_mesh_execution_performed"] is False)
    check("spent_labels_read_false", first["spent_labels_read"] is False)
    check("holdout_accessed_false", first["holdout_accessed"] is False)

    failed = [x for x in checks if x["result"] != "PASS"]
    report = {
        "stage": "R2.10-D3-N2-P1-IMPLEMENTATION-QA",
        "verdict": "D3_N2_P1_IMPLEMENTATION_QA_PASS" if not failed else "D3_N2_P1_IMPLEMENTATION_QA_FAIL",
        "checks_passed": len(checks) - len(failed),
        "checks_failed": len(failed),
        "checks": checks,
        "synthetic_checks_passed": first["checks_passed"],
        "synthetic_checks_failed": first["checks_failed"],
        "synthetic_repeat_byte_identical": m.canonical_json_bytes(first) == m.canonical_json_bytes(second),
        "scientific_mesh_execution_performed": False,
        "spent_labels_read": False,
        "fresh_validation_performed": False,
        "candidate_freeze_performed": False,
        "holdout100": "SEALED",
    }
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
