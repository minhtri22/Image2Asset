from __future__ import annotations
import argparse, csv, json, math, random
from collections import defaultdict
from pathlib import Path

VALID_LABELS = ("accept", "borderline", "reject")
RANK = {"reject": 0, "borderline": 1, "accept": 2}


def read_predictions(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    required = {"review_id", "case_id", "object_id", "review_label", "score", "outer_fold"}
    missing = required - set(rows[0]) if rows else required
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    seen = set()
    for r in rows:
        if r["review_id"] in seen:
            raise ValueError(f"duplicate review_id: {r['review_id']}")
        seen.add(r["review_id"])
        if r["review_label"] not in VALID_LABELS:
            raise ValueError(f"invalid label: {r['review_label']}")
        r["score"] = float(r["score"])
        if not math.isfinite(r["score"]):
            raise ValueError(f"non-finite score: {r['review_id']}")
    obj_folds = defaultdict(set)
    for r in rows:
        obj_folds[r["object_id"]].add(r["outer_fold"])
    bad = {o: sorted(v) for o, v in obj_folds.items() if len(v) != 1}
    if bad:
        raise ValueError(f"object split across outer folds: {bad}")
    return rows


def pair_value(a, b):
    return 1.0 if a > b else (0.5 if a == b else 0.0)


def pooled_auc(rows, positive, invert=False):
    pos = [r for r in rows if positive(r["review_label"])]
    neg = [r for r in rows if not positive(r["review_label"])]
    if not pos or not neg:
        return None
    vals = []
    for p in pos:
        ps = -p["score"] if invert else p["score"]
        for n in neg:
            ns = -n["score"] if invert else n["score"]
            vals.append(pair_value(ps, ns))
    return sum(vals) / len(vals)


def object_balanced_auc(rows, positive, invert=False):
    """Equal-weight object-pair cells instead of equal-weight row pairs."""
    by = defaultdict(list)
    for r in rows:
        by[r["object_id"]].append(r)
    objs = sorted(by)
    cells = []
    for i, oa in enumerate(objs):
        for ob in objs[i:]:
            vals = []
            if oa == ob:
                P = [r for r in by[oa] if positive(r["review_label"])]
                N = [r for r in by[oa] if not positive(r["review_label"])]
                for p in P:
                    ps = -p["score"] if invert else p["score"]
                    for n in N:
                        ns = -n["score"] if invert else n["score"]
                        vals.append(pair_value(ps, ns))
            else:
                for po, no in ((oa, ob), (ob, oa)):
                    P = [r for r in by[po] if positive(r["review_label"])]
                    N = [r for r in by[no] if not positive(r["review_label"])]
                    for p in P:
                        ps = -p["score"] if invert else p["score"]
                        for n in N:
                            ns = -n["score"] if invert else n["score"]
                            vals.append(pair_value(ps, ns))
            if vals:
                cells.append(sum(vals) / len(vals))
    return (sum(cells) / len(cells), len(cells)) if cells else (None, 0)


def ordinal_object_balanced_concordance(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["object_id"]].append(r)
    objs = sorted(by)
    cells = []
    for i, oa in enumerate(objs):
        for ob in objs[i:]:
            vals = []
            if oa == ob:
                rr = by[oa]
                pairs = [(rr[x], rr[y]) for x in range(len(rr)) for y in range(x + 1, len(rr))]
            else:
                pairs = [(a, b) for a in by[oa] for b in by[ob]]
            for a, b in pairs:
                if RANK[a["review_label"]] == RANK[b["review_label"]]:
                    continue
                hi, lo = (a, b) if RANK[a["review_label"]] > RANK[b["review_label"]] else (b, a)
                vals.append(pair_value(hi["score"], lo["score"]))
            if vals:
                cells.append(sum(vals) / len(vals))
    return (sum(cells) / len(cells), len(cells)) if cells else (None, 0)


def metric_bundle(rows):
    acc_ob, acc_cells = object_balanced_auc(rows, lambda x: x == "accept", invert=False)
    rej_ob, rej_cells = object_balanced_auc(rows, lambda x: x == "reject", invert=True)
    ord_ob, ord_cells = ordinal_object_balanced_concordance(rows)
    return {
        "accept_vs_nonaccept": {
            "pooled_auc": pooled_auc(rows, lambda x: x == "accept", invert=False),
            "object_balanced_auc": acc_ob,
            "object_pair_cells": acc_cells
        },
        "reject_vs_nonreject": {
            "pooled_auc": pooled_auc(rows, lambda x: x == "reject", invert=True),
            "object_balanced_auc": rej_ob,
            "object_pair_cells": rej_cells
        },
        "ordinal": {
            "object_balanced_concordance": ord_ob,
            "object_pair_cells": ord_cells
        }
    }


def percentile(vals, q):
    vals = sorted(v for v in vals if v is not None and math.isfinite(v))
    if not vals:
        return None
    x = (len(vals) - 1) * q
    lo, hi = int(math.floor(x)), int(math.ceil(x))
    if lo == hi:
        return vals[lo]
    w = x - lo
    return vals[lo] * (1 - w) + vals[hi] * w


def cluster_bootstrap(rows, n_boot=2000, seed=20260919):
    by = defaultdict(list)
    for r in rows:
        by[r["object_id"]].append(r)
    objs = sorted(by)
    rng = random.Random(seed)
    acc, rej, ordv = [], [], []
    for _ in range(n_boot):
        sample = []
        draws = [rng.choice(objs) for _ in objs]
        for j, obj in enumerate(draws):
            for r in by[obj]:
                q = dict(r)
                q["object_id"] = f"boot{j}:{obj}"
                sample.append(q)
        m = metric_bundle(sample)
        acc.append(m["accept_vs_nonaccept"]["object_balanced_auc"])
        rej.append(m["reject_vs_nonreject"]["object_balanced_auc"])
        ordv.append(m["ordinal"]["object_balanced_concordance"])
    return {
        "n_boot": n_boot,
        "seed": seed,
        "accept_ob_auc_ci95": [percentile(acc, 0.025), percentile(acc, 0.975)],
        "reject_ob_auc_ci95": [percentile(rej, 0.025), percentile(rej, 0.975)],
        "ordinal_ob_concordance_ci95": [percentile(ordv, 0.025), percentile(ordv, 0.975)]
    }


def decision_metrics(rows, reject_threshold, publish_threshold):
    if not reject_threshold < publish_threshold:
        raise ValueError("reject_threshold must be < publish_threshold")
    pub = [r for r in rows if r["score"] >= publish_threshold]
    rej = [r for r in rows if r["score"] <= reject_threshold]
    abst = [r for r in rows if reject_threshold < r["score"] < publish_threshold]
    pub_err = None if not pub else sum(r["review_label"] != "accept" for r in pub) / len(pub)
    rej_err = None if not rej else sum(r["review_label"] != "reject" for r in rej) / len(rej)
    border = [r for r in rows if r["review_label"] == "borderline"]
    border_abstain = None if not border else sum(
        reject_threshold < r["score"] < publish_threshold for r in border
    ) / len(border)
    return {
        "reject_threshold": reject_threshold,
        "publish_threshold": publish_threshold,
        "published": len(pub),
        "rejected": len(rej),
        "abstained": len(abst),
        "coverage": (len(pub) + len(rej)) / len(rows),
        "publish_error": pub_err,
        "reject_error": rej_err,
        "borderline_abstain_rate": border_abstain
    }


def candidate_thresholds(rows):
    scores = sorted(set(r["score"] for r in rows))
    if not scores:
        return []
    eps = max(1e-12, (max(scores) - min(scores)) * 1e-9)
    return [min(scores) - eps] + scores + [max(scores) + eps]


def risk_coverage_frontier(rows):
    ts = candidate_thresholds(rows)
    pts = []
    for i, lo in enumerate(ts):
        for hi in ts[i + 1:]:
            m = decision_metrics(rows, lo, hi)
            if m["published"] and m["rejected"]:
                pts.append(m)
    frontier = []
    for p in pts:
        pe = p["publish_error"] if p["publish_error"] is not None else 1.0
        re = p["reject_error"] if p["reject_error"] is not None else 1.0
        dominated = False
        for q in pts:
            qe = q["publish_error"] if q["publish_error"] is not None else 1.0
            qr = q["reject_error"] if q["reject_error"] is not None else 1.0
            if qe <= pe and qr <= re and q["coverage"] >= p["coverage"] and (
                qe < pe or qr < re or q["coverage"] > p["coverage"]
            ):
                dominated = True
                break
        if not dominated:
            frontier.append(p)
    frontier.sort(key=lambda x: (-x["coverage"], x["publish_error"], x["reject_error"]))
    return frontier


def select_operating_point(frontier, budget):
    required = ("max_publish_error", "max_reject_error", "min_coverage")
    if any(budget.get(k) is None for k in required):
        return None
    feasible = [
        p for p in frontier
        if p["publish_error"] is not None
        and p["reject_error"] is not None
        and p["publish_error"] <= budget["max_publish_error"]
        and p["reject_error"] <= budget["max_reject_error"]
        and p["coverage"] >= budget["min_coverage"]
    ]
    if not feasible:
        return None
    feasible.sort(key=lambda p: (
        -p["coverage"],
        max(p["publish_error"], p["reject_error"]),
        p["publish_error"] + p["reject_error"],
        p["publish_threshold"] - p["reject_threshold"]
    ))
    return feasible[0]


def write_csv(path, rows):
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions", required=True)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--bootstrap", type=int, default=2000)
    args = ap.parse_args()

    rows = read_predictions(Path(args.predictions))
    contract = json.loads(Path(args.contract).read_text(encoding="utf-8"))
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    metrics = metric_bundle(rows)
    boot = cluster_bootstrap(
        rows,
        n_boot=args.bootstrap,
        seed=int(contract["evaluation"]["bootstrap_seed"])
    )
    lcls = [
        boot["accept_ob_auc_ci95"][0],
        boot["reject_ob_auc_ci95"][0],
        boot["ordinal_ob_concordance_ci95"][0]
    ]
    discrimination_eligible = all(x is not None and x > 0.5 for x in lcls)

    frontier = risk_coverage_frontier(rows)
    budget = contract["operating_point"]["risk_budget"]
    selected = select_operating_point(frontier, budget)

    result = {
        "contract_version": contract["version"],
        "rows": len(rows),
        "objects": len(set(r["object_id"] for r in rows)),
        "metrics": metrics,
        "cluster_bootstrap": boot,
        "group_discrimination_eligible": discrimination_eligible,
        "operating_point_budget_complete": all(
            budget.get(k) is not None
            for k in ("max_publish_error", "max_reject_error", "min_coverage")
        ),
        "selected_operating_point": selected,
        "holdout_open_eligible": False,
        "note": "Holdout eligibility is never granted by development evaluation alone."
    }
    (out / "QUALITY_GATE_EVAL.json").write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )
    write_csv(out / "RISK_COVERAGE_FRONTIER.csv", frontier)
    print(json.dumps({
        "group_discrimination_eligible": discrimination_eligible,
        "budget_complete": result["operating_point_budget_complete"],
        "selected_operating_point": selected
    }, indent=2))


if __name__ == "__main__":
    main()
