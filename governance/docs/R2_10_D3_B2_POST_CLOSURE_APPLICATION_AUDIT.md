# R2.10 D3-B2 — Post-Closure Application Audit

**Date:** 2026-09-23  
**Audit type:** read-only governance / attribution / product-alignment audit  
**New research branch opened:** NO  
**Frozen D3-B2 result modified:** NO

## 1. Why this audit exists

Image2Asset is an applied product research program.

Its North Star is not to maximize the number of scientifically clean gates. It is:

`2D image -> usable 3D asset -> trustworthy publish / abstain / reject -> commodity hardware`.

The user-supplied Research Governance Framework (SHA-256
`7728904007c519f92b2c6a9e9afdf93c5128901bc4449afb7b630d0729c878b5`)
requires:

- cheap information gain before expensive new science;
- strict separation between HARD CLOSE and STOP/DEPRIORITIZE;
- separate verdict and attribution/discovery;
- explicit audit of gate calibration and evidence-pipeline failures;
- fresh evidence for confirmatory claims.

This audit applies those rules without reopening or rewriting D3-B2.

## 2. Frozen protocol result remains valid

The exact frozen D3-B2 result remains:

`D3_B2_REPRESENTATION_COMPLEMENTARITY_NOT_SUPPORTED`

meaning exactly:

> none of the three preregistered A/B/C mechanisms survived all frozen B2-G1..G6 development gates.

This was a **spent-development** selection plane, not T5 confirmation.

Therefore the numerical gate result is preserved.

No A/B/C reweighting, gate deletion, normalization repair, orientation flip, fourth arm or same-plane rescue is authorized.

## 3. D3-A2 evidence-quality audit

D3-A2 did not fail because reconstruction quality was scientifically adjudicated bad.

Its exact100 primary review was invalidated by **case-specific cross-review exposure**:

- H001..H020 prior labels were disclosed before the assistant full review;
- review streams were no longer independent;
- exact100 canonical-primary integrity could not PASS.

The preserved 100-label set is explicitly:

`DIAGNOSTIC_ONLY_NOT_CANONICAL_PRIMARY`

The contamination record also says candidate scores, private mapping and GT metrics were not accessed during that diagnostic review.

Therefore:

- known: reviewer independence/blinding integrity was broken;
- not known: the diagnostic label values are wrong;
- not known: the magnitude/direction of any label bias.

Using D3-A2 as a development observable was permitted by the D3-B2 spec.
Giving it equal hard-veto power in G5 is nevertheless a plausible **false-stop / gate-calibration risk** because its evidence quality is lower than D3-A3.

That is an audit finding, not permission to delete G5 after seeing outcomes.

## 4. Reconstruction-substrate audit

D3-A2 and D3-A3 used the same historical reconstruction substrate:

- TripoSR commit `4feebafc0d09fb7006deec09d25a978b03e793de`;
- checkpoint `429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee`;
- Python 3.12.10;
- Torch 2.13.0 XPU;
- Intel Arc 140V;
- marching-cubes resolution 256;
- chunk size 4096;
- foreground ratio 0.85;
- same alpha-bbox / gray-composite / `--no-remove-bg` historical path.

Therefore no current evidence supports “different TripoSR version/runtime/parameter settings” as the explanation for the D3-A2/D3-A3 sign reversal.

The major remaining cohort difference is the disjoint object/morphology set and review-integrity regime.

## 5. CONTROL-regime finding

The returned frozen Phase-S planes expose a large cohort effect.

Mean score:

| Plane | D3-A2 | D3-A3 | A3-A2 |
| --- | ---: | ---: | ---: |
| A | 0.6283 | 0.6236 | -0.0047 |
| B | 0.5458 | 0.5724 | +0.0265 |
| C | 0.5605 | 0.5905 | +0.0300 |
| CONTROL | 0.2277 | 0.5446 | **+0.3169** |

Cohort-specific CONTROL cross-object concordance:

- D3-A2: `0.7064552031`
- D3-A3: `0.3396388650`

Arm-control deltas:

| Arm | D3-A2 | D3-A3 |
| --- | ---: | ---: |
| A | -0.10824 | +0.24248 |
| B | -0.04424 | +0.18831 |
| C | -0.09377 | +0.12812 |

All three independent fusion mechanisms share the same sign reversal while the frozen CONTROL itself changes regime sharply.

This is strong evidence for a **cohort/control interaction**.

It does not identify whether the causal driver is:

- D3-A2 label-integrity noise;
- morphology/object-family distribution shift;
- the fixed historical ECDF/control calibration interacting with the cohort;
- true object-conditioned representation geometry;
- or an interaction among these factors.

Therefore mechanism-only attribution is not established.

## 6. Governance reclassification

The following are simultaneously true:

1. **Protocol execution:** correct.
2. **Frozen gate adjudication:** correct.
3. **Zero development survivor:** factual.
4. **D3-B2 confirmatory test:** NOT performed.
5. **HARD CLOSE of representation complementarity in general:** NOT justified.
6. **Current CSP-14 A/B/C family:** STOP / DEPRIORITIZE on the present evidence.
7. **Failure attribution:** AMBIGUOUS.

Canonical governance language after this audit:

`D3_B2_PROTOCOL_RESULT_PRESERVED__PROGRAM_STATUS_STOP__ATTRIBUTION_AMBIGUOUS`

The previous formal-close artifact remains historical evidence of the frozen protocol adjudication; it must not be rewritten.

## 7. Product-level finding

The quality-gate program is only one subsystem.

D3-B and D3-B2 operate around the frozen historical TripoSR reconstruction substrate. A publish/abstain/reject gate can prevent bad output from auto-publishing, but it cannot recover geometry the generator failed to create.

Contemporary image-to-3D systems demonstrate that the product capability itself is achievable. Therefore the next expensive research decision should not automatically be “invent D3-B3”.

The higher-information question is:

> Is the dominant Image2Asset product blocker now the generator substrate, the quality-gate reliability, runtime/cost, or their interaction?

## 8. Next action under the new framework

Do **not** open an audit branch.

The next research program, if opened, must use the new framework from T0.

Provisional program purpose:

**North-Star Product Baseline / Substrate Reassessment**

Before branch creation, freeze T0/T1 specification:

### T0 — product outcome contract

At minimum separate:

- **Primary:** usable/publishable 3D rate under the product rubric;
- **Primary:** source-image condition alignment / major-form correctness;
- **Primary or constraint:** latency/cost envelope appropriate for product use;
- **Secondary:** mesh structural validity / MSP hard-risk;
- **Secondary:** commodity-hardware/local feasibility;
- **Discovery:** quality-gate score behavior, same-object ranking, failure taxonomy.

Decision geometry must be explicit before measurement.

### T1 — feasibility / prior-art gate

Do not ask “can one image produce a useful 3D asset?” again.

External systems already establish practical feasibility.

T1 instead asks whether the proposed Image2Asset architecture/substrate can plausibly meet the frozen product bar and what subsystem has enough leverage to matter.

### T2 — cheap representative calibration probe

Use a small, frozen, representative source set to compare the current TripoSR baseline against contemporary generator baselines before building another discriminator family.

This probe is exploratory/development-spent.

Freeze:

- exact source cases;
- generators/substrates;
- visible review evidence;
- latency/cost measurement;
- product rubric;
- decision thresholds;
- model-adequacy diagnostics.

### T3/T4/T5

Only after the dominant blocker is identified:

- T3 bounded spike on the selected architecture;
- T4 implementation + end-to-end carry-through;
- T5 fresh confirmatory evidence.

No current D3-A2/D3-A3 result may be promoted into T5 evidence.

## 9. Existing MSP work

D3-N2-P1 MSP remains potentially useful because a cheap deterministic hard structural-risk signal could serve an abstention layer independent of semantic ranking.

However MSP should not automatically remain the next product bottleneck.

Its value should be assessed in the new product-baseline program against the chosen generator substrate(s).

## 10. Boundaries

Still forbidden:

- same-plane D3-B2 rescue;
- rewriting G1..G6 after outcome;
- calling D3-A2 labels canonical;
- using D3-A3 as fresh D3-B2 confirmation;
- threshold/product-risk qualification from the failed D3-B2 family;
- opening holdout100.

`holdout100 = SEALED`.
