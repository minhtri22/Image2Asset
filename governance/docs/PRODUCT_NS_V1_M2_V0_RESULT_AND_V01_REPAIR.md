# Product NS v1 — M2 v0 Smoke Result and v0.1 Repair

Date: 2026-09-24

## v0 smoke observation

The three-case MVP pipeline completed.

- 022_windex_bottle: structural targets improved, but the combined repair introduced 13 boundary edges, so E-lite correctly reverted to RAW.
- 051_large_clamp: repeated-index/zero-area defects improved and non-manifold count fell from 4 to 0, but the combined repair introduced 6 boundary edges, so E-lite correctly reverted to RAW.
- 062_dice: no targeted repair was needed; RAW was retained unchanged.

This is an engineering success for rollback behavior but exposes a design flaw in D v0: unrelated repair operations were bundled into one candidate.

## v0.1 change

D is now transactional:

1. REMOVE_TINY_COMPONENTS
2. REMOVE_DUPLICATE_FACES
3. REMOVE_DEGENERATE_FACES

Each operation is measured before and after. It is committed only if:

- its targeted metric improves;
- it introduces no new MSP active reason;
- boundary, non-manifold and winding-conflict counts do not worsen.

A rejected operation is rolled back locally while previously accepted safe operations remain.

This should allow a safe orphan-component cleanup to survive even when degenerate-face deletion would puncture a closed surface.

No scientific claim or new dataset is opened. The same three cases are reused for the next engineering smoke.
