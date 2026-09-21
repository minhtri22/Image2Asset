# Image2Asset Repository Governance v2

Status: ACTIVE FOR REPOSITORY LAYOUT MIGRATION

Purpose: keep scientific governance strict without turning repository root into an execution log.

Root cleanliness invariant after migration:

    .github/
    evidence/
    governance/
    ops/
    research/
    tools/          optional
    .gitignore
    GOVERNANCE.md
    PROJECT_STATE.json
    README.md

No stage directory, RUN_*.ps1 file, result JSON/CSV/ZIP, lineage file, large manifest, or historical execution artifact may be created at repository root.

Layout:
- research/current/ = only active research program
- research/archive/ = historical stage source trees
- research/inputs/ = repository-managed inputs
- governance/contracts/ = contracts
- governance/docs/ = protocols and decisions
- governance/lineage/ = append-only lineage
- governance/legacy/ = superseded monolithic control files
- governance/migrations/ = layout migration evidence
- evidence/ = runtime/scientific evidence grouped by study
- ops/windows/ = active Windows entrypoints
- ops/windows/archive/ = historical Windows entrypoints

Stage identity is metadata, not permission to create another root directory.

Evidence rule: runtime result files never go to repository root.

Atomic transition rule: one scientific transition normally produces one atomic governance commit. Separate commits are reserved for materially distinct specification/lock, execution, and adjudication events.

Archive rule: historical source trees are records, not the active execution surface. Preserve their content byte-for-byte during layout migration. Historical path references are resolved through the migration path map instead of rewriting frozen documents.

Active path rebind rule: only the minimum active operational files may be edited during migration. Every other moved tracked file must retain its Git blob identity.

REPO-GOV-V2 migration is technical governance only. It must not change hypotheses, cohort membership/order, reviewer rubric, labels, scores, thresholds, risk policy, or holdout state.

The migration must run on a dedicated branch, verify the pre-migration D3-A3.5 zero-review QA PASS, rerun equivalent QA after migration, and leave holdout100 SEALED.

No A3.6 scientific execution is authorized by repository cleanup.

Local-runtime preservation rule: untracked historical experiment outputs may be moved into `evidence/local/legacy-root/` only after deterministic classification and SHA-256 inventory. They remain local/ignored unless a later scientific governance decision explicitly promotes them. Unknown untracked files must stop migration rather than being deleted or silently ignored.
