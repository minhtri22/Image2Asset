from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEST_FILE = HERE / "test_d3_n2_p1_msp.py"


def load_test_module():
    spec = importlib.util.spec_from_file_location("test_d3_n2_p1_msp", TEST_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> None:
    ap = argparse.ArgumentParser(description="Dependency-light D3-N2-P1 static test runner")
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()

    module = load_test_module()
    tests = [
        (name, fn)
        for name, fn in vars(module).items()
        if name.startswith("test_")
        and callable(fn)
        and len(inspect.signature(fn).parameters) == 0
    ]
    tests.sort(key=lambda pair: pair[0])

    rows = []
    for name, fn in tests:
        try:
            fn()
            rows.append({"test": name, "result": "PASS"})
        except Exception as exc:
            rows.append(
                {
                    "test": name,
                    "result": "FAIL",
                    "error": f"{type(exc).__name__}: {exc}",
                    "traceback": traceback.format_exc(),
                }
            )

    failed = [row for row in rows if row["result"] != "PASS"]
    report = {
        "stage": "R2.10-D3-N2-P1-STATIC-TESTS",
        "test_file": str(TEST_FILE.name),
        "tests_passed": len(rows) - len(failed),
        "tests_failed": len(failed),
        "tests": rows,
        "verdict": "D3_N2_P1_STATIC_TESTS_PASS" if not failed else "D3_N2_P1_STATIC_TESTS_FAIL",
        "scientific_mesh_execution_performed": False,
        "spent_labels_read": False,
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
