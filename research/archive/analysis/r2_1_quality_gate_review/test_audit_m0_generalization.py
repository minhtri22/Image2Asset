from pathlib import Path
import json, subprocess, sys, tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'inputs' / 'FROZEN_REVIEW_LABELS_METRICS.csv'
SCRIPT = HERE / 'audit_m0_generalization.py'


def close(a, b, tol=1e-12):
    assert abs(a - b) <= tol, (a, b)


def main():
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([
            sys.executable, str(SCRIPT),
            '--frozen-table', str(DATA),
            '--out-dir', td,
        ], capture_output=True, text=True, check=True)
        out = Path(td)
        audit = json.loads((out / 'M0_GENERALIZATION_AUDIT.json').read_text(encoding='utf-8'))
        close(audit['m0_reproduction']['calibration_auc'], 0.7884615384615384)
        close(audit['m0_reproduction']['validation_auc'], 0.8846153846153846)
        close(audit['m0_reproduction']['calibration_looo_auc'], 0.6891025641025641)
        close(audit['validation_pair_decomposition']['cross_object_auc'], 0.8986784140969163)
        close(audit['validation_pair_decomposition']['cross_object_pair_fraction'], 0.8730769230769231)
        close(audit['looo_pair_decomposition']['cross_object_auc'], 0.6851642129105323)
        assert audit['scope']['holdout_used'] is False
        assert audit['scope']['new_feature_family_added'] is False
        assert audit['strategy_decision']['m0_role'].startswith('offline oracle')
        for name in [
            'CALIBRATION_LOOO_FOLDS.csv',
            'CALIBRATION_OBJECT_SUMMARY.csv',
            'VALIDATION_OBJECT_SUMMARY.csv',
        ]:
            assert (out / name).exists(), name
    print('9/9 review self-tests PASS')


if __name__ == '__main__':
    main()
