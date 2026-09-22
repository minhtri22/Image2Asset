# R2.10-D3-A3-M3 — Formal Close

Date: 2026-09-22

Status: **FORMALLY CLOSED / CANONICAL NEUTRAL-RENDER EVIDENCE COMPLETE**

The Lean M3 recovery/finalization macro returned:

`D3_A3_M3_LEAN_RECOVERY_FINALIZE_PASS`

Workstation result SHA-256:

`2db3da5c6138e30567a60e0fda4e325476f5c8cdc28c932c6282d688ab226bee`

Final canonical render inventory SHA-256:

`8c1b446956a25f84ef6025136915b0ca9189024c29b0af9becb257daeae1f33f`

Final render-set SHA-256:

`e55dc72dd3ced67580bc363df18cd13bdc772b4008a6fd2a39f70dd1ff14aa4d`

## Exact final evidence

- cases: 100
- views per case: 26
- canonical PNG count: 2,600
- original canonical prefix preserved byte-for-byte: 2,420 PNGs
- continuation PNGs admitted with no overwrite: 180
- temporary continuation PNGs verified: 182
- rendering performed by Lean finalization: false

The two cross-invocation overlap controls differed at PNG-container SHA level but decoded RGBA bytes were **exactly identical** for both controls. Alpha matched exactly and observed visible-RGB max delta was 0.

Therefore the prior byte-repeatability stop is classified:

`BYTE_REPEATABILITY_GUARD_TOO_STRICT_FOR_PRESENTATION_MATERIALIZATION`

This does not change the frozen renderer/input/view semantics or reviewer evidence.

## Scientific boundary

M3 evidence materialization is complete and formally closed.

No scoring, primary review or holdout access occurred during M3 finalization.

The next macro-stage may materialize and self-audit the blinded D3-A3 reviewer package from:

- exact M1 source RGBA;
- exact M3 canonical 26-view render evidence;
- frozen reviewer modality, presentation contract and rubric.

Primary review remains a separate scientific boundary and is not authorized by M3 close.

`holdout100 = SEALED`.
