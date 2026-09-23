# R2.10 D3-B2 Phase-S Score-Freeze — Formal Close

**Date:** 2026-09-23  
**Verdict:** `D3_B2_PHASE_S_SCORE_FREEZE_FORMALLY_CLOSED_PASS`

## Bound return package

The returned package is bound by:

- `D3_B2_PHASE_S_RETURN.zip`
- SHA-256: `749f2300b851d8c08178cfa060e7bf71c0037777095f310246bfd257ba5d0e47`
- exact artifacts: 7
- ZIP integrity test: PASS

The separately returned `d3_b2_score_freeze.json` is byte-identical to the ZIP member.

Raw Windows-file SHA-256:

`ee243b9fc06fc45d6ebf9f6d3b90e86d4c59e68de78860dbc837fb06d3f7313f`

## Four frozen score planes

All four files contain exactly 200 rows, 200 unique case IDs, identical case order, 100 D3-A2 + 100 D3-A3 cases, and the exact 20 frozen object clusters.

- A: `c0f8679d10069517c68a359f9a33c33c9cfefc6924630a9ac09a9b71fb02d85c`
- B: `d472d15cf2485bf601af4e775ee83b4e622ec42d2788ec23b2ab70f6a800fae2`
- C: `3249cd3dddc3ac5f084e4aa283ffdbca1a2eb381f2dd7dabd1ac218e05be0bbf`
- CONTROL: `1ef3b384e8fdc14feb83b7d88ea93c1afc29a4ebe059f48fbb0ff02c80c84190`

All A/B/C scores are finite and all best-view IDs belong to the frozen 26-view set.

CONTROL contains no fabricated `best_view`.

Its 100 D3-A2 rows bind the formally closed D2-E source plane:

`4b2b16d5b60396f0b0462f7702b508a3258f06f4f5270052fd90de5f8db91d66`

Its 100 D3-A3 rows bind the frozen D3-B source plane:

`0dd7921e81b3a93e0e1da622814f5061850a1a696855405c0824f2c07b20f265`

## Fold-model integrity

Exactly 20 held-out object-cluster keys are present.

- unique PCA digests: 20/20
- unique ridge digests: 20/20

No labels, utility, threshold or product-risk fields are present in the fold-model evidence.

## Provenance boundary

Returned provenance binds:

- executor `7987410db0c746e5dcdcb979907062a71d14b3a7`;
- pre-execution lock `1165fe3c740fed3f802532f4992e326c838d6943`;
- Python 3.12.10;
- NumPy 1.26.4;
- Torch 2.13.0 family;
- Intel Arc 140V XPU.

It records:

- scientific feature extraction performed = true;
- score production performed = true;
- evaluation performed = false;
- labels read before freeze = false;
- private mapping read before freeze = false;
- holdout100 = SEALED.

## Windows newline serialization note

The returned JSON files expose one bounded evidence-serialization issue.

The executor hashes canonical LF JSON payloads before `Path.write_text`. On Windows, text output is emitted as CRLF. Therefore the following frozen fields are hashes of the canonical LF payload rather than raw Windows file bytes:

- `fold_model_digests_sha256 = 26196c5289a456edfd214f319058f4f840d9cf1e07a8232912bc92a9eeb536a8`
- `provenance_sha256 = 76b514143cccfc0eb2a43269e17b04fff146c4eb7348a07cd4a549383ecef3e0`
- console-reported `score_freeze_sha256 = a5ae86b77f79981d0a1c30de193a45eb06a722248b48704f73cfb393497d24d0`

Normalizing the returned JSON objects to the exact canonical LF serialization reproduces all three hashes exactly.

Corresponding raw CRLF file hashes are:

- fold model digests: `56e4cbc2b854844947a0216e0acc2d3341a88377241d3610ad0e19d6c9d88962`
- provenance: `8b74ee51a36bc6b71db63aa54718daa926b36ba13b61d2f4e111b3d31a4e33f3`
- score freeze: `ee243b9fc06fc45d6ebf9f6d3b90e86d4c59e68de78860dbc837fb06d3f7313f`

Classification:

`WINDOWS_TEXT_NEWLINE_SERIALIZATION_HASH_SEMANTICS`

This is not evidence corruption and not a scientific failure. The closed evidence must not be rewritten. Future executors must write canonical JSON bytes or hash the post-write bytes.

## Formal adjudication

Phase-S label-free scientific execution is complete and formally closed PASS at score-freeze.

No A/B/C scientific interpretation or arm selection has been performed.

Spent labels and private mappings remain closed.

Fresh validation, threshold/product-risk work and holdout100 remain closed.

## Next scientific step

The next scientific step is a separate **post-freeze spent-development evaluation authorization**.

That authorization may bind the already-frozen score planes and exact spent label/private-mapping artifacts, then open only the preregistered development evaluation from the D3-B2 specification.

It must not modify the four score planes, PCA/ridge models, arms, control, orientation, metric definitions or bootstrap rules.
