# R2.5-A-SCD — Final Diagnostic Result

Date: 2026-09-19

## Frozen verdict

```text
H-SCD1 — missing spatial-coherence signal = NOT SUPPORTED
```

This is a scientific negative result, not an engineering failure.

The parent cosine score was reproduced exactly for all 120 cases:

```text
max_abs_diff = 0.0
tolerance    = 1e-6
consistency  = PASS
```

## Extraction integrity

The extraction artifact contains exactly 120 rows and preserves the frozen parent best-view for each case.

Provenance:

```text
model_id                 facebook/dino-vitb16
revision                 f010b0593df30cda23c40c5fb62811f21e53f5ec
weights SHA256           a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
config SHA256            b87c0270b97db085fd82cf114a761fd0f62ae7914fbd407c752a2260646b689c
frozen per-view SHA256   31a5d72c6cb3022cda279cff1491b9853725e910271703275758a3d9b4852fcf
device                   XPU
labels during extraction false
holdout accessed         false
```

## Canonical diagnostic metrics

```text
ACCEPT vs non-ACCEPT OB-AUC
point = 0.537561
CI95  = [0.407576, 0.659545]

REJECT vs non-REJECT OB-AUC
point = 0.503894
CI95  = [0.406548, 0.598615]

ordinal object-balanced concordance
point = 0.512717
CI95  = [0.420040, 0.599068]
```

Frozen H-SCD1 support rule required:

```text
REJECT lower CI > 0.5
AND
ordinal lower CI > 0.5
```

Both conditions failed.

Therefore:

```text
H-SCD1 = NOT SUPPORTED
```

## Interpretation

The spatial-coherence diagnostic measured information that the parent unordered cosine score discards, and the negative-control test had already demonstrated that these two measurements are mechanically distinct.

However, on the frozen 120-case development-visible set, that spatial information does not establish reject or ordinal discrimination above chance under the preregistered object-cluster bootstrap rule.

This closes the immediate DINO patch-matching rescue sequence:

```text
R2.4-B parent max scalar           FAIL
R2.4-B-FMD robust aggregators      NOT A RESCUE
R2.5-A-SCD spatial coherence       NOT SUPPORTED
```

No additional spatial penalties, weighted combinations, alternative Procrustes variants, or threshold tuning may be explored on the current 120 labels under this family.

## Scientific consequence

The next step must move to a **different representation family**, not another scoring tweak around the same DINO patch correspondences.

Before opening a new production candidate, perform a representation-family selection review using architectural fit, license, inference feasibility, production observability, and independence from current labels.

The current 120 labels may not be used to rank candidate families during that selection review.

`PO-DINO-MVC-v1` remains CLOSED.

`holdout100` remains SEALED.
