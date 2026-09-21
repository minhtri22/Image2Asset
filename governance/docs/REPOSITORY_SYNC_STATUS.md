# Repository Sync Status

This Git repository was bootstrapped from the audited **R2.1-B v2.2.0** package.

## What is canonical in Git

- current R2.1-B source and tests;
- frozen small calibration/review inputs required to execute R2.1-B;
- QA and experimental plan;
- append-only `lineage.md` summarizing the research chronology available at bootstrap.

The two frozen CSV inputs are intentionally compact execution snapshots:

- `inputs/FROZEN_REVIEW_LABELS_METRICS.csv` preserves the review ID, case ID, split, object identity, four baseline metrics, and frozen label. Human review notes are omitted because R2.1-B code does not consume them.
- `inputs/R2_1_A_D_MULTIVIEW_FEATURES_FROZEN.csv` preserves review ID, case ID, and the frozen `mv_best_direction`. Other A.d diagnostic columns are omitted because R2.1-B only consumes the frozen direction.

This compaction does not change the R2.1-B computation or verdict gate.

## What is not reconstructed into Git history

Earlier implementation packages and large run artifacts were not replayed into historical Git commits because their complete source snapshots are not all available in the current synchronized workspace.

The project owner's workstation remains the backup for historical run ZIPs, datasets, GLBs, model caches, full review notes, and other large evidence.

Git history therefore starts at the R2.1-B bootstrap. Earlier findings are represented as lineage/evidence context, not fabricated historical source commits.

Do not rewrite earlier findings in `lineage.md`. Future changes should be normal Git commits from this baseline forward.

`holdout100` remains sealed.
