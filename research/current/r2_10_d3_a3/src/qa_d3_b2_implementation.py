from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

STAGE = "R2.10-D3-B2-IMPLEMENTATION-QA"

SPEC_BLOB = "c7f9947475bd2cfc03bcb280e5668d146590c70a"
SPEC_CONTRACT_BLOB = "497cb83cff5b5a2f96f2441dc15b13c5ae92bc4d"
SPEC_QA_RUNNER_BLOB = "3788435601af9be768b3ca6b40ed865b6881aaa7"
CORE_BLOB = "82ccac7efeba232d18a91c1d5018f8e2df67ceb8"
ADAPTERS_BLOB = "f50caa51e2c0e3735126f2fd32e724b58d357684"
TEST_BLOB = "6a0c801e47e4d1844452c36754fb9a23096ef446"

CORE_REL = "research/current/r2_10_d3_a3/src/d3_b2_core.py"
ADAPTERS_REL = "research/current/r2_10_d3_a3/src/d3_b2_adapters.py"
TEST_REL = "research/current/r2_10_d3_a3/src/test_d3_b2_implementation.py"


def git_blob(repo_root: Path, relpath: str) -> str:
    cp = subprocess.run(
        ["git", "-C", str(repo_root), "hash-object", str(repo_root / relpath)],
        capture_output=True,
        text=True,
        check=True,
    )
    return cp.stdout.strip()


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def static_checks(repo_root: Path) -> list[dict[str, str]]:
    core_path = repo_root / CORE_REL
    adapters_path = repo_root / ADAPTERS_REL
    test_path = repo_root / TEST_REL
    core = core_path.read_text(encoding="utf-8")
    adapters = adapters_path.read_text(encoding="utf-8")
    tests = test_path.read_text(encoding="utf-8")

    checks: list[dict[str, str]] = []
    def check(name: str, ok: bool):
        checks.append({"check": name, "result": "PASS" if ok else "FAIL"})

    check(
        "spec_blob_bound",
        git_blob(repo_root, "governance/docs/R2_10_D3_B2_REPRESENTATION_LEVEL_COMPLEMENTARY_FUSION_SPECIFICATION.md")
        == SPEC_BLOB,
    )
    check(
        "spec_contract_blob_bound",
        git_blob(repo_root, "governance/contracts/r2_10_d3_b2_representation_fusion_spec.json")
        == SPEC_CONTRACT_BLOB,
    )
    check(
        "spec_qa_runner_blob_bound",
        git_blob(repo_root, "research/current/r2_10_d3_a3/src/qa_d3_b2_specification.py")
        == SPEC_QA_RUNNER_BLOB,
    )
    check("core_blob_bound", git_blob(repo_root, CORE_REL) == CORE_BLOB)
    check("adapters_blob_bound", git_blob(repo_root, ADAPTERS_REL) == ADAPTERS_BLOB)
    check("test_blob_bound", git_blob(repo_root, TEST_REL) == TEST_BLOB)

    check("core_science_authorization_false", "SCIENTIFIC_EXECUTION_AUTHORIZED = False" in core)
    check("adapter_science_authorization_false", "SCIENTIFIC_EXECUTION_AUTHORIZED = False" in adapters)

    forbidden_paths = (
        "primary_review_labels",
        "assistant_review_diagnostic",
        "private_mapping.json",
        "holdout100/",
        "evidence/r2_10/d3",
    )
    check("core_no_scientific_corpus_resolver", all(x not in core for x in forbidden_paths))
    check("adapters_no_scientific_corpus_resolver", all(x not in adapters for x in forbidden_paths))

    check("dino_model_id_pinned", 'DINO_MODEL_ID = "facebook/dino-vitb16"' in adapters)
    check("dino_revision_pinned", 'DINO_REVISION = "f010b0593df30cda23c40c5fb62811f21e53f5ec"' in adapters)
    check("dino_weight_pinned", 'DINO_WEIGHT_SHA256 = "a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e"' in adapters)
    check("dino_pre_scalar_tap", "last_hidden_state[0, 1:]" in adapters)
    check("dino_exact_patch_mask", "grid=14, threshold=0.25" in adapters)

    check("xfeat_commit_pinned", 'XFEAT_COMMIT = "e92685f57f8318b18725c5c8c0bd28c7fe188d9a"' in adapters)
    check("xfeat_weight_pinned", 'XFEAT_WEIGHT_BLOB = "9da942e9c7406b8add3746bf98d4b1840233cd92"' in adapters)
    check("xfeat_topk_pinned", "XFEAT_TOP_K = 1024" in adapters)
    check("xfeat_threshold_pinned", "XFEAT_DETECTION_THRESHOLD = 0.05" in adapters)
    check(
        "xfeat_pre_scalar_outputs_only",
        all(x in adapters for x in ('out["keypoints"]', 'out["scores"]', 'out["descriptors"]'))
        and "candidate_view_score" not in adapters
        and "mutual_nn_no_cutoff" not in adapters,
    )

    check("csp14_frozen", "GRID = 14" in core and "CELLS = GRID * GRID" in core)
    check("pca64_frozen", "BRANCH_WIDTH = 64" in core and "def fit_pca64" in core)
    check("ridge_lambda_frozen", "RIDGE_LAMBDA = 1e-3" in core)
    check("arms_exact_abc", 'ARMS = ("A", "B", "C")' in core)
    check("loocv_exact20_guard", 'raise ValueError("exact 20 unique clusters required")' in core)
    check("score_freeze_exact200_guard", 'raise ValueError("scientific score-freeze row count is frozen at 200")' in core)
    check("score_freeze_label_guard_present", "FORBIDDEN_SCORE_KEYS" in core and "assert_score_plane_label_free" in core)
    check(
        "abc_distinctness_test_present",
        "test_abc_fused_mechanisms_are_distinct_on_synthetic_input" in tests
        and "len({meta[\"sha256\"] for meta in out[\"planes\"].values()}) == 4" in tests,
    )
    check(
        "test_suite_is_synthetic_only",
        "SYNTH" in tests
        and "Path(\"evidence" not in tests
        and "open(\"evidence" not in tests,
    )

    return checks


def run_test_groups(repo_root: Path) -> list[dict[str, str]]:
    src = repo_root / "research/current/r2_10_d3_a3/src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    for name in ("d3_b2_core", "d3_b2_adapters", "d3_b2_impl_tests"):
        sys.modules.pop(name, None)
    module = _load("d3_b2_impl_tests", src / "test_d3_b2_implementation.py")
    rows = []
    for name in sorted(n for n in dir(module) if n.startswith("test_")):
        try:
            getattr(module, name)()
            rows.append({"test": name, "result": "PASS"})
        except Exception as exc:
            rows.append({
                "test": name,
                "result": "FAIL",
                "error": f"{type(exc).__name__}: {exc}",
            })
    return rows


def canonical_json_bytes(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="D3-B2 bounded zero-science implementation QA")
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    root = args.repo_root.resolve()

    static = static_checks(root)
    first = run_test_groups(root)
    second = run_test_groups(root)
    repeat = canonical_json_bytes(first) == canonical_json_bytes(second)

    static_failed = sum(x["result"] != "PASS" for x in static)
    tests_failed = sum(x["result"] != "PASS" for x in first)

    report = {
        "stage": STAGE,
        "static_checks": static,
        "static_checks_passed": len(static) - static_failed,
        "static_checks_failed": static_failed,
        "synthetic_test_groups": first,
        "synthetic_test_groups_passed": len(first) - tests_failed,
        "synthetic_test_groups_failed": tests_failed,
        "synthetic_repeat_byte_identical": repeat,
        "scientific_feature_extraction_performed": False,
        "scientific_case_scoring_performed": False,
        "spent_labels_read": False,
        "private_mapping_read": False,
        "fresh_validation_performed": False,
        "threshold_product_risk_performed": False,
        "holdout100": "SEALED",
        "verdict": (
            "D3_B2_IMPLEMENTATION_QA_PASS"
            if static_failed == 0 and tests_failed == 0 and repeat
            else "D3_B2_IMPLEMENTATION_QA_FAIL"
        ),
    }
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(payload, encoding="utf-8")
    print(payload, end="")
    if report["verdict"].endswith("FAIL"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()