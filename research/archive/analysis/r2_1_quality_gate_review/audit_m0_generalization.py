from __future__ import annotations
import argparse, csv, json
from collections import defaultdict
from pathlib import Path
import numpy as np

BASE = [
    'icp_aligned_chamfer',
    'icp_surface_p95',
    'icp_fscore_0_05',
    'icp_fscore_0_10',
]


def read_rows(path: Path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in BASE:
            r[k] = float(r[k])
        r['y'] = 1 if r['review_label'] == 'accept' else (0 if r['review_label'] == 'reject' else None)
    return rows


def auc(y, score):
    y = np.asarray(y, dtype=int)
    score = np.asarray(score, dtype=float)
    pos = score[y == 1]
    neg = score[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return None
    wins = 0.0
    n = 0
    for a in pos:
        for b in neg:
            wins += 1.0 if a > b else (0.5 if a == b else 0.0)
            n += 1
    return wins / n


def fit_logistic(rows, l2=1.0, max_iter=100):
    X = np.asarray([[r[k] for k in BASE] for r in rows], dtype=float)
    y = np.asarray([r['y'] for r in rows], dtype=float)
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd < 1e-9] = 1.0
    Z = (X - mu) / sd
    A = np.c_[np.ones(len(Z)), Z]
    w = np.zeros(A.shape[1])
    reg = np.eye(A.shape[1]) * l2
    reg[0, 0] = 0.0
    for _ in range(max_iter):
        z = np.clip(A @ w, -30, 30)
        p = 1.0 / (1.0 + np.exp(-z))
        grad = A.T @ (p - y) + reg @ w
        W = p * (1 - p)
        H = A.T @ (A * W[:, None]) + reg + np.eye(A.shape[1]) * 1e-8
        step = np.linalg.solve(H, grad)
        w2 = w - step
        if np.linalg.norm(w2 - w) < 1e-8:
            w = w2
            break
        w = w2
    return {'mean': mu, 'std': sd, 'weights': w}


def predict(model, rows):
    X = np.asarray([[r[k] for k in BASE] for r in rows], dtype=float)
    Z = (X - model['mean']) / model['std']
    z = np.clip(np.c_[np.ones(len(Z)), Z] @ model['weights'], -30, 30)
    return 1.0 / (1.0 + np.exp(-z))


def pair_decomposition(rows, scores):
    within_wins = within_n = cross_wins = cross_n = 0.0
    for i, a in enumerate(rows):
        if a['y'] != 1:
            continue
        for j, b in enumerate(rows):
            if b['y'] != 0:
                continue
            v = 1.0 if scores[i] > scores[j] else (0.5 if scores[i] == scores[j] else 0.0)
            if a['object_id'] == b['object_id']:
                within_wins += v
                within_n += 1
            else:
                cross_wins += v
                cross_n += 1
    total = within_n + cross_n
    return {
        'within_object_auc': within_wins / within_n if within_n else None,
        'within_object_pairs': int(within_n),
        'cross_object_auc': cross_wins / cross_n if cross_n else None,
        'cross_object_pairs': int(cross_n),
        'cross_object_pair_fraction': float(cross_n / total) if total else None,
    }


def object_summary(rows, scores=None):
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[r['object_id']].append((i, r))
    out = []
    for obj in sorted(by):
        items = by[obj]
        rs = [r for _, r in items]
        ys = [r['y'] for r in rs]
        d = {
            'object_id': obj,
            'n': len(rs),
            'accept': int(sum(y == 1 for y in ys)),
            'reject': int(sum(y == 0 for y in ys)),
            'accept_rate': float(sum(ys) / len(ys)),
        }
        if scores is not None:
            sc = [float(scores[i]) for i, _ in items]
            d['mean_score'] = float(np.mean(sc))
            d['within_object_auc'] = auc(ys, sc)
        for k in BASE:
            d['mean_' + k] = float(np.mean([r[k] for r in rs]))
        out.append(d)
    return out


def correlation_and_vif(rows):
    X = np.asarray([[r[k] for k in BASE] for r in rows], dtype=float)
    C = np.corrcoef(X, rowvar=False)
    V = np.linalg.inv(C)
    return C, np.diag(V)


def write_csv(path: Path, rows):
    if not rows:
        return
    keys, seen = [], set()
    for r in rows:
        for k in r:
            if k not in seen:
                seen.add(k)
                keys.append(k)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frozen-table', required=True)
    ap.add_argument('--out-dir', required=True)
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    rows = read_rows(Path(a.frozen_table))
    binary = [r for r in rows if r['y'] is not None]
    cal = [r for r in binary if r['split'] == 'calibration']
    val = [r for r in binary if r['split'] == 'validation']
    assert len(rows) == 120 and len(cal) == 70 and len(val) == 33
    assert not any(r['split'] == 'holdout' for r in rows)

    m0 = fit_logistic(cal)
    cal_s = predict(m0, cal)
    val_s = predict(m0, val)

    lo_rows, lo_scores, folds = [], [], []
    for obj in sorted(set(r['object_id'] for r in cal)):
        tr = [r for r in cal if r['object_id'] != obj]
        te = [r for r in cal if r['object_id'] == obj]
        mm = fit_logistic(tr)
        ss = predict(mm, te)
        lo_rows.extend(te)
        lo_scores.extend(ss.tolist())
        yy = [r['y'] for r in te]
        folds.append({
            'object_id': obj,
            'n': len(te),
            'accept': int(sum(y == 1 for y in yy)),
            'reject': int(sum(y == 0 for y in yy)),
            'fold_auc': auc(yy, ss),
            'mean_oof_score': float(np.mean(ss)),
            'train_accept_rate': float(sum(r['y'] for r in tr) / len(tr)),
        })

    medians = {}
    for split_name, group in [('calibration', cal), ('validation', val)]:
        medians[split_name] = {}
        for lab, yv in [('accept', 1), ('reject', 0)]:
            g = [r for r in group if r['y'] == yv]
            medians[split_name][lab] = {'n': len(g)}
            for k in BASE:
                medians[split_name][lab][k] = float(np.median([r[k] for r in g]))

    C, vif = correlation_and_vif(cal)
    audit = {
        'stage': 'R2.1-QUALITY-GATE-STRATEGY-REVIEW',
        'scope': {
            'reviewed_rows': len(rows),
            'binary_calibration': len(cal),
            'binary_validation': len(val),
            'holdout_used': False,
            'new_feature_family_added': False,
        },
        'm0_reproduction': {
            'calibration_auc': auc([r['y'] for r in cal], cal_s),
            'validation_auc': auc([r['y'] for r in val], val_s),
            'calibration_looo_auc': auc([r['y'] for r in lo_rows], lo_scores),
            'standardized_weights': [float(x) for x in m0['weights']],
        },
        'validation_pair_decomposition': pair_decomposition(val, val_s),
        'looo_pair_decomposition': pair_decomposition(lo_rows, np.asarray(lo_scores)),
        'class_conditional_medians': medians,
        'feature_correlation': C.tolist(),
        'feature_vif': {k: float(vif[i]) for i, k in enumerate(BASE)},
        'root_cause_assessment': {
            'primary': 'object/morphology-conditioned metric-label relationship; pooled validation is dominated by favorable between-object comparisons',
            'secondary': 'global GT metrics are highly collinear and their aggregate direction is not invariant across object identities',
            'operational': 'M0 depends on GT mesh, so it is an offline research diagnostic, not a deployable production quality gate',
        },
        'strategy_decision': {
            'm0_role': 'offline oracle/diagnostic only; do not freeze as production gate',
            'silhouette_role': 'closed; do not promote',
            'part_topology_role': 'inconclusive; do not promote',
            'holdout100': 'remain sealed',
            'next_step': 'redesign quality-gate target/evaluation around object-group generalization and production-observable signals before any holdout opening',
        },
    }
    (out / 'M0_GENERALIZATION_AUDIT.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
    write_csv(out / 'CALIBRATION_LOOO_FOLDS.csv', folds)
    write_csv(out / 'CALIBRATION_OBJECT_SUMMARY.csv', object_summary(cal, cal_s))
    write_csv(out / 'VALIDATION_OBJECT_SUMMARY.csv', object_summary(val, val_s))

    mixed = [f for f in folds if f['fold_auc'] is not None]
    macro_mixed = float(np.mean([f['fold_auc'] for f in mixed]))
    print(json.dumps({
        'cal_auc': audit['m0_reproduction']['calibration_auc'],
        'val_auc': audit['m0_reproduction']['validation_auc'],
        'looo_auc': audit['m0_reproduction']['calibration_looo_auc'],
        'mixed_fold_macro_auc': macro_mixed,
        'validation_cross_pair_fraction': audit['validation_pair_decomposition']['cross_object_pair_fraction'],
        'validation_cross_auc': audit['validation_pair_decomposition']['cross_object_auc'],
        'looo_cross_auc': audit['looo_pair_decomposition']['cross_object_auc'],
    }, indent=2))


if __name__ == '__main__':
    main()
