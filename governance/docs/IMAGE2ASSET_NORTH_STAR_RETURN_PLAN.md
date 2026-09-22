# Image2Asset — North-Star Return Plan & Master Checklist

Date: 2026-09-21

Status: **ACTIVE CONTROL DOCUMENT**

## North Star

Image2Asset exists to transform a 2D image into a 3D asset that is:

- reproducible and auditable;
- usable as a preview / generative 3D asset;
- generated on commodity hardware;
- accompanied by a trustworthy publish / abstain / reject decision;
- never represented as CAD-grade reconstruction from a single image.

The quality-gate program is a means to this product goal, not a separate end state.

## Frozen product utility anchor

The governing target remains `QG-TARGET-EVAL-v1.0`:

- `accept`: safe for automatic publish as preview/generative 3D without major geometry repair;
- `borderline`: abstain; manual review, retry, or fallback is required;
- `reject`: must not publish automatically.

D3-A1 may operationalize these meanings for a reviewer. It may not redefine them.

## Control rule

After **every completed step** below:

1. update this checklist in the same research transition;
2. append a concise result entry to `lineage.md`;
3. preserve prior lineage entries;
4. do not authorize the next scientific action until its prerequisite checkbox is complete;
5. keep `holdout100` sealed unless the checklist explicitly reaches the one-shot final-confirmation gate.

## Anti-drift stop rule

Every new stage must answer:

> Which uncertainty directly blocks the North Star: 2D image → usable 3D asset → trustworthy publish / abstain / reject decision?

If a proposed stage cannot answer that question, it is not authorized.

No additional specialist, fusion rescue, threshold tuning, or holdout opening may be introduced merely because the current candidate performs poorly.

## Known governance limitation

The orchestration layer has already observed aggregate D2-E outputs (hashes, score range, bottleneck counts). Therefore D3-A1 must not claim that the rubric author has never seen any candidate output.

Mitigation:

- rubric content must be derivable from R2.2 utility semantics and historical product evidence only;
- no rule may reference candidate scores, rank distributions, bottleneck counts, thresholds, or fresh-case outcomes;
- independent zero-fresh QA must verify this constraint before rubric lock can PASS.

No fresh100 case image/render/GLB or fresh review label may be inspected during D3-A1.

---

## Master checklist

### Phase 0 — Return-to-North-Star control

- [x] **NS-0.1** Audit Git history and objective continuity.
  - Evidence: `docs/IMAGE2ASSET_GIT_HISTORY_OBJECTIVE_AUDIT_2026_09_21.md`
- [x] **NS-0.2** Establish this North-Star control document and mandatory update discipline.
- [x] **NS-0.3** Complete D3-A1 operational reviewer-rubric lock without fresh-case inspection.

### R2.10-D3-A1 — Operational Reviewer Rubric Lock

- [x] **A1.1 — Exact R2.2 semantic binding**
  - Bind exact frozen target semantics and signal governance.
  - PASS condition: zero semantic substitution/redefinition.
  - Result: `SEMANTIC_BINDING_PASS`; artifact `contracts/r2_10_d3_a1_r2_2_semantic_binding.json`; governing R2.2 blob `effe59ec3caba763b826503d70b4a38d20607ccd`.

- [x] **A1.2 — Bounded historical rubric recovery**
  - Search current tree + Git history for pre-existing operational review rules.
  - PASS outcomes:
    - `RECOVERED_OPERATIONAL_RUBRIC`; or
    - `RECOVERY_PARTIAL_SCHEMA_ONLY` / `NOT_FOUND` with bounded search evidence.
  - Historical candidate scores/labels may not be used to invent new decision boundaries.
  - Result: `RECOVERY_PARTIAL_SCHEMA_ONLY`; no pre-R2.10 operational reviewer rubric recovered. Evidence: `docs/R2_10_D3_A1_HISTORICAL_RUBRIC_RECOVERY.md`.

- [x] **A1.3 — Fill only missing operational definitions**
  - Translate R2.2 utility semantics into observable review criteria.
  - No candidate-dependent rule.
  - No GT-dependent production criterion.
  - Result: `OPERATIONAL_DEFINITIONS_FROZEN`; artifact `contracts/r2_10_d3_a1_operational_definitions.json`.

- [x] **A1.4 — Freeze reviewer evidence bundle**
  - Define exactly what a reviewer sees.
  - Must be production-observable and score-blind.
  - No GT mesh/oracle metrics.
  - Result: `REVIEWER_EVIDENCE_BUNDLE_FROZEN`; exact source RGBA + frozen 26-view neutral render family; artifact `contracts/r2_10_d3_a1_reviewer_evidence_bundle.json`.

- [x] **A1.5 — Freeze accept / borderline / reject decision rules**
  - Rules must be exhaustive enough for a deterministic reviewer procedure.
  - `borderline` remains the abstention state.
  - No threshold/risk-budget logic.
  - Result: `THREE_STATE_DECISION_RULES_FROZEN`; conservative precedence `major failure → reject; affirmative publish-safe → accept; otherwise → borderline`; artifact `contracts/r2_10_d3_a1_decision_rules.json`.

- [x] **A1.6 — Freeze blindness + uncertainty rules**
  - Candidate scores/ranks/bottleneck/ordering hidden.
  - Threshold/risk results hidden.
  - Uncertainty handling frozen before review.
  - Result: `BLINDNESS_UNCERTAINTY_RULES_FROZEN`; score-independent SHA-256 presentation order, one blinded primary human pass, unresolved uncertainty → `borderline`; artifact `contracts/r2_10_d3_a1_blinding_uncertainty.json`.

- [x] **A1.7 — Assemble immutable rubric lock**
  - Bind exact Git blobs for A1.1–A1.6.
  - No fresh100 access.
  - No label materialization.
  - Result: `RUBRIC_LOCK_FROZEN_PENDING_INDEPENDENT_ZERO_FRESH_QA`; reviewer rubric blob `7fcf162f106542777aeb7b6f89411223c26e1f13`; lock `contracts/r2_10_d3_a1_operational_reviewer_rubric_lock.json`.

- [x] **A1.8 — Independent zero-fresh QA**
  - Verify R2.2 semantic identity.
  - Verify no score-dependent or GT-dependent rule.
  - Verify evidence-bundle and blindness constraints.
  - Verify no fresh100 case inspection/materialization.
  - Required verdict: `D3_A1_OPERATIONAL_REVIEWER_RUBRIC_LOCK_PASS`.
  - Result: PASS, 10/10 checks; evidence `evidence/r2_10_d3_a1_zero_fresh_qa.json` blob `b5f511bd5e8cfceeecdbd2ae3b291a0eddcd979f`. D3-A1 formal close: `docs/R2_10_D3_A1_FORMAL_CLOSE.md`.

### R2.10-D3-A2 — Blinded fresh100 review

A1.8 PASS. **Specification-only until a separate D3-A2 authorization gate opens execution.**

- [x] **A2.1 — Bind exact audited inputs**
  - D3-A1 rubric/QA, source RGBA manifest, D2-A render set, exact100/exact26 identities bound by hash.
  - Result: `D3_A2_INPUT_BINDING_PASS`; artifact `contracts/r2_10_d3_a2_input_binding.json`.
- [x] **A2.2 — Freeze blinded reviewer-bundle materialization specification**
  - Result: `BLINDED_BUNDLE_MATERIALIZATION_SPEC_FROZEN`; exact100/exact26 copy-only materializer; reviewer/private roots disjoint; no execution without separate authorization.
  - Pre-lock amendment: reviewer manifest canonical hashes removed to prevent hash→case cross-reference; hashes remain private-only.
- [x] **A2.3 — Freeze label-collection schema/procedure**
  - Result: `LABEL_COLLECTION_PROTOCOL_FROZEN`; exact H001..H100 primary CSV with only `review_id,review_label`; canonical label-set SHA; case mapping remains forbidden before label-integrity audit.
- [x] **A2.4 — Freeze bundle/label integrity + contamination gates**
  - Result: pre-review bundle audit + post-review opaque-label integrity audit frozen; case-specific exposure is disqualifying; aggregate D2-E exposure is documented background only.
- [x] **A2.5 — Assemble immutable D3-A2 specification lock**
  - Result: `D3_A2_SPEC_LOCK_FROZEN_PENDING_ZERO_REVIEW_QA`; protocol blob `9d4dbe57973cb1e3761b3c1f70c677024173d312`; all execution authorizations remain false.
- [x] **A2.6 — Independent zero-review QA of D3-A2 specification**
  - Result: `D3_A2_SPEC_ZERO_REVIEW_QA_PASS`; 15/15 checks; QA evidence blob `51bb46dd15a42029134ba2f7b6557497479a0e31`.
- [x] **A2.7 — Separate execution authorization gate contract established (CLOSED)**
  - Gate: `contracts/r2_10_d3_a2_review_authorization.json`; status `READY_NOT_AUTHORIZED`; all execution phases false.

Execution checklist:

- [x] **A2-M.1 — Phase M one-shot bundle materialization authorization**
  - Token: `R2.10-D3-A2-M-51bb46dd`
  - Authorization QA: `D3_A2_PHASE_M_AUTHORIZATION_QA_PASS` (13/13).
  - Human review and label validation remain false.
  - Pre-attempt compatibility repair: Windows PowerShell 5.1 `utf8NoBOM` marker-write incompatibility repaired before marker/materializer execution; repaired launcher blob `0257ef76e2a6fa0b298fcfc2c098611033d73130`; QA 14/14 PASS.
- [x] **A2-M.2 — Execute one-shot blinded bundle materialization**
  - Result: `D3_A2_BLINDED_BUNDLE_MATERIALIZATION_PASS`; exact100 × exact26; Phase-M marker SHA-256 `2ff3b3905e653b65bb39838197916bde5c5ef2b12d1d2b1e0f15db7c78d87134`.
- [x] **A2-B — Independent blinded-bundle integrity audit**
  - Result: `D3_A2_BLINDED_BUNDLE_INTEGRITY_AUDIT_PASS`; workstation report SHA-256 `f73838e2989db0e0484b9b397e621ee1e832b534194451c50e403903b43f6ce8`; reviewer bundle-set SHA-256 `068aebadd2e9a52445e6ff5cf11fdf395ff4438192eaf6d568d6270d9574dee0`.
- [x] **A2-R — Explicit human-review authorization after bundle audit PASS**
  - Token: `R2.10-D3-A2-R-f73838e2`; human review true; label validation/mapping/discrimination/threshold/risk/holdout remain false.

Phase-R execution checklist:

- [x] Freeze deterministic reviewer presentation order independent of all candidate scores.
- [x] Materialize reviewer-facing evidence bundles only.
- [x] **Primary-review attempt adjudicated — INVALIDATED BY CASE-SPECIFIC CROSS-REVIEW EXPOSURE.**
  - Human H001..H020 labels were disclosed before the assistant full review; assistant judgments were then disclosed back before a canonical human primary pass was frozen.
  - Frozen exact100 contamination rule therefore prevents `D3_A2_OPAQUE_LABEL_INTEGRITY_AUDIT_PASS`.
  - Assistant 100-case review is preserved **diagnostic-only**: 7 accept / 17 borderline / 76 reject.
- [x] No candidate score attachment occurred during the review attempt.
- [ ] Independent label-integrity audit — **NOT ELIGIBLE on this exact100 cohort**.
- [ ] Freeze canonical fresh-label artifact SHA-256 — **NOT ELIGIBLE on this exact100 cohort**.

### R2.10-D3-A3 — Reviewer-modality reset / fresh cohort

- [x] **A3.0 — Open specification-only recovery program**
  - Purpose: recover a clean label path without same-cohort rescue.
  - Plan: `governance/docs/R2_10_D3_A3_REVIEWER_MODALITY_RESET_PLAN.md`.
  - Current D3-A2 exact100 is spent for confirmatory review.
  - `holdout100` remains SEALED.
- [x] **A3.1 — Freeze one primary reviewer modality before any fresh-case exposure**
  - Primary modality: ChatGPT assistant visual reviewer, model identity `GPT-5.6 Sol`.
  - Result labels will be explicitly `assistant-rubric utility labels`; no human-utility claim is authorized.
  - Contract: `governance/contracts/r2_10_d3_a3_reviewer_modality.json`.
- [x] **A3.2 — Audit availability of a genuinely fresh non-holdout cohort**
  - Result: `D3_A3_FRESH_COHORT_AVAILABILITY_PASS`; 12/13 reachable with positive size.
  - Deterministic selected first10: `051,052,054,055,056,057,058,059,061,062`.
  - No archive download/extraction/image inspection/science execution occurred.
  - Evidence: `evidence/r2_10_d3_a3_availability_audit_result.json`; formal close: `governance/docs/R2_10_D3_A3_AVAILABILITY_FORMAL_CLOSE.md`.
  - Pre-probe Windows PowerShell 5.1 compatibility repair remains documented separately.
- [x] **A3.3 — Freeze deterministic enlarged presentation using the same source + 26 render evidence semantics**
  - Original frame always visible; deterministic zoom may expose existing pixels only.
  - No rerendering, GLB rotation, camera synthesis, material/lighting change or per-case manual crop.
  - Contract: `governance/contracts/r2_10_d3_a3_presentation.json`.
- [x] **A3.4 — Freeze contamination contract and exact cohort case-set hash**
  - Exact identities/views/case count frozen: 10 identities × 10 source views = 100 cases.
  - Ordered case-ID SHA-256: `03cb37fd9319aa68a7406a6ce592d164d5d79d6c3b932481fe8b04eee991f5ac`.
  - Actual RGB/PBM byte hashes are intentionally pending selective acquisition and must be bound before any primary review.
  - Cohort lock: `governance/contracts/r2_10_d3_a3_fresh_cohort_lock.json`; contamination contract updated.
- [x] **A3.5 — Independent zero-review QA**
  - Pre-migration workstation QA: `D3_A3_ZERO_REVIEW_QA_PASS` 15/15.
  - Post-migration QA: `D3_A3_ZERO_REVIEW_QA_PASS` 15/15.
  - REPO-GOV-V2 migration independently audited and formally closed.
  - Runner-less GitHub Actions attempts remain classified `INFRASTRUCTURE_FAILURE_NO_QA_VERDICT`.
- [x] **A3.6 — Separate execution authorization / M0 acquisition**
  - D3-A3-M0 selective source acquisition returned `D3_A3_SELECTIVE_SOURCE_ACQUISITION_PASS`.
  - Returned artifact SHA-256: `b4e2d69157cbb6e37773eeff4f4092b1c8b0305e927162182b575403e20c98e0`.
  - Exact100 RGB + exact100 PBM; 10/10 objects complete; temporary archives remaining = 0.
  - Source acquisition authorization is consumed and closed.
- [x] **A3.7 — Freeze source hashes + independent M0 byte-integrity audit**
  - PASS: `D3_A3_M0_SOURCE_INTEGRITY_AUDIT_PASS`, 9/9 checks.
  - Exact200 source files rehashed: 200/200; exact100 RGB + exact100 PBM.
  - Canonical source-manifest SHA-256: `b12f8588d465024349d2443ddd658def1d2b62ad34c02494644c68d5a077368a`.
  - Integrity-audit SHA-256: `0d45b0a179f4659b27b27c4e7c78eb7781c2b02a5dcf58bffd8f82fc9ca2f2b7`.
  - M0 formally closed PASS; holdout remains SEALED.
- [x] **A3.8 — M1 RGBA materialization specification + zero-materialization QA**
  - Rerun PASS: `D3_A3_M1_ZERO_MATERIALIZATION_QA_PASS`; 9 pytest tests PASS and 7/7 QA checks PASS.
  - First-attempt false positive is preserved separately; no M1 runner/transform/science change was made.
  - No fresh image decode/materialization/reconstruction/scoring/review/holdout access occurred during QA.
- [x] **A3.9 — Separate M1 RGBA materialization execution**
  - PASS: `D3_A3_M1_RGBA_MATERIALIZATION_PASS`.
  - Exact100 cases and 100 PNG outputs.
  - Result SHA-256: `03a451c607e1e3465576cb452351a8aeca7bfe337b213a688ebf506712ec1399`.
  - Frozen output-manifest SHA-256: `78770459fe9c7eb7747896f106095b77022b82c9f2f5d85869eee799cc3c694a`.
  - Zero source-hash mismatches, degenerate masks, and reopen mismatch pixels.
  - M1 materialization authorization is consumed and closed.
- [x] **A3.10 — Independent M1 output byte/pixel integrity audit**
  - PASS: `D3_A3_M1_OUTPUT_INTEGRITY_AUDIT_PASS`, 13/13 checks.
  - Exact100 case identity set and exact100 PNG file set verified; 100/100 RGBA cases independently recomputed from frozen RGB/PBM.
  - Integrity-audit SHA-256: `03c2b86e3a9a272535cdc02250c07f679667462086a0a869d4d6b8208225e929`.
  - Output-hash inventory SHA-256: `69fccdec1f8d3864c40907d0d61d09730543936df4ffd168e85762270eb154ff`.
  - M1 formally closed PASS; no visual review or reconstruction occurred.
- [x] **A3.11 — M2 reconstruction specification + zero-reconstruction workstation preflight**
  - PASS: `D3_A3_M2_ZERO_RECONSTRUCTION_PREFLIGHT_PASS`, 13/13 checks.
  - Workstation preflight SHA-256: `5c89c79e71e86423019eabfcfc135fba69e79bd791e949e8e780ab893337ab77`.
  - Exact100 input hashes, historical package/runtime hashes, TripoSR commit, checkpoint, Python/Torch/XPU identity and disk floor all matched.
  - No reconstruction occurred during preflight.
- [x] **A3.12 — Separate M2 exact historical TripoSR reconstruction execution**
  - COMPLETE: `D3_A3_M2_RECONSTRUCTION_COMPLETE_100_OF_100`.
  - Exact100 SUCCESS, 0 FAILED; elapsed 2886.404462337494 s.
  - Aggregate result SHA-256: `e6c1905cf48e7b4707bfaa6cfa01286409b8b4de89525d7acb3d9d306e92e2ef`.
  - Same logical attempt was preserved across the pre-model interpreter repair; no new scientific attempt was created.
  - Aggregate governance reports no Blender/rendering/scoring/review/threshold/holdout activity.
  - Reconstruction authorization is consumed and CLOSED.
- [x] **A3.12-E0 — Harness interpreter/import qualification**
  - PASS: `D3_A3_M2_HARNESS_ENV_QUALIFICATION_PASS`, 4/4 checks.
  - Workstation evidence SHA-256: `0517ea19f6d01a4dfa62ebf9e39e7c5fee970648cd137732506d211de494b476`.
  - Bounded repair token: `R2.10-D3-A3-M2-E1-0517ea19`; repair scope remained orchestration-interpreter only.
- [x] **A3.13 — Independent M2 reconstruction evidence audit**
  - PASS: `D3_A3_M2_RECONSTRUCTION_EVIDENCE_AUDIT_PASS`, 11/11 checks.
  - Exact100 ordered identities, case directories, case evidence files and reconstruction artifacts independently verified.
  - All 100 artifact bytes/hashes reverified; all case attempt counts = 1.
  - Audit SHA-256: `9f4c0b28394645015b1c22c43a86bafa75d447b3d1153d8223d1238ae97ace67`.
  - Attempt marker SHA-256: `298d2e974b90c3eff4284cf0386dc40665d91138e2906c7a6913f20dd9ed81b6`.
  - Artifact inventory SHA-256: `e1d94fd896dabf7cfbd0701d644af955d0bc88a5a2971d559262cbc6c3ecf684`.
  - M2 formally closed PASS; reconstruction is CLOSED.
- [x] **A3.14 — M3 exact neutral-render specification + zero-render preflight**
  - PASS: `D3_A3_M3_ZERO_RENDER_PREFLIGHT_PASS`, 12/12 checks.
  - Workstation preflight SHA-256: `c663aeb061e7f0d28eee96023afd710e637865bcb6bb3140fc2f261072929c3f`.
  - Exact M2 audit/inventory hashes matched; exact100 reconstruction artifacts rehashed with zero failures.
  - Exact renderer blob `0fb056cd1982769720e7a8f085e19f424858d2f5`, Blender 5.2.1 LTS, frozen 26-view set, empty render root and disk floor all PASS.
  - No rendering occurred during preflight.
- [ ] **A3.15 — Separate M3 one-shot neutral-render materialization**
  - The one-shot execution **started and was consumed**, then stopped at the orchestration wall-clock cap:
    `TimeoutExpired` after 7200 s.
  - Failure-result SHA-256: `84e8fdfdce66ecde34e4a4377598453db6e6b4b2084647c79f001508166cb7d1`.
  - Classification: `TIMEOUT_CENSORED_RENDER_MATERIALIZATION_PENDING_FORENSICS`.
  - This is not M3 PASS and not a geometry-quality verdict.
  - Automatic rerun is forbidden; the existing render root is preserved as evidence.
- [x] **A3.15-F0 — Read-only partial-output forensic inventory**
  - PASS: `D3_A3_M3_TIMEOUT_FORENSIC_AUDIT_PASS`, 9/9 checks.
  - Workstation forensic-audit SHA-256: `43690c07ff18248886abd49182e206063a5413554a585f62d09386fb0d9a5fa2`.
  - Materialization state: `PREFIX_PARTIAL`.
  - Exact state: 93 complete cases, 1 partial boundary case, 6 untouched cases, 2,420 structurally valid PNGs.
  - Partial-render inventory SHA-256: `af348857a1faa19d3e03d2c2e7df3628329b0325a0403265b9a9fb6d6b913b4c`.
  - The partial state is a clean sequential prefix with zero malformed/unexpected files and no active Blender process.
  - No rendering or file mutation occurred during F0.
- [x] **A3.15-F1 — Exact continuation-plan derivation**
  - PASS: `D3_A3_M3_CONTINUATION_PLAN_DERIVATION_PASS`, 11/11 checks.
  - Plan SHA-256: `9a7b18fb15edd0a271876c14146d4beeff202d647781f7cc2a02767fd1049d66`.
  - Canonical plan digest: `55a3fcee089799731fc0c68be88949480ba810e51947457e24efdc4955f1e71b`.
  - Boundary: `062_dice__v06`; exact existing overlap views: `d-1-1-1`, `d-1-1+0`; 24 boundary views missing.
  - Untouched suffix: `062_dice__v08/v10/v12/v14/v16/v18`.
  - Exact continuation scope: 7 cases, 182 temporary PNGs, 2 overlap controls, 180 later canonical additions.
  - All 2,420 existing PNGs rehashed with zero failures; no active Blender; continuation temp root empty.
- [x] **A3.15-F2 — Bounded continuation render to temporary root**
  - Blender completed the seven-case temporary materialization and structural 182-PNG checks, then the conservative cross-invocation byte-hash overlap guard stopped at `062_dice__v06 / d-1-1-1`.
  - Result SHA-256: `0afe32b91e40d2995112da3699bf096c20785327a8ae55bbe2bd82dab7b5eec2`.
  - Canonical admission remained false; no canonical PNG was changed.
  - The strict PNG-byte repeatability guard is classified as recovery diagnostics, not a frozen reviewer-science invariant.
- [x] **A3.15-LEAN — Recover + finalize M3 in one macro-stage**
  - PASS: `D3_A3_M3_LEAN_RECOVERY_FINALIZE_PASS`.
  - Workstation result SHA-256: `2db3da5c6138e30567a60e0fda4e325476f5c8cdc28c932c6282d688ab226bee`.
  - Both overlap controls were decoded-RGBA exact despite differing PNG-container SHA values; alpha exact, max visible RGB delta = 0.
  - Exact final canonical set: 100 × 26 = 2,600 PNGs.
  - Original 2,420 PNGs preserved byte-for-byte; exactly 180 missing PNGs admitted with no overwrite.
  - Canonical inventory SHA-256: `8c1b446956a25f84ef6025136915b0ca9189024c29b0af9becb257daeae1f33f`.
  - Render-set SHA-256: `e55dc72dd3ced67580bc363df18cd13bdc772b4008a6fd2a39f70dd1ff14aa4d`.
  - M3 formally closed.
- [x] **A3.16 — Lean blinded review-package materialization**
  - PASS: `D3_A3_REVIEW_PACKAGE_MATERIALIZATION_PASS`.
  - Exact100 cases, 100 exact source PNGs, 2,600 exact render PNGs, 100 case sheets.
  - Reviewer IDs: `R001..R100`; reviewer-facing identity leakage findings: 0.
  - Reviewer-bundle digest: `61f00c26f1f4a6e66e8c26210a496330ce3bd9192adf544ef5392c90ac2a17e6`.
  - Reviewer ZIP SHA-256: `4b8bf884e8699d655446573a1bdd8709a24ab5be322c0bec8052d4fefc7f6786`.
  - No review labels, scoring or holdout access occurred.
  - M4 formally closed.
- [x] **A3.17 — Primary blinded assistant review**
  - COMPLETE: `D3_A3_PRIMARY_REVIEW_COMPLETE`.
  - Reviewer: ChatGPT / GPT-5.6 Sol, one reviewer, one pass, no numeric confidence.
  - Opaque labels frozen before any private mapping or candidate-score access.
  - Counts: accept = 5, borderline = 9, reject = 86.
  - Labels CSV SHA-256: `9e8e65271ae3b4e142ad2d1ced4eab5d25ff3b8b03998350fc27b18e2b97bb6d`.
  - Canonical label-set digest: `0dd827b6390baac90ae298255b605611adc7627c7d988fd9d338d87cc4bb244e`.
  - Review-result SHA-256: `b7f297a7db617910b24b50d64532bbb95985258caebef0b5521cf350f935699c`.
  - Label-integrity verdict: `D3_A3_OPAQUE_LABEL_INTEGRITY_PASS`.
  - M5 formally closed; holdout remained sealed.

### R2.10-D3-B — Discrimination-only evaluation

Fresh labels are frozen and integrity-checked. The historical D2-E joint-score plane belongs to the spent D3-A2 cohort and is **not reusable** for D3-A3.

- [x] **D3-B Lean macro — new-cohort score materialization + discrimination**
  - COMPLETE: `D3_A3_D3B_SCORE_AND_DISCRIMINATION_COMPLETE`.
  - Classification: **`DISCRIMINATION_NOT_SUPPORTED`**.
  - Result SHA-256: `f4a312364302d39313f33555777e5c780e79df219b53cc8bcd73038bcc69003d`.
  - Candidate score CSV SHA-256: `0dd7921e81b3a93e0e1da622814f5061850a1a696855405c0824f2c07b20f265`.
  - Primary ordinal concordance: `0.36749399519615694`.
  - Object-cluster bootstrap 95% CI: `[0.14552810646671965, 0.6554072880257071]`.
  - Whole-object permutation one-sided p: `0.8095190480951905`.
  - Secondary AUC accept-vs-rest: `0.28210526315789475`; nonreject-vs-reject: `0.3712624584717608`.
  - Candidate is formally closed on D3-A3 with **no same-cohort rescue**.
  - No tuning, alternate-fusion search, ECDF refit, threshold selection, risk-budget evaluation or holdout access occurred.
- [x] **D3-B-FD — Exploratory failure decomposition**
  - COMPLETE: `D3_A3_D3B_FAILURE_DECOMPOSITION_COMPLETE`.
  - Result SHA-256: `ea3336b702033a00572fe769e089f95d776e9784696ee8b7e2bfbf158f6f8604`.
  - Joint concordance: all `0.36749`, same-object `0.74419`, cross-object `0.33964`.
  - DINO: same-object `0.57558`, cross-object `0.30310`.
  - XFeat: same-object `0.80233`, cross-object `0.37102`.
  - 1,163 / 1,249 eligible pairs are cross-object (~93.1%).
  - Mechanism reframe: useful local ordering survives, but absolute score level is strongly object/difficulty dependent and not globally calibrated.
  - Reverse-orientation diagnostic is not a rescue because within-object orientation is already positive.
  - Failure decomposition formally closed.
- [x] **D3-N1.1 — Bounded next-candidate design + zero-science QA**
  - Design/lock frozen; design QA `D3_N1_BOUNDED_DESIGN_QA_PASS` (30/30, open findings 0).
  - IRCA: six fixed positive + six deterministic source-derived negative controls; `C=(S-L)/(H-L)`; `F=min(C_DINO,C_XFEAT)`.
  - SCPC: source alpha vs exact26 render alpha masks; IoU + tolerant boundary F1; `G=max sqrt(IoU*BF1)`.
  - Single prototype only: `Q_dev=min(F,G)`; CAL/GEO/ARCH falsification gates frozen.
  - Cost model and exact20 unlabeled feasibility pilot frozen.
- [x] **D3-N1.2 — Development implementation + pre-execution QA**
  - Implementation QA `D3_N1_DEVELOPMENT_IMPLEMENTATION_QA_PASS` (35/35, open findings 0).
  - Rehash all 5,200 spent render PNGs before model load/checkpoint reuse.
  - Pilot exact objects `022_windex_bottle` + `030_fork`; development plane freezes before spent labels/mappings are read.
- [x] **D3-N1.3 — Development-only execution**
  - COMPLETE: `D3_N1_DEVELOPMENT_COMPLETE`.
  - Classification: **MECHANISM_FALSIFIED**.
  - Workstation result SHA-256: `39524c39a8c3335cbe992d68b2aa34989dae111d5b3bc8fa877f92630a110129`.
  - `F_cross=0.419155072955548`, `G_all=0.4387755102040816`, `Q_all=0.42131896833170096`.
  - `candidate_freeze_eligible=false`.
  - No alternate control/geometry/fusion search is allowed on D3-A2/D3-A3.
- [x] **D3-N1.4 — Candidate-freeze adjudication**
  - CLOSED NEGATIVE: `IRCA-DINO-XFEAT-SCPC-v1` is **not frozen**.
  - No fresh confirmation is authorized for the falsified prototype.
  - Formal adjudication: `governance/docs/R2_10_D3_N1_FORMAL_ADJUDICATION_AND_D3_N2_THEORY_GATE.md`.
- [x] **D3-N2 — Observability / identifiability theory gate**
  - COMPLETE: exact observability matrix + evidence-independence review.
  - Family 1 mesh structural pathology: **PROMOTED TO SPECIFICATION** as hard structural-risk/abstention evidence only.
  - Family 2 reconstruction stability: rejected on current cost; one 200-case extra reconstruction pass extrapolates to ~96 min before any ensemble multiplicity.
  - Family 3 external 3D prior: not promoted because reliability/model-selection and Intel Arc qualification remain unresolved.
  - Exactly one family promoted, satisfying the D3-N2 limit.
- [x] **D3-N2-P1 — MSP hard structural-risk specification**
  - Exact specification locked: `governance/docs/R2_10_D3_N2_P1_MSP_EXACT_SPECIFICATION.md`.
  - Machine lock: `governance/contracts/r2_10_d3_n2_p1_msp_spec.json`.
  - Zero-science QA: `D3_N2_P1_SPECIFICATION_QA_PASS` (60/60, open findings 0).
  - Frozen primary signal: binary OR over 10 direct structural-risk reasons; no weights.
  - Synthetic label-free I1..I7 pathology injections frozen.
  - Exact20 pilot and full200 CPU/RAM cost bounds frozen.
  - Structural plane must freeze before spent labels/private mappings are read.
  - Development target is reject-risk enrichment, not accept ranking.
  - Reserved name `MSP-HARD-RISK-v0`; still not frozen as a candidate.
- [ ] **D3-N2-P1-IMPL — bounded implementation + static QA**
  - NEXT VALID TRANSITION.
  - Implement only the exact P1 lock.
  - No D3-A2/D3-A3 GLB measurement or label read until implementation/static QA passes and execution is separately authorized.

### R2.10-D3-C — Operating point / product-risk qualification

**BLOCKED. D3-B did not PASS.** No threshold/product-risk qualification is scientifically admissible for `PO-DINO-XFEAT-CONJ-v1` on the current evidence.

- [ ] Bind `PRODUCT-RISK-BUDGET-v1.0`.
- [ ] Enumerate/select operating point only under frozen selection rule.
- [ ] No post-result candidate redesign on same fresh cohort.
- [ ] Freeze exactly one nominated candidate + threshold pair if PASS.

### Final confirmation

Blocked until D3-C PASS.

- [ ] Verify all holdout prerequisites.
- [ ] Open `holdout100` exactly once.
- [ ] Run single nominated candidate + single operating point.
- [ ] Independent final adjudication.
- [ ] No tuning after holdout result.

### Return to full Image2Asset system

After final quality-gate adjudication:

- [ ] Reintegrate gate into end-to-end 2D → 3D → publish/abstain/reject workflow.
- [ ] Verify retry/fallback path.
- [ ] Verify commodity-hardware runtime/cost envelope.
- [ ] Reassess remaining product blockers against North Star.
- [ ] Do not continue quality-gate research if another system-level blocker has become dominant.

## Current authorization

Governance mode: **LEAN_RESEARCH_GOVERNANCE**.

D3-N2 theory review is complete and D3-N2-P1 exact mesh-structural-pathology specification is now locked.

P1 zero-science QA returned:

`D3_N2_P1_SPECIFICATION_QA_PASS`

with 60/60 checks and zero open findings.

Current signal scope is deliberately narrow:

- binary hard structural-risk / abstention evidence only;
- no semantic correctness claim;
- no hidden-side correctness claim;
- no candidate freeze.

Authorized next transition: **bounded P1 implementation + static tests only**.

Still not authorized:

- opening D3-A2/D3-A3 GLBs for MSP measurement;
- feasibility pilot;
- spent-label/private-mapping access;
- candidate freeze;
- fresh confirmation;
- threshold/product-risk work;
- holdout access.

`holdout100 = SEALED`.
