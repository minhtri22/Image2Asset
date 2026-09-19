from pathlib import Path
import csv, json, subprocess, sys, tempfile

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "evaluate_selective_gate.py"
ROOT = HERE.parents[1]
CONTRACT = ROOT / "contracts" / "quality_gate_target_evaluation_v1.json"


def write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def run(rows):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        pred = td / "pred.csv"
        out = td / "out"
        write(pred, rows)
        subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--predictions", str(pred),
                "--contract", str(CONTRACT),
                "--out-dir", str(out),
                "--bootstrap", "200"
            ],
            capture_output=True,
            text=True,
            check=True
        )
        return json.loads((out / "QUALITY_GATE_EVAL.json").read_text(encoding="utf-8"))


def base_rows():
    return [
        {"review_id":"r1","case_id":"a1","object_id":"A","review_label":"reject","score":0.05,"outer_fold":"A"},
        {"review_id":"r2","case_id":"a2","object_id":"A","review_label":"borderline","score":0.45,"outer_fold":"A"},
        {"review_id":"r3","case_id":"a3","object_id":"A","review_label":"accept","score":0.95,"outer_fold":"A"},
        {"review_id":"r4","case_id":"b1","object_id":"B","review_label":"reject","score":0.10,"outer_fold":"B"},
        {"review_id":"r5","case_id":"b2","object_id":"B","review_label":"borderline","score":0.50,"outer_fold":"B"},
        {"review_id":"r6","case_id":"b3","object_id":"B","review_label":"accept","score":0.90,"outer_fold":"B"},
        {"review_id":"r7","case_id":"c1","object_id":"C","review_label":"reject","score":0.15,"outer_fold":"C"},
        {"review_id":"r8","case_id":"c2","object_id":"C","review_label":"borderline","score":0.55,"outer_fold":"C"},
        {"review_id":"r9","case_id":"c3","object_id":"C","review_label":"accept","score":0.85,"outer_fold":"C"}
    ]


def main():
    r = run(base_rows())
    assert r["metrics"]["accept_vs_nonaccept"]["object_balanced_auc"] == 1.0
    assert r["metrics"]["reject_vs_nonreject"]["object_balanced_auc"] == 1.0
    assert r["metrics"]["ordinal"]["object_balanced_concordance"] == 1.0
    assert r["group_discrimination_eligible"] is True
    assert r["operating_point_budget_complete"] is False
    assert r["selected_operating_point"] is None
    assert r["holdout_open_eligible"] is False

    rows = base_rows()
    for i in range(20):
        q = dict(rows[0])
        q["review_id"] = f"dup{i}"
        q["case_id"] = f"dup{i}"
        rows.append(q)
    r2 = run(rows)
    assert r2["metrics"]["accept_vs_nonaccept"]["object_balanced_auc"] == 1.0

    rows = base_rows()
    rows[1] = dict(rows[1])
    rows[1]["outer_fold"] = "OTHER"
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        pred = td / "pred.csv"
        write(pred, rows)
        cp = subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--predictions", str(pred),
                "--contract", str(CONTRACT),
                "--out-dir", str(td / "o"),
                "--bootstrap", "10"
            ],
            capture_output=True,
            text=True
        )
        assert cp.returncode != 0

    print("10/10 redesign evaluator tests PASS")


if __name__ == "__main__":
    main()
