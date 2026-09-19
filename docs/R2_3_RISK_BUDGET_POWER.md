# R2.3 — Risk-Budget / Confirmation Power Qualification

## Why this step was required

R2.2 intentionally left these unset:

```text
max_publish_error
max_reject_error
min_coverage
```

They are product-risk policy, not quantities that should be tuned from YCB labels.

Before choosing them, the confirmation sample size must be capable of supporting the claim.

For zero observed errors, the one-sided 95% exact upper-bound requirement is:

```text
n >= log(0.05) / log(1 - risk_budget)
```

Required side decisions:

| error budget | zero-error decisions needed |
|---:|---:|
| 20% | 14 |
| 15% | 19 |
| 10% | 29 |
| 8% | 36 |
| 5% | 59 |
| 3% | 99 |
| 2% | 149 |
| 1% | 299 |

## Finding

A policy of:

```text
max_publish_error = 5%
max_reject_error  = 10%
min_coverage      = 50%
```

needs, even in the best zero-error case:

```text
>=59 publish decisions
>=29 reject decisions
>=88 total automated side decisions
```

The old fresh-confirmation design had only 100 cases. At 50% minimum coverage it guarantees only 50 automated decisions, so it is **underpowered** for that risk policy.

## Revised prospective design

Provisional revision:

```text
20 new object identities
× 10 frozen views
= 200 fresh confirmation cases
```

At 50% coverage this requires at least 100 automated decisions, which is compatible with the 88-decision zero-error lower bound, provided the publish/reject allocation also satisfies the side counts.

This count check is only necessary feasibility. Formal PASS still uses object-cluster confidence bounds.

## Provisional product-risk policy

The research branch now proposes:

```text
max_publish_error = 0.05
max_reject_error  = 0.10
min_coverage      = 0.50
```

Reasoning:

- false publish is more costly because a visibly wrong asset reaches the user;
- false reject is recoverable via retry/manual review/fallback;
- 50% coverage prevents a trivial abstain-heavy system from looking safe without being useful.

These values are **not derived from current labels**.

Status:

```text
PROVISIONAL_RESEARCH_POLICY_AWAITING_OWNER_APPROVAL
```

They must be explicitly approved before thresholds are frozen or fresh confirmation begins.

Draft machine-readable revision:

[contracts/quality_gate_target_evaluation_v1_1_draft.json](../contracts/quality_gate_target_evaluation_v1_1_draft.json)
