from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import subprocess
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

STAGE = "R2.10-D3-B2-SPENT-DEVELOPMENT-EVALUATION"
AUTH_STAGE = "R2.10-D3-B2-SPENT-DEVELOPMENT-EVALUATION-AUTHORIZATION"
AUTH_TOKEN = "R2.10-D3-B2-EVAL-570d2097"
AUTH_CONTRACT_BLOB = "fd63e3024356e620b1aeb2b791966f01dd4c3c1b"

PLANE_HASHES = {
    "A": "c0f8679d10069517c68a359f9a33c33c9cfefc6924630a9ac09a9b71fb02d85c",
    "B": "d472d15cf2485bf601af4e775ee83b4e622ec42d2788ec23b2ab70f6a800fae2",
    "C": "3249cd3dddc3ac5f084e4aa283ffdbca1a2eb381f2dd7dabd1ac218e05be0bbf",
    "CONTROL": "1ef3b384e8fdc14feb83b7d88ea93c1afc29a4ebe059f48fbb0ff02c80c84190",
}
PLANE_FILES = {
    "A": "d3_b2_a_oof_scores.csv",
    "B": "d3_b2_b_oof_scores.csv",
    "C": "d3_b2_c_oof_scores.csv",
    "CONTROL": "d3_b2_control_scores.csv",
}
LABEL_SPECS = {
    "D3-A2": {
        "raw_sha256": "27d8f7146d8b99548c786b4cc8b62d01e453d6bfbc6b8f7c54f2ad09dab20e38",
        "label_set_sha256": "6f1faed4f9381b05b6a320d5b07622f5e779f8d70c4fbfdf9572e806aafdf72d",
        "prefix": "H",
    },
    "D3-A3": {
        "raw_sha256": "9e8e65271ae3b4e142ad2d1ced4eab5d25ff3b8b03998350fc27b18e2b97bb6d",
        "label_set_sha256": "0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e",
        "prefix": "R",
    },
}
LABEL_GIT_BLOBS = {
    "D3-A2": "627e1547530e254c6519c3e553ab9c77a1a5347c",
    "D3-A3": "1a6d7fa06c5e48e4ae3301a27b696feae6d6a833",
}
MAPPING_HASHES = {
    "D3-A2": "ea85b0c00fc5741bb4d964d48e8f747c9100b5df65141dc214386d65ac49a320",
    "D3-A3": "b30c53d62c721e5bc5a8a657409b427a2341c1e28982bac29efc04dcf8dc9e9a",
}
UTILITY = {"reject": 0, "borderline": 1, "accept": 2}
BOOTSTRAP_SEED = 2026092301
BOOTSTRAP_RESAMPLES = 10000


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def git_blob(repo_root: Path, path: Path | str) -> str:
    p = Path(path)
    if not p.is_absolute():
        p = Path(repo_root) / p
    cp = subprocess.run(
        ["git", "-C", str(repo_root), "hash-object", str(p)],
        capture_output=True, text=True, timeout=30, check=True,
    )
    return cp.stdout.strip()


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def validate_active_authorization(
    auth: Mapping[str, object], *, evaluator_blob: str, launcher_blob: str
) -> None:
    if auth.get("stage") != AUTH_STAGE:
        raise RuntimeError("evaluation authorization stage mismatch")
    if auth.get("authorization_token") != AUTH_TOKEN:
        raise RuntimeError("evaluation authorization token mismatch")
    gov = auth.get("governance")
    if not isinstance(gov, Mapping):
        raise RuntimeError("evaluation governance missing")
    if gov.get("evaluation_scope_authorized") is not True:
        raise RuntimeError("evaluation scope inactive")
    if gov.get("evaluation_execution_authorized") is not True:
        raise RuntimeError("evaluation execution inactive")
    if auth.get("evaluator_blob") != evaluator_blob:
        raise RuntimeError("evaluator blob mismatch")
    if auth.get("launcher_blob") != launcher_blob:
        raise RuntimeError("launcher blob mismatch")
    if gov.get("fresh_validation_authorized") is not False:
        raise RuntimeError("fresh validation boundary opened")
    if gov.get("threshold_product_risk_authorized") is not False:
        raise RuntimeError("threshold/product-risk boundary opened")
    if gov.get("holdout_access_authorized") is not False or gov.get("holdout100") != "SEALED":
        raise RuntimeError("holdout boundary opened")


def validate_score_planes(score_root: Path) -> dict[str, list[dict[str, str]]]:
    planes = {}
    reference_order = None
    reference_identity = None
    for arm in ("A", "B", "C", "CONTROL"):
        path = Path(score_root) / PLANE_FILES[arm]
        if sha256_file(path) != PLANE_HASHES[arm]:
            raise RuntimeError(f"{arm} frozen score-plane SHA mismatch")
        rows = read_csv(path)
        if len(rows) != 200:
            raise RuntimeError(f"{arm} row count != 200")
        ids = [r["case_id"] for r in rows]
        if len(set(ids)) != 200:
            raise RuntimeError(f"{arm} duplicate case_id")
        identity = [(r["case_id"], r["cohort"], r["object_id"]) for r in rows]
        if reference_order is None:
            reference_order = ids
            reference_identity = identity
        elif ids != reference_order or identity != reference_identity:
            raise RuntimeError(f"{arm} case identity/order mismatch")
        for r in rows:
            s = float(r["score"])
            if not math.isfinite(s):
                raise RuntimeError(f"{arm} non-finite score")
        planes[arm] = rows
    return planes


def label_set_digest(rows: Sequence[tuple[str, str]]) -> str:
    payload = "".join(f"{rid}\0{lab}\n" for rid, lab in rows).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_labels(path: Path, cohort: str, *, enforce_frozen_hash: bool = True) -> dict[str, int]:
    spec = LABEL_SPECS[cohort]
    if enforce_frozen_hash and sha256_file(path) != spec["raw_sha256"]:
        raise RuntimeError(f"{cohort} labels raw SHA mismatch")
    rows = read_csv(path)
    expected_ids = [f"{spec['prefix']}{i:03d}" for i in range(1, 101)]
    if len(rows) != 100 or list(rows[0].keys()) != ["review_id", "review_label"]:
        raise RuntimeError(f"{cohort} label schema/count mismatch")
    pairs = [(r["review_id"].strip(), r["review_label"].strip()) for r in rows]
    if [x[0] for x in pairs] != expected_ids or len({x[0] for x in pairs}) != 100:
        raise RuntimeError(f"{cohort} label IDs/order mismatch")
    if any(lab not in UTILITY for _, lab in pairs):
        raise RuntimeError(f"{cohort} invalid label")
    if enforce_frozen_hash and label_set_digest(pairs) != spec["label_set_sha256"]:
        raise RuntimeError(f"{cohort} label-set digest mismatch")
    return {rid: UTILITY[lab] for rid, lab in pairs}


def _mapping_rows(mapping_obj: Mapping[str, object]) -> list[Mapping[str, object]]:
    rows = mapping_obj.get("cases")
    if isinstance(rows, list):
        return rows
    rows = mapping_obj.get("mapping")
    if isinstance(rows, list):
        return rows
    raise RuntimeError("private mapping rows missing")


def load_mapping(path: Path, cohort: str, *, enforce_frozen_hash: bool = True) -> dict[str, str]:
    if enforce_frozen_hash and sha256_file(path) != MAPPING_HASHES[cohort]:
        raise RuntimeError(f"{cohort} private mapping SHA mismatch")
    obj = read_json(path)
    rows = _mapping_rows(obj)
    if len(rows) != 100:
        raise RuntimeError(f"{cohort} mapping row count != 100")
    out = {}
    for row in rows:
        rid = str(row.get("review_id", ""))
        cid = str(row.get("case_id", ""))
        if not rid or not cid or rid in out:
            raise RuntimeError(f"{cohort} invalid mapping identity")
        out[rid] = cid
    if len(out) != 100 or len(set(out.values())) != 100:
        raise RuntimeError(f"{cohort} mapping is not bijective")
    return out


def join_utilities(
    plane_rows: Sequence[Mapping[str, str]],
    *,
    labels_by_cohort: Mapping[str, Mapping[str, int]],
    mappings_by_cohort: Mapping[str, Mapping[str, str]],
) -> list[dict[str, object]]:
    case_utility: dict[tuple[str, str], int] = {}
    for cohort in ("D3-A2", "D3-A3"):
        labels = labels_by_cohort[cohort]
        mapping = mappings_by_cohort[cohort]
        if set(labels) != set(mapping):
            raise RuntimeError(f"{cohort} label/mapping opaque-ID set mismatch")
        for rid, utility in labels.items():
            key = (cohort, mapping[rid])
            if key in case_utility:
                raise RuntimeError("duplicate mapped case")
            case_utility[key] = int(utility)

    joined = []
    for row in plane_rows:
        key = (str(row["cohort"]), str(row["case_id"]))
        if key not in case_utility:
            raise RuntimeError(f"score case missing mapped utility: {key}")
        joined.append({
            "case_id": str(row["case_id"]),
            "cohort": str(row["cohort"]),
            "object_id": str(row["object_id"]),
            "cluster_id": f"{row['cohort']}::{row['object_id']}",
            "score": float(row["score"]),
            "utility": case_utility[key],
        })
    if len(joined) != 200 or len(case_utility) != 200:
        raise RuntimeError("exact200 label join mismatch")
    return joined


def ordinal_concordance(
    rows: Sequence[Mapping[str, object]],
    *,
    relation: str,
    cluster_weights: Mapping[str, int] | None = None,
) -> tuple[float, float]:
    if relation not in {"cross", "same"}:
        raise ValueError("relation must be cross or same")
    num = 0.0
    den = 0.0
    for i in range(len(rows)):
        a = rows[i]
        ca = str(a["cluster_id"])
        wa = 1 if cluster_weights is None else int(cluster_weights.get(ca, 0))
        if wa <= 0:
            continue
        for j in range(i + 1, len(rows)):
            b = rows[j]
            cb = str(b["cluster_id"])
            if relation == "cross" and ca == cb:
                continue
            if relation == "same" and ca != cb:
                continue
            ua, ub = int(a["utility"]), int(b["utility"])
            if ua == ub:
                continue
            wb = 1 if cluster_weights is None else int(cluster_weights.get(cb, 0))
            if wb <= 0:
                continue
            weight = float(wa * wb)
            sa, sb = float(a["score"]), float(b["score"])
            dscore = sa - sb
            dutility = ua - ub
            if dscore == 0.0:
                contribution = 0.5
            elif dscore * dutility > 0:
                contribution = 1.0
            else:
                contribution = 0.0
            num += weight * contribution
            den += weight
    if den <= 0.0:
        raise RuntimeError(f"zero eligible {relation}-object pair denominator")
    return num / den, den


def cluster_order(rows: Sequence[Mapping[str, object]]) -> list[str]:
    out = []
    for r in rows:
        c = str(r["cluster_id"])
        if c not in out:
            out.append(c)
    if len(out) != 20:
        raise RuntimeError("expected exactly 20 original clusters")
    return out


def cross_cluster_pair_matrices(
    rows: Sequence[Mapping[str, object]],
    clusters: Sequence[str],
) -> tuple[np.ndarray, np.ndarray]:
    idx = {c: i for i, c in enumerate(clusters)}
    if len(idx) != len(clusters):
        raise ValueError("duplicate cluster identity")
    num = np.zeros((len(clusters), len(clusters)), dtype=np.float64)
    den = np.zeros_like(num)
    for i in range(len(rows)):
        a = rows[i]
        ca = idx[str(a["cluster_id"])]
        for j in range(i + 1, len(rows)):
            b = rows[j]
            cb = idx[str(b["cluster_id"])]
            if ca == cb:
                continue
            ua, ub = int(a["utility"]), int(b["utility"])
            if ua == ub:
                continue
            sa, sb = float(a["score"]), float(b["score"])
            dscore = sa - sb
            dutility = ua - ub
            if dscore == 0.0:
                contribution = 0.5
            elif dscore * dutility > 0:
                contribution = 1.0
            else:
                contribution = 0.0
            lo, hi = (ca, cb) if ca < cb else (cb, ca)
            num[lo, hi] += contribution
            den[lo, hi] += 1.0
    return num, den


def weighted_cross_from_counts(
    pair_num: np.ndarray,
    pair_den: np.ndarray,
    counts: np.ndarray,
) -> np.ndarray:
    counts = np.asarray(counts, dtype=np.float64)
    if counts.ndim == 1:
        counts = counts[None, :]
    if counts.ndim != 2:
        raise ValueError("counts must be 1D or 2D")
    if pair_num.shape != pair_den.shape or pair_num.shape != (counts.shape[1], counts.shape[1]):
        raise ValueError("cluster-pair matrix shape mismatch")
    # Only the strict upper triangle is populated. The product outer weights
    # preserve original cluster identity and assign multiplicity w_i*w_j.
    numer = np.einsum("bi,ij,bj->b", counts, pair_num, counts, optimize=True)
    denom = np.einsum("bi,ij,bj->b", counts, pair_den, counts, optimize=True)
    if np.any(denom <= 0.0):
        raise RuntimeError("zero eligible cross-object pair denominator in bootstrap replicate")
    return numer / denom


def weighted_bootstrap_deltas(
    arm_rows: Sequence[Mapping[str, object]],
    control_rows: Sequence[Mapping[str, object]],
    *,
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> np.ndarray:
    if [(r["case_id"], r["cluster_id"], r["utility"]) for r in arm_rows] != [
        (r["case_id"], r["cluster_id"], r["utility"]) for r in control_rows
    ]:
        raise RuntimeError("paired arm/control identity or utility mismatch")
    clusters = cluster_order(arm_rows)
    arm_num, arm_den = cross_cluster_pair_matrices(arm_rows, clusters)
    ctrl_num, ctrl_den = cross_cluster_pair_matrices(control_rows, clusters)
    if not np.array_equal(arm_den, ctrl_den):
        raise RuntimeError("arm/control cross eligible-pair structure mismatch")

    rng = np.random.Generator(np.random.PCG64(seed))
    draws = rng.integers(0, len(clusters), size=(resamples, len(clusters)))
    counts = np.zeros((resamples, len(clusters)), dtype=np.int64)
    for c in range(len(clusters)):
        counts[:, c] = np.sum(draws == c, axis=1)

    ca = weighted_cross_from_counts(arm_num, arm_den, counts)
    cc = weighted_cross_from_counts(ctrl_num, ctrl_den, counts)
    return ca - cc

def percentile_ci(delta: np.ndarray) -> tuple[float, float]:
    q = np.quantile(np.asarray(delta, dtype=np.float64), [0.025, 0.975], method="linear")
    return float(q[0]), float(q[1])


def subset(rows: Sequence[Mapping[str, object]], cohort: str) -> list[Mapping[str, object]]:
    return [r for r in rows if r["cohort"] == cohort]


def evaluate_arm(
    arm_rows: Sequence[Mapping[str, object]],
    control_rows: Sequence[Mapping[str, object]],
    *,
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> dict[str, object]:
    c_arm, eligible_cross = ordinal_concordance(arm_rows, relation="cross")
    c_ctrl, eligible_cross_ctrl = ordinal_concordance(control_rows, relation="cross")
    if eligible_cross != eligible_cross_ctrl:
        raise RuntimeError("arm/control cross eligible denominator mismatch")
    delta = c_arm - c_ctrl

    same_arm, eligible_same = ordinal_concordance(arm_rows, relation="same")
    same_ctrl, eligible_same_ctrl = ordinal_concordance(control_rows, relation="same")
    if eligible_same != eligible_same_ctrl:
        raise RuntimeError("arm/control same eligible denominator mismatch")

    cohort_metrics = {}
    for cohort in ("D3-A2", "D3-A3"):
        aa = subset(arm_rows, cohort)
        cc = subset(control_rows, cohort)
        ca, dena = ordinal_concordance(aa, relation="cross")
        c0, den0 = ordinal_concordance(cc, relation="cross")
        if dena != den0:
            raise RuntimeError(f"{cohort} arm/control denominator mismatch")
        cohort_metrics[cohort] = {
            "c_cross_arm": ca,
            "c_cross_control": c0,
            "delta": ca - c0,
            "eligible_pairs": dena,
        }

    boot = weighted_bootstrap_deltas(
        arm_rows, control_rows, resamples=resamples, seed=seed
    )
    lo, hi = percentile_ci(boot)
    gates = {
        "B2-G1": True,
        "B2-G2": c_arm > 0.5,
        "B2-G3": delta >= 0.05,
        "B2-G4": lo > 0.0,
        "B2-G5": (
            cohort_metrics["D3-A2"]["delta"] > 0.0
            and cohort_metrics["D3-A3"]["delta"] > 0.0
        ),
        "B2-G6": same_arm >= same_ctrl - 0.05,
    }
    return {
        "c_cross_arm": c_arm,
        "c_cross_control": c_ctrl,
        "delta": delta,
        "eligible_cross_pairs": eligible_cross,
        "bootstrap": {
            "resamples": resamples,
            "seed": seed,
            "ci95_lower": lo,
            "ci95_upper": hi,
        },
        "cohorts": cohort_metrics,
        "c_same_arm": same_arm,
        "c_same_control": same_ctrl,
        "eligible_same_pairs": eligible_same,
        "gates": gates,
        "survives": all(gates.values()),
    }


def select_survivor(results: Mapping[str, Mapping[str, object]]) -> dict[str, object]:
    survivors = [a for a in ("A", "B", "C") if bool(results[a]["survives"])]
    if not survivors:
        return {
            "verdict": "D3_B2_REPRESENTATION_COMPLEMENTARITY_NOT_SUPPORTED",
            "survivor": None,
        }
    if len(survivors) == 1:
        return {"verdict": "D3_B2_DEVELOPMENT_SURVIVOR_SELECTED", "survivor": survivors[0]}

    complexity = {"A": 0, "B": 1, "C": 2}
    survivors.sort(
        key=lambda a: (
            -float(results[a]["c_cross_arm"]),
            -float(results[a]["bootstrap"]["ci95_lower"]),
            complexity[a],
        )
    )
    return {"verdict": "D3_B2_DEVELOPMENT_SURVIVOR_SELECTED", "survivor": survivors[0]}


def execute(args) -> int:
    repo = Path(args.repo_root).resolve()
    auth_path = Path(args.authorization)
    auth = read_json(auth_path)

    evaluator_blob = git_blob(repo, Path(__file__).resolve())
    launcher_path = Path(args.launcher_path)
    if not launcher_path.is_absolute():
        launcher_path = repo / launcher_path
    launcher_blob = git_blob(repo, launcher_path)

    # Critical boundary: this must pass before score-plane opening, label opening,
    # private-mapping opening, or metric computation.
    validate_active_authorization(
        auth, evaluator_blob=evaluator_blob, launcher_blob=launcher_blob
    )
    if auth.get("scope_lock_blob") != AUTH_CONTRACT_BLOB:
        raise RuntimeError("evaluation scope-lock blob mismatch")

    planes = validate_score_planes(Path(args.score_root))

    d3a2_labels_path = Path(args.d3a2_labels)
    if not d3a2_labels_path.is_absolute():
        d3a2_labels_path = repo / d3a2_labels_path
    d3a3_labels_path = Path(args.d3a3_labels)
    if not d3a3_labels_path.is_absolute():
        d3a3_labels_path = repo / d3a3_labels_path
    if git_blob(repo, d3a2_labels_path) != LABEL_GIT_BLOBS["D3-A2"]:
        raise RuntimeError("D3-A2 label Git blob mismatch")
    if git_blob(repo, d3a3_labels_path) != LABEL_GIT_BLOBS["D3-A3"]:
        raise RuntimeError("D3-A3 label Git blob mismatch")

    labels = {
        "D3-A2": load_labels(d3a2_labels_path, "D3-A2"),
        "D3-A3": load_labels(d3a3_labels_path, "D3-A3"),
    }
    mappings = {
        "D3-A2": load_mapping(Path(args.d3a2_mapping), "D3-A2"),
        "D3-A3": load_mapping(Path(args.d3a3_mapping), "D3-A3"),
    }

    joined = {}
    for arm in ("A", "B", "C", "CONTROL"):
        joined[arm] = join_utilities(
            planes[arm], labels_by_cohort=labels, mappings_by_cohort=mappings
        )

    results = {}
    for arm in ("A", "B", "C"):
        results[arm] = evaluate_arm(joined[arm], joined["CONTROL"])
    selection = select_survivor(results)

    output = {
        "stage": STAGE,
        "status": "COMPLETE",
        "results": results,
        "selection": selection,
        "spent_development_only": True,
        "fresh_validation_performed": False,
        "threshold_product_risk_performed": False,
        "holdout100": "SEALED",
    }
    out = Path(args.out)
    if out.exists():
        raise RuntimeError(f"evaluation output already exists: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((json.dumps(output, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(json.dumps(output, indent=2, sort_keys=True))
    print(f"PRIMARY ARTIFACT : {out.resolve()}")
    print(f"SHA256           : {sha256_file(out)}")
    print(f"UPLOAD THIS FILE : {out.resolve()}")
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description="D3-B2 exact post-freeze spent-development evaluator")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--authorization", required=True)
    ap.add_argument("--launcher-path", default="ops/windows/r2_10_d3_a3/d3_b2_evaluate.ps1")
    ap.add_argument("--score-root", default=r"D:\I2A\r2_10_d3_b2_spent")
    ap.add_argument("--d3a2-labels", default="evidence/r2_10_d3_a2_assistant_review_diagnostic.csv")
    ap.add_argument("--d3a2-mapping", default=r"D:\I2A\r2_10_d3_a2_private\private_mapping.json")
    ap.add_argument("--d3a3-labels", default="evidence/r2_10/d3/a3/d3_a3_primary_review_labels.csv")
    ap.add_argument("--d3a3-mapping", default=r"D:\I2A\r2_10_d3_a3_review_package\private\private_mapping.json")
    ap.add_argument("--out", default=r"D:\I2A\r2_10_d3_b2_evaluation\d3_b2_evaluation_result.json")
    return ap


if __name__ == "__main__":
    raise SystemExit(execute(build_parser().parse_args()))
