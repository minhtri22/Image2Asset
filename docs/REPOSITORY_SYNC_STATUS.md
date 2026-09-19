# Repository Sync Status

This Git repository was bootstrapped from the audited **R2.1-B v2.2.0** package.

## What is canonical in Git

- current R2.1-B source and tests;
- frozen small calibration/review inputs required by R2.1-B;
- QA and experimental plan;
- append-only `lineage.md`, containing the research chronology available in the working package.

## What is not reconstructed into Git history

Earlier implementation packages and large run artifacts were not replayed into historical Git commits because their complete source snapshots are not all available in the current workspace.

The project owner's workstation remains the backup for historical run ZIPs, datasets, GLBs, model caches, and other large evidence.

Do not rewrite earlier findings in `lineage.md`. Future changes should be normal Git commits from this baseline forward.

`holdout100` remains sealed.
