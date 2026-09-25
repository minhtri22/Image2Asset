from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"D:\I2A\product_ns_v1\usability_envelope_v0_1")
CSV = ROOT / "PRODUCT_USABILITY_ENVELOPE_V0_1_UAT.csv"
SUMMARY = ROOT / "PRODUCT_USABILITY_ENVELOPE_V0_1_SUMMARY.json"
OUT = ROOT / "PRODUCT_USABILITY_ENVELOPE_V0_1_UAT_SUMMARY.json"

ALLOWED_VERDICTS = {"USABLE","USABLE_WITH_MINOR_DEFECTS","NOT_USABLE"}
ALLOWED_EFFECTS = {"HELPED","NEUTRAL","HARMED","NOT_APPLICABLE"}


def main() -> int:
    if not CSV.is_file() or not SUMMARY.is_file():
        raise RuntimeError("run envelope first")
    base = json.loads(SUMMARY.read_text(encoding="utf-8"))
    with CSV.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    incomplete = [r["slot_id"] for r in rows if not (r.get("uat_verdict") or "").strip()]
    invalid_verdict = [
        r["slot_id"] for r in rows
        if (r.get("uat_verdict") or "").strip()
        and r.get("uat_verdict") not in ALLOWED_VERDICTS
    ]
    if invalid_verdict:
        raise RuntimeError("UAT verdict invalid for: " + ", ".join(invalid_verdict))

    missing_effect = [
        r["slot_id"] for r in rows
        if (r.get("uat_verdict") or "").strip()
        and not (r.get("smart_mesh_visual_effect") or "").strip()
    ]
    if missing_effect:
        raise RuntimeError("Smart Mesh visual effect missing for reviewed rows: " + ", ".join(missing_effect))

    bad_effect = [
        r["slot_id"] for r in rows
        if (r.get("smart_mesh_visual_effect") or "").strip()
        and r.get("smart_mesh_visual_effect") not in ALLOWED_EFFECTS
    ]
    if bad_effect:
        raise RuntimeError("Smart Mesh visual effect invalid for: " + ", ".join(bad_effect))

    reviewed_rows = [r for r in rows if r.get("uat_verdict") in ALLOWED_VERDICTS]
    by_role = defaultdict(list)
    for r in reviewed_rows:
        by_role[r["mvp_role"]].append(r)

    def counts(group):
        return dict(Counter(r["uat_verdict"] for r in group))

    result = {
        "stage": "PRODUCT_USABILITY_ENVELOPE_V0_1_UAT",
        "status": "COMPLETE" if not incomplete else "PARTIAL_ADVISORY",
        "uat_gate_policy": "ADVISORY_NON_BLOCKING",
        "mvp_progression_blocked_by_uat": False,
        "case_count": len(rows),
        "reviewed_case_count": len(reviewed_rows),
        "pending_visual_review_count": len(incomplete),
        "pending_visual_review_slots": incomplete,
        "core_envelope": counts(by_role["CORE_ENVELOPE"]),
        "non_blocking_character_challenge": counts(by_role["NON_BLOCKING_CHARACTER_CHALLENGE"]),
        "dominant_defects": dict(Counter(r["dominant_defect"] for r in rows)),
        "smart_mesh_visual_effect": dict(Counter(r["smart_mesh_visual_effect"] for r in rows)),
        "core_usable_or_minor": sum(
            r["uat_verdict"] in {"USABLE","USABLE_WITH_MINOR_DEFECTS"}
            for r in by_role["CORE_ENVELOPE"]
        ),
        "core_count": len(by_role["CORE_ENVELOPE"]),
        "character_results_do_not_block_mvp": True,
        "not_usable_is_automatic_mvp_blocker": False,
        "true_blocker_definition": "systemic integrity failure that makes the product path unsafe or nonfunctional",
        "pipeline_summary_status": base.get("status"),
        "scientific_claim": False,
        "rows": rows,
    }
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("UAT SUMMARY :", OUT)
    print("STATUS      :", result["status"])
    print("REVIEWED    :", f'{result["reviewed_case_count"]}/{result["case_count"]}')
    print("PENDING     :", result["pending_visual_review_count"])
    print("CORE        :", result["core_envelope"])
    print("CHARACTER   :", result["non_blocking_character_challenge"])
    print("MVP BLOCKED :", result["mvp_progression_blocked_by_uat"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())