# R2.4-B — PO-DINO-MVC-v1 Failure-Mode Decomposition

Date: 2026-09-19

## Frozen verdict

`PO-DINO-MVC-v1 = FAIL_GROUP_DISCRIMINATION_GATE`.

Canonical QG-TARGET-EVAL-v1.0 results:

| Metric | Point estimate | 95% cluster-bootstrap CI | Gate |
|---|---:|---:|---|
| ACCEPT vs non-ACCEPT object-balanced AUC | 0.644132 | [0.530639, 0.755471] | PASS |
| REJECT vs non-REJECT object-balanced AUC | 0.527360 | [0.390607, 0.641153] | FAIL |
| Ordinal object-balanced concordance | 0.531307 | [0.401824, 0.630070] | FAIL |

The frozen gate required **all three lower confidence bounds > 0.5**. Therefore the candidate is closed; this document is diagnostic only and cannot rehabilitate or tune the candidate.

## Failure pattern 1 — boundary collapse is concentrated at BORDERLINE ↔ REJECT

Score means:

- ACCEPT: 0.488945
- BORDERLINE: 0.466200
- REJECT: 0.465029

Object-balanced pairwise ordering diagnostics:

- ACCEPT > BORDERLINE: 0.678031
- ACCEPT > REJECT: 0.643283
- BORDERLINE > REJECT: **0.466837**

Thus the scalar score retains useful separation for the ACCEPT side, but fails to order borderline cases above rejects. The reject and ordinal gate failures are consistent with the same boundary collapse rather than two independent defects.

## Failure pattern 2 — strong object/morphology dependence

A one-way descriptive variance decomposition gives:

- object identity eta-squared: **0.433550**
- review label eta-squared: **0.055950**

Cross-object cells are materially stronger than within-object cells:

| Metric | Within-object cell mean | Cross-object cell mean |
|---|---:|---:|
| ACCEPT AUC | 0.488903 | 0.655220 |
| REJECT AUC | 0.435479 | 0.535350 |
| Ordinal concordance | 0.389805 | 0.543612 |

This supports an object/morphology confound interpretation: the score is sensitive to which object is being reconstructed, while view-level quality ordering within an object is weak.

The reject metric also drops from pooled AUC 0.607350 to object-balanced AUC 0.527360, showing that row-frequency/composition effects make the pooled result look substantially stronger than object-generalized discrimination.

## Failure pattern 3 — severe rank inversions exist

The highest score in the entire set is R012 / `024_bowl__v12` / **REJECT** / score **0.614022**.

A very low score is R063 / `008_pudding_box__v09` / **ACCEPT** / score **0.386159**.

These are not small threshold-placement errors; they demonstrate that the current scalar representation can rank clear reject/accept examples in the wrong direction.

## Failure pattern 4 — operating-point diagnostics are poor, but remain non-operational

The product risk budget is still not approved and therefore cannot be used as a scientific pass/fail criterion here.

Diagnostic-only inspection of the frozen frontier shows:

- minimum publish error on the stored non-dominated frontier: **0.333333**;
- at coverage >= 0.50, minimum publish error remains **0.333333**;
- zero frontier points satisfy the provisional 5% publish / 10% reject / 50% coverage numbers.

This is supporting evidence that the scalar is not currently usable as a selective production gate, but it does not change the formal R2.4-B verdict.

## Unresolved mechanism — representation vs max-over-view aggregation

The evidence package stores only the final max-over-26 score and selected `best_view`. It does **not** store all 26 per-view scores.

Therefore current evidence cannot distinguish:

1. DINO patch representation insufficiency;
2. max-over-view opportunism, where one favorable view hides defects visible from other views;
3. both mechanisms acting together.

Best-view directions are non-uniform (for example `d+0-1+0` is selected 19/120 times), but best-view frequency alone is insufficient evidence of max-view pathology.

## Provenance audit

PASS:

- candidate = `PO-DINO-MVC-v1`;
- requested model = `facebook/dino-vitb16`;
- requested revision = `f010b0593df30cda23c40c5fb62811f21e53f5ec`;
- verified weights SHA256 = `a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e`;
- device = XPU;
- cases = 120;
- labels accessed during scoring = false;
- holdout accessed = false.

Known provenance limitation: `resolved_commit_hash` is null because the model was loaded from a local snapshot, and the archived run provenance records the exact weights hash but not an exact `config.json` SHA256. Runtime validated frozen ViT-B/16 architecture fields, so this does not overturn the completed run, but future local-snapshot candidates should freeze and record exact config hash as well.

## Evidence identity

Uploaded bundle SHA256:

`6fd3eb784ce555b3e32d21548e1e521ec9448592b28d27134a7a4f635a34ff65`

Contained file SHA256 values are frozen in `evidence/r2_4_b/final/EVIDENCE_HASHES.json`.

The unlabeled score table is row-for-row identical to the OOF table after removing the `review_label` column.

## Scientific next step

Do **not** open `PO-DINO-MVC-v2` yet and do not alter the scalar aggregator on the current labels.

Open a diagnostic-only stage, provisionally named `R2.4-B-FMD`, with no candidate-promotion claim:

1. replay the already-frozen source/render pairs and save all **26 per-view similarity scores per case**;
2. no label use during extraction;
3. freeze diagnostic quantities before inspecting label association: max, median, lower quantiles, view dispersion, top-1/top-2 margin, and directional stability;
4. use the current 120 labels only to distinguish preregistered hypotheses:
   - H-FM1 representation insufficiency;
   - H-FM2 max-view opportunism;
   - H-FM3 object/morphology confound;
5. do not select a new production score from these 120 cases;
6. if the diagnostic identifies a defensible new signal, assign a new candidate ID and require fresh object identities for confirmatory discrimination before any holdout decision.

`holdout100` remains sealed throughout this diagnostic.
