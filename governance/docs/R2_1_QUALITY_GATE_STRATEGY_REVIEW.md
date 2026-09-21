# R2.1 Quality-Gate Strategy Review

## Verdict

**The current high M0 validation AUC must not be interpreted as a production-ready or object-invariant quality gate.**

No new feature family was introduced and `holdout100` was not accessed.

## Reproduced facts

```text
M0 calibration AUC           0.7885
M0 validation AUC            0.8846
M0 calibration LOOO AUC      0.6891
Mixed-object-fold macro AUC  0.6270
```

Validation pair decomposition:

```text
within-object AUC    0.7879
within pairs         33
cross-object AUC     0.8987
cross pairs          227
cross-pair fraction  0.873
```

LOOO pair decomposition:

```text
within-object AUC    0.7547
cross-object AUC     0.6852
cross-pair fraction  0.943
```

## Why validation AUC looks high

The fixed five-object validation split is strongly composition-dependent. **87.3% of positive-vs-negative validation pairs are cross-object pairs**, and those cross-object pairs have AUC 0.8987.

The validation objects line up favorably with the learned score:

- `004_sugar_box`: 1 accept / 7 reject, mean M0 score 0.104
- `037_scissors`: 0 / 6, mean score 0.149
- `008_pudding_box`: 3 / 4, mean score 0.307
- `012_strawberry`: 5 / 2, mean score 0.503
- `018_plum`: 4 / 1, mean score 0.595

So the pooled validation AUC benefits substantially from between-object ordering.

The calibration LOOO audit exposes weaker transfer to unseen object identity:

```text
LOOO cross-object AUC  0.6852
mixed-fold macro AUC   0.6270
```

Concrete mixed-label held-out failures:

- `013_apple`: AUC 0.50
- `016_pear`: AUC 0.00
- `048_hammer`: AUC 0.17

Other objects do well, so the issue is not a single universally bad M0. The relationship is **object/morphology-conditioned**.

## Aggregate metric direction is not invariant

In calibration:

```text
                    ACCEPT      REJECT
median Chamfer      0.1459      0.0755
median p95          0.3278      0.1918
median F@0.05       0.3341      0.4565
median F@0.10       0.4972      0.7434
```

In validation:

```text
                    ACCEPT      REJECT
median Chamfer      0.1798      0.0702
median p95          0.3772      0.1963
median F@0.05       0.2378      0.4469
median F@0.10       0.3493      0.7550
```

Aggregated human accepts therefore often have *worse* GT surface-distance metrics than rejects. This is evidence that the metrics encode object morphology / reconstruction difficulty as well as utility.

M0 does not receive `object_id` explicitly, but the metric vector can act as a morphology/difficulty proxy.

## Collinearity

The four M0 inputs are strongly correlated.

Approximate VIF:

```text
Chamfer   26.99
p95       14.74
F@0.05     6.29
F@0.10    14.34
```

The fitted standardized coefficient signs must therefore not be read as stable physical effects.

## Operational issue: M0 is not deployable

M0 requires GT-mesh-dependent metrics:

- Chamfer
- p95
- F-score

A production user provides an image, **not a ground-truth mesh**.

Therefore, even if M0 generalized better, it could only serve as an **offline research oracle / benchmark / error-analysis signal**. It cannot be the final production quality gate.

## Strategy decision

1. **Do not freeze M0 as the production gate.** Keep it as an offline research oracle.
2. **R2.1-A silhouette remains CLOSED / FAIL.**
3. **R2.1-B part-topology remains INCONCLUSIVE and is not promoted.**
4. **Do not open another feature family yet.**
5. Redesign the quality-gate target and evaluation contract before more feature search.
6. A production candidate must use only signals observable at inference time.
7. Object-group generalization must become a first-class selection gate, not a secondary diagnostic.
8. Keep an abstain / borderline region rather than forcing every sample into accept/reject.
9. `holdout100` remains SEALED.

## Next scientific task

The next task is **quality-gate target/evaluation redesign**, not another metric experiment.

It must freeze:

- which signals are offline-oracle-only;
- which signals are production-observable;
- primary group-generalization criterion;
- secondary fixed-validation criterion;
- abstain/borderline policy;
- operating-point selection rule;
- exact prerequisites for opening `holdout100`.

Only after that contract is frozen should a new production-observable candidate be tested.
