# R2.10-D3-A2 — Review Contamination Formal Stop

Date: 2026-09-21

Status: **FORMAL STOP — EXACT100 CONFIRMATORY REVIEW INVALIDATED**

## Trigger

The frozen D3-A2 integrity contract states that a case is fatally contaminated if a historical review label linked to that case is seen before the primary label is frozen, and that any contaminated case prevents exact100 label-integrity PASS.

During Phase R, before a canonical primary label artifact was frozen:

1. the project owner disclosed that H001..H020 had already been labeled `reject`;
2. the assistant then performed review of the same H001..H020 and later H001..H100;
3. assistant judgments were then disclosed back to the project owner.

Therefore the reviewer streams are no longer independent for the current exact100 cohort.

## Adjudication

```text
D3_A2_EXACT100_PRIMARY_REVIEW_INVALIDATED_BY_CASE_SPECIFIC_CROSS_REVIEW_EXPOSURE
```

This is not a reconstruction-quality FAIL and it is not a candidate PASS/FAIL. It is a **review-integrity failure**.

The current cohort may not be silently repaired by choosing the human or assistant label stream after seeing their outcomes.

## Diagnostic preservation

The assistant's complete blinded visual review is preserved only as diagnostic evidence:

```text
accept       7
borderline  17
reject      76
total      100
```

Raw diagnostic CSV SHA-256:

```text
27d8f7146d8b99548c786b4cc8b62d01e453d6bfbc6b8f7c54f2ad09dab20e38
```

Diagnostic label-set SHA-256:

```text
6f1faed4f9381b05b6a320d5b07622f5e779f8d70c4fbfdf9572e806aafdf72d
```

These labels must not be represented as the canonical D3-A2 primary label artifact and must not unlock D3-B.

## Governance consequence

- Phase R is closed/stopped.
- Phase L label canonicalization is not authorized.
- D3-B discrimination is not authorized.
- threshold/risk evaluation remains unauthorized.
- `holdout100` remains **SEALED**.

## Next valid scientific step

Open a new **specification-only D3-A3 reviewer-modality reset**.

Before any new case is exposed:

- freeze reviewer modality;
- freeze evidence presentation;
- freeze contamination rules;
- bind a genuinely fresh non-holdout cohort;
- preserve the current holdout;
- run zero-review QA.

Only then may a new primary review execute.
