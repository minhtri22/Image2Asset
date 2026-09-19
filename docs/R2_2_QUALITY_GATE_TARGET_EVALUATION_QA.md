# R2.2 Quality-Gate Target / Evaluation Redesign — QA

## Result

**PASS — protocol and evaluator implementation verified**

Executed before commit:

~~~text
redesign evaluator tests     10/10 PASS
Python syntax/compile              PASS
holdout100 access                    NO
new reconstruction                   NO
new feature family                   NO
GT metric promotion                   NO
~~~

## QA properties covered

The evaluator tests verify:

1. perfect ordinal data gives object-balanced accept AUC = 1
2. perfect ordinal data gives object-balanced reject AUC = 1
3. perfect ordinal data gives ordinal concordance = 1
4. group-discrimination eligibility can PASS when all lower bounds exceed chance
5. missing product risk budgets prevent operating-point selection
6. development evaluation alone can never mark holdout as open-eligible
7. duplicating rows from one object does not change the intended object-balanced result in the controlled fixture
8. one object split across multiple outer folds fails closed
9. borderline remains a distinct target state
10. the evaluator emits a risk/coverage frontier without silently inventing thresholds

## Scientific governance checks

- old fixed validation is explicitly downgraded to development-visible
- random row/view CV is forbidden
- object identity is the bootstrap and CV grouping unit
- M0 is explicitly oracle-only
- fresh confirmation is required before holdout
- no product risk budget is invented from existing data
- holdout prerequisites are machine-readable in the frozen contract

## Scope

This QA validates the target/evaluation protocol and evaluator implementation.

It does **not** claim that any current production-observable candidate passes the redesigned gate.

No new candidate was trained or promoted in this step.
