# Lean Research Governance — Image2Asset

Effective: 2026-09-22

Scope: personal research workflow for Image2Asset.

## Principle

Keep scientific controls strict; collapse administrative/plumbing controls into resumable macro-stages.

## Scientific boundaries that remain strict

Separate explicit gates remain required for changes that can alter the scientific conclusion:

- dataset/cohort identity;
- model/checkpoint or reconstruction semantics;
- metric/threshold/selection rule;
- reviewer-label exposure;
- outcome-dependent redesign;
- D3-B/D3-C decision rules;
- `holdout100` opening and final confirmation.

## Work that may be combined inside one macro-stage

The following may run as one fail-closed transaction under frozen scientific bindings:

- dependency/environment checks;
- source/artifact hashing;
- deterministic materialization;
- structural file validation;
- checkpoint/resume after timeout/crash;
- no-overwrite deterministic admission;
- post-materialization integrity audit;
- evidence inventory generation.

A plumbing failure does not require a new scientific attempt when all frozen scientific inputs/configuration are unchanged and completed units are hash-verified.

## Long-running jobs

Prefer per-case checkpoint/resume. A global timeout must not force recomputation of already verified deterministic units.

## Repeatability

Do not promote incidental byte-level repeatability into a scientific invariant unless it was part of the frozen scientific contract.

For rendered reviewer evidence, the required scientific invariant is the frozen input/renderer/view semantics plus validated image content. Container-byte identity across independent render invocations is diagnostic unless explicitly preregistered otherwise.

## Formal closes

Use formal close only at major scientific boundaries, including:

- evidence materialization ready;
- review labels frozen;
- D3-B complete;
- D3-C complete;
- final holdout adjudication.

Do not create a separate authorization/close cycle for each hash check, copy step, or environment probe.

## Holdout

`holdout100` remains governed by the strictest policy and must stay sealed until its preregistered prerequisites are satisfied.
