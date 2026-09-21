# R2.10-D1-EA — Independent Reconstruction Evidence Audit

Status: **FROZEN / ZERO-INFERENCE / REQUIRED BEFORE D1 CLOSE**

## Trigger

The D1 resume95 aggregate reports:

- stage: `R2.10-D1-RESUME95`
- status: `COMPLETE`
- verdict: `D1_RECONSTRUCTION_COMPLETE_100_OF_100`
- 100 expected / 100 success / 0 failed
- 4 original successes + 1 replay-resolved success + 95 resume successes
- aggregate SHA-256: `613e24f284fa24a2a327674bfdb005088c5849f6d33d98fe297ee74867b31178`

The resume authorization is consumed before audit. No further reconstruction is authorized.

## Audit purpose

Independently prove that the 100-case completion aggregate corresponds to 100 extant, hash-matching GLB artifacts under the exact frozen input/contract lineage.

The audit is structural/provenance-only. It does not evaluate asset quality.

## Required checks

1. exact aggregate SHA and COMPLETE/100/0 verdict;
2. exact 100 case IDs/order against the frozen D1 contract and fresh manifest;
3. exact 4 original-success artifacts against their `D1_CASE.json` evidence;
4. exact replay-resolved `v08` artifact against the canonical replay report;
5. exact 95 resume artifacts against their `D1_RESUME_CASE.json` evidence;
6. every source PNG still matches its frozen SHA;
7. every GLB exists, matches its recorded SHA, has GLB magic/version 2 and declared byte length equal to the file length;
8. every resume case preserves the frozen TripoSR/XPU runtime identity recorded in its evidence;
9. aggregate lineage hashes and governance flags remain exact;
10. compute one canonical `artifact_set_sha256` over ordered `case_id + artifact_sha256` pairs.

## Forbidden

- model load or inference;
- reconstruction/replay;
- Blender;
- DINO/XFeat scoring;
- labels;
- GT utility;
- threshold selection;
- holdout100.

PASS closes only D1 reconstruction evidence. It does not authorize downstream scoring by itself.
