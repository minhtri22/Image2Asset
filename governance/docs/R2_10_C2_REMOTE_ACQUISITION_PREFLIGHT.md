# R2.10-C2 — Remote Berkeley RGB-D Acquisition Preflight

Status: **PREREGISTERED / NETWORK PROBE ONLY**

Date frozen: 2026-09-20

## Trigger

R2.10-C1 found:

```text
eligible identities       = 23
fully available locally   = 0
RGB files present         = 0
PBM masks present         = 0
downloads performed       = false
generation performed      = false
```

Therefore the next step is data acquisition, not identity substitution.

## Acquisition target

Because local availability is uniformly zero across the eligible universe, it cannot bias identity selection. Retain the already-frozen first ten canonical eligible IDs:

```text
022_windex_bottle
028_skillet_lid
030_fork
031_spoon
032_knife
033_spatula
038_padlock
040_large_marker
042_adjustable_wrench
043_phillips_screwdriver
```

## Source family

Use only Berkeley/YCB **raw RGB-D** archives (`berkeley_rgbd`).

This source family is required because it contains the `NP*` RGB JPG images and PBM masks matching the R2.10-B reconstructed contract. High-resolution Canon `N*` archives and processed mesh packages are not substitutes.

Canonical URL template:

```text
http://ycb-benchmarks.s3-website-us-east-1.amazonaws.com/data/
  berkeley/<object>/<object>_berkeley_rgbd.tgz
```

The URL construction is pinned to public YCB downloader source:

```text
idiap/ppsdf
ycb_downloader.py
Git blob ff8adb2a2b0c8503a760cf6a5f1d577bc8bfffa7
```

## C2 does not download datasets

For each of the ten archives:

1. issue HEAD;
2. if HEAD is unsupported, issue GET with `Range: bytes=0-0`;
3. record requested/final URL, HTTP status, probe method, and content length;
4. record local free disk space.

No archive body may be downloaded beyond a one-byte range fallback.

## PASS

```text
REMOTE_ACQUISITION_PREFLIGHT_PASS
```

only if all ten archive URLs are reachable and report a positive compressed size.

## After PASS

R2.10-C3 may implement **selective acquisition**:

- one archive at a time;
- SHA256 archive;
- list members;
- extract only the 10 frozen JPG + 10 frozen PBM members;
- SHA256 extracted files;
- delete archive;
- rerun the frozen local 100-case preflight.

This avoids retaining full RGB-D archives and does not change the source-view contract.

## Boundary

No labels, reconstruction, scoring, holdout, or image generation in C2.
