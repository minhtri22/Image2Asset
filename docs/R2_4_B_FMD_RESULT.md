# R2.4-B-FMD — Final Diagnostic Result

Date: 2026-09-19

## Status

**DIAGNOSTIC COMPLETE**

Parent candidate `PO-DINO-MVC-v1` remains **CLOSED / FAIL_GROUP_DISCRIMINATION_GATE**.

The FMD stage is diagnostic only and does not create or promote a new production score.

## Extraction integrity

The label-free extraction completed exactly:

```text
120 cases
26 frozen directions per case
3120 per-view rows
labels accessed during extraction = false
holdout accessed = false
```

Model provenance:

```text
model       facebook/dino-vitb16
revision    f010b0593df30cda23c40c5fb62811f21e53f5ec
weights SHA a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e
config SHA  b87c0270b97db085fd82cf114a761fd0f62ae7914fbd407c752a2260646b689c
device      XPU
```

The regenerated max reproduces the archived R2.4-B score exactly:

```text
max absolute difference = 0.0
tolerance               = 1e-6
consistency gate        = PASS
```

## Frozen hypothesis adjudication

### H-FM1 — representation / tested-summary insufficiency

**SUPPORTED**

All five preregistered scalar summaries fail to establish both REJECT discrimination and ordinal concordance above chance by the frozen lower-CI rule.

| Summary | Reject OB-AUC | Reject CI95 | Ordinal | Ordinal CI95 |
|---|---:|---:|---:|---:|
| max | 0.5274 | [0.3945, 0.6350] | 0.5313 | [0.4040, 0.6241] |
| mean | 0.4528 | [0.3203, 0.5826] | 0.4619 | [0.3356, 0.5811] |
| median | 0.4763 | [0.3358, 0.6095] | 0.4776 | [0.3428, 0.5932] |
| q25 | 0.3335 | [0.2345, 0.4321] | 0.3575 | [0.2577, 0.4611] |
| q10 | 0.3543 | [0.2624, 0.4519] | 0.3772 | [0.2810, 0.4737] |

Interpretation is deliberately limited to the **tested DINO patch-similarity view-score summary family**. It is not a universal claim that DINO features contain no useful information.

### H-FM2 — max-view opportunism

**NOT SUPPORTED**

Paired object-cluster bootstrap differences versus max:

```text
median - max
  reject   -0.0511  CI95 [-0.1202,  0.0197]
  ordinal  -0.0537  CI95 [-0.1207,  0.0115]

q25 - max
  reject   -0.1938  CI95 [-0.3151, -0.0524]
  ordinal  -0.1738  CI95 [-0.2715, -0.0465]
```

Median does not show a reliable improvement over max. q25 is significantly worse for both reject discrimination and ordinal concordance.

Therefore the evidence does not support replacing max with a more robust lower-tail aggregator as the explanation/fix.

### H-FM3 — object/morphology confound

**NOT SUPPORTED under the preregistered rule**

Max and median satisfy all three descriptive conditions, but q25 violates the required ordinal within-vs-cross condition:

```text
q25 ordinal within-object = 0.380314
q25 ordinal cross-object  = 0.355536
required: within < cross
observed: within > cross
```

Object identity nevertheless remains a strong descriptive source of score variance for all three summaries:

```text
              eta² object    eta² label
max             0.43355       0.05595
median          0.38001       0.02259
q25             0.51998       0.08712
```

This descriptive object dependence must not be upgraded to the H-FM3 mechanism claim because the frozen conjunction failed.

## Scientific interpretation

The FMD result changes the emphasis of the diagnosis:

1. the failure is not rescued by replacing max with median/q25;
2. max-view opportunism is not supported as the primary mechanism;
3. a strict cross-summary object/morphology-confound mechanism is not supported;
4. the tested DINO nearest-neighbor patch-similarity family itself is insufficient for the reject/ordinal target.

An important architectural property remains to be tested mechanistically: the current `symmetric_patch_nn_cosine` score performs nearest-neighbor matching over foreground patch token sets without retaining patch coordinates in the final matching score. Therefore the score is invariant to a permutation of already-encoded patch-token order. This can discard spatial arrangement information that may matter for structural utility.

## Next scientific step

Do **not** open `PO-DINO-MVC-v2` and do not optimize another aggregator on the same 120 labels.

Next, open a diagnostic-only spatial-correspondence mechanism probe:

- same DINO encoder and frozen per-view renders;
- no new model training;
- extraction remains label-free;
- for each source/render pair, record spatial displacement of the cosine nearest-neighbor matches while preserving the existing score;
- evaluate the diagnostic only after extraction is frozen;
- use the current 120 labels for mechanism testing only, never candidate promotion;
- if spatial correspondence is supported as a missing mechanism, define a new candidate prospectively and require fresh object identities for confirmation;
- otherwise close this patch-correspondence direction and move to a different representation family.

`holdout100` remains SEALED.
