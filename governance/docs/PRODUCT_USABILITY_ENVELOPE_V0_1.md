# PRODUCT_USABILITY_ENVELOPE_V0_1

Date: 2026-09-25

Purpose: map the practical usability envelope of the frozen Image2Asset MVP v0.1 without introducing new research dependencies.

## Isolation rule

This benchmark is Image2Asset-only.

CQG, NEXUS, ArcLLM, and other research-only outputs MUST NOT alter routing, generation, repair, scoring, or adjudication in this benchmark.

## Cohort

Exactly 10 product-calibration slots:

- 7 CORE_ENVELOPE historical/spent object images already present on the workstation;
- 1 existing Boxer/Ramzer character challenge;
- 2 additional user-supplied existing character-like PNGs.

No web search and no newly generated benchmark images are required.

The three character-like cases are NON_BLOCKING_CHARACTER_CHALLENGE. Their failures define the current boundary but do not invalidate the object MVP.

## Core object set

1. Windex bottle — compound hard surface
2. Foam brick — simple hard surface
3. Fork — thin structure
4. Padlock — hole/cavity
5. Adjustable wrench — open tool geometry
6. Large clamp — thin/open tool geometry
7. Chain — linked thin-structure stress

All are selected from already-spent Image2Asset material and carry fixed source SHA-256 provenance.

## Product observations only

For each case record:

- pipeline success/fail;
- final decision;
- generation/runtime;
- UAT verdict: USABLE / USABLE_WITH_MINOR_DEFECTS / NOT_USABLE;
- dominant visible defect;
- Smart Mesh visual effect: HELPED / NEUTRAL / HARMED / NOT_APPLICABLE.

No exact20 claim, no holdout access, and no scientific generalization.

## Incremental execution

The runner is resumable by slot. Completed valid cases are reused.

Therefore it is valid to run the currently available 8 cases first. When the two additional character images are placed in:

D:\I2A\product_ns_v1\usability_envelope_v0_1\character_inputs

rerun the same launcher; completed slots are reused and only missing character slots need execution.

## Run

PowerShell:

Set-Location "D:\WORK\RESEARCH\7.Image2Asset\Image2Asset"
git pull --ff-only origin research/product-north-star-v1
powershell -NoProfile -ExecutionPolicy Bypass -File ".\ops\windows\product_north_star_v1\run_usability_envelope_v0_1.ps1"

Preflight only:

powershell -NoProfile -ExecutionPolicy Bypass -File ".\ops\windows\product_north_star_v1\run_usability_envelope_v0_1.ps1" -PreflightOnly

Primary outputs:

- D:\I2A\product_ns_v1\usability_envelope_v0_1\PRODUCT_USABILITY_ENVELOPE_V0_1_SUMMARY.json
- D:\I2A\product_ns_v1\usability_envelope_v0_1\PRODUCT_USABILITY_ENVELOPE_V0_1_UAT.csv

After visual UAT is filled, run summarize_usability_envelope_v0_1.py to create the final UAT summary.

## UAT progression policy

Visual UAT is **ADVISORY / NON-BLOCKING** for continued MVP productization.

The 10-case envelope exists to map the practical usability boundary and prioritize defects. It is not a hard release gate and does not freeze product iteration.

Rules:

- incomplete UAT rows do not block continued MVP work;
- a `NOT_USABLE` result records a boundary/defect and does not by itself stop MVP progression;
- the three character challenge cases remain explicitly non-blocking;
- core-case visual failures should influence prioritization and may trigger targeted repair/generator work, but do not automatically invalidate the already-proven end-to-end MVP path;
- only a newly observed systemic integrity failure that makes the product path unsafe or nonfunctional should be treated as a true blocker;
- UAT may be completed incrementally in parallel with product hardening.

Therefore the next MVP phase may proceed while manual visual review continues.

## Completed advisory UAT

The 10-case manual UAT is complete and recorded as advisory evidence.

Result:
- 1 USABLE;
- 2 USABLE_WITH_MINOR_DEFECTS;
- 7 NOT_USABLE;
- core usable-or-minor: 3/7;
- character challenge not usable: 3/3, non-blocking;
- Smart Mesh visual effect: 7 NEUTRAL, 3 NOT_APPLICABLE, 0 HARMED.

The findings are transferred to the product backlog. MVP progression remains authorized.
