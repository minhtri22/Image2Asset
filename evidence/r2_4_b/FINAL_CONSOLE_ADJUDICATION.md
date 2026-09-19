# R2.4-B final console adjudication

Date: 2026-09-19

Candidate:

```text
PO-DINO-MVC-v1
```

Observed final console:

```text
[119/120] R119 score=0.493694 view=d+0+1+0
[120/120] R120 score=0.494890 view=d-1+0-1
LABEL ATTACH PASS 120
{
  "group_discrimination_eligible": false,
  "budget_complete": false,
  "selected_operating_point": null
}
R2.4-B complete
```

Frozen adjudication:

```text
FAIL_GROUP_DISCRIMINATION_GATE
```

This is the first R2.4-B run that reached the frozen R2.2 evaluator.

The exact metric values, confidence intervals, and scorer provenance are not contained in the console excerpt and remain pending ingestion from:

```text
r2_4_b_results/evaluation/QUALITY_GATE_EVAL.json
r2_4_b_results/po_dino_scores_unlabeled.csv.provenance.json
r2_4_b_results/po_dino_scores_unlabeled.csv
r2_4_b_results/po_dino_oof.csv
r2_4_b_results/evaluation/RISK_COVERAGE_FRONTIER.csv
```

Until those files are archived, the gate verdict is final but the detailed evidence package is incomplete.

Governance:

- candidate closed;
- no post-hoc tuning on current labels;
- holdout100 remains sealed.
