# R2.10-B — Source-View Contract Reconstruction

Status: **PREREGISTERED / NOT RUN**

Date frozen: 2026-09-20

## Trigger

R2.10-A workstation inventory audit established:

```text
500 staged PNGs
25 object identities
20 views per object
view ids v00..v19
labels accessed = false
holdout accessed = false
generation performed = false
```

It also identified two provenance sources on disk:

```text
D:\I2A\r2-ycb\staged500\manifest.json
D:\I2A\r2-ycb\DOWNLOAD_PROVENANCE.json
```

The inventory is complete, but the semantic meaning of `v00..v19` is not yet proven.

## Question

Can every staged source image be traced reproducibly to its original YCB raw source frame/image, or to one exact deterministic source-frame rule?

## Allowed evidence

Only dataset provenance and file-system metadata:

- staged500 manifest;
- download provenance;
- Berkeley completion metadata;
- raw file names/relative paths;
- cryptographic hashes.

Forbidden:

- review labels;
- utility outcomes;
- GT reconstruction-quality metrics;
- sealed holdout evaluation;
- generating any new images.

## PASS

`SOURCE_VIEW_CONTRACT_RECONSTRUCTED` only if all of the following are established:

1. both provenance JSON files parse;
2. all 500 staged cases are represented or exactly reconciled;
3. each `object__vNN` can be traced to a raw source frame/image or an exact deterministic selection formula;
4. `v00..v19` has a reproducible meaning across object identities, or every object-specific exception is fully explicit;
5. no label/holdout information was used.

## FAIL-CLOSED

If mapping is incomplete:

```text
SOURCE_VIEW_PROVENANCE_INSUFFICIENT
```

If mappings conflict:

```text
SOURCE_VIEW_PROVENANCE_INCONSISTENT
```

Neither failure permits guessing a 10-view rule.

## After PASS

Only then may R2.10-C freeze a 10-view subset/rule prospectively.

No fresh reconstruction or human review is authorized in R2.10-B.
