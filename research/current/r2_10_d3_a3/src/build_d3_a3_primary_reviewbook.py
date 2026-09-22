from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import zlib
from pathlib import Path

from PIL import Image

STAGE = "R2.10-D3-A3-M5-PRIMARY-REVIEWBOOK"
PASS_VERDICT = "D3_A3_PRIMARY_REVIEWBOOK_EXPORT_PASS"
AUTH_TOKEN = "R2.10-D3-A3-M5-PRIMARY-REVIEW-v1"

EXPECTED_REVIEWER_BUNDLE_DIGEST = "61f00c26f1f4a6e66e8c26210a496330ce3bd9192adf544ef5392c90ac2a17e6"
EXPECTED_REVIEWER_ZIP_SHA256 = "4b8bf884e8699d655446573a1bdd8709a24ab5be322c0bec8052d4fefc7f6786"
EXPECTED_CASES = 100
REVIEW_IDS = [f"R{i:03d}" for i in range(1, 101)]

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def require(cond: bool, msg: str):
    if not cond:
        raise RuntimeError(msg)

def bundle_digest(root: Path) -> str:
    rows = []
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        rel = str(p.relative_to(root)).replace("\\", "/")
        rows.append(f"{rel}\0{sha256_file(p)}\0{p.stat().st_size}\n")
    return hashlib.sha256("".join(rows).encode("utf-8")).hexdigest()

def write_obj(f, offsets, obj_num: int, body: bytes):
    offsets[obj_num] = f.tell()
    f.write(f"{obj_num} 0 obj\n".encode("ascii"))
    f.write(body)
    if not body.endswith(b"\n"):
        f.write(b"\n")
    f.write(b"endobj\n")

def build_lossless_pdf(case_sheets: list[tuple[str, Path]], out_pdf: Path) -> list[dict]:
    # Minimal PDF 1.4 with one losslessly Flate-compressed RGB image per page.
    # No resampling and no JPEG transform are used.
    n = len(case_sheets)
    total_objs = 2 + 3 * n
    offsets = [0] * (total_objs + 1)
    page_rows = []

    with out_pdf.open("wb") as f:
        f.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

        write_obj(f, offsets, 1, b"<< /Type /Catalog /Pages 2 0 R >>\n")
        kids = " ".join(f"{3 + 3*i} 0 R" for i in range(n))
        pages_body = f"<< /Type /Pages /Count {n} /Kids [ {kids} ] >>\n".encode("ascii")
        write_obj(f, offsets, 2, pages_body)

        for i, (rid, image_path) in enumerate(case_sheets):
            page_obj = 3 + 3 * i
            image_obj = page_obj + 1
            content_obj = page_obj + 2

            with Image.open(image_path) as im:
                rgb = im.convert("RGB")
                width, height = rgb.size
                raw = rgb.tobytes()
            raw_sha = hashlib.sha256(raw).hexdigest()
            compressed = zlib.compress(raw, level=9)

            page_body = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] "
                f"/Resources << /XObject << /Im0 {image_obj} 0 R >> >> "
                f"/Contents {content_obj} 0 R >>\n"
            ).encode("ascii")
            write_obj(f, offsets, page_obj, page_body)

            img_header = (
                f"<< /Type /XObject /Subtype /Image /Width {width} /Height {height} "
                f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
                f"/Length {len(compressed)} >>\nstream\n"
            ).encode("ascii")
            img_body = img_header + compressed + b"\nendstream\n"
            write_obj(f, offsets, image_obj, img_body)

            content = f"q\n{width} 0 0 {height} 0 0 cm\n/Im0 Do\nQ\n".encode("ascii")
            content_body = f"<< /Length {len(content)} >>\nstream\n".encode("ascii") + content + b"endstream\n"
            write_obj(f, offsets, content_obj, content_body)

            page_rows.append({
                "page_number": i + 1,
                "review_id": rid,
                "case_sheet_path": str(image_path),
                "case_sheet_png_sha256": sha256_file(image_path),
                "decoded_rgb_sha256": raw_sha,
                "width": width,
                "height": height,
            })

        xref = f.tell()
        f.write(f"xref\n0 {total_objs + 1}\n".encode("ascii"))
        f.write(b"0000000000 65535 f \n")
        for obj_num in range(1, total_objs + 1):
            f.write(f"{offsets[obj_num]:010d} 00000 n \n".encode("ascii"))
        f.write(
            f"trailer\n<< /Size {total_objs + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n".encode("ascii")
        )

    return page_rows

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--authorization", required=True)
    ap.add_argument("--reviewer-root", default=r"D:\I2A\r2_10_d3_a3_review_package\reviewer")
    ap.add_argument("--reviewer-zip", default=r"D:\I2A\r2_10_d3_a3_review_package\reviewer_bundle.zip")
    ap.add_argument("--out-root", default=r"D:\I2A\r2_10_d3_a3_primary_review")
    args = ap.parse_args()

    auth = read_json(Path(args.authorization))
    require(auth.get("status") == "AUTHORIZED_PRIMARY_REVIEWBOOK_AND_REVIEW", "M5 authorization inactive")
    require(auth.get("authorized") is True, "M5 authorization false")
    require(auth.get("authorization_token") == AUTH_TOKEN, "M5 token mismatch")
    require(auth.get("review_authorized") is True, "primary review not authorized")
    require(auth.get("private_mapping_access_authorized") is False, "private mapping access must remain forbidden")
    require(auth.get("scoring_authorized") is False, "scoring must remain closed")
    require(auth.get("holdout100") == "SEALED", "holdout state mismatch")

    reviewer_root = Path(args.reviewer_root)
    reviewer_zip = Path(args.reviewer_zip)
    out_root = Path(args.out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    pdf_path = out_root / "d3_a3_primary_reviewbook.pdf"
    result_path = out_root / "reviewbook_result.json"

    if result_path.is_file():
        existing = read_json(result_path)
        if (
            existing.get("verdict") == PASS_VERDICT
            and existing.get("reviewer_bundle_digest") == EXPECTED_REVIEWER_BUNDLE_DIGEST
            and existing.get("reviewer_zip_sha256") == EXPECTED_REVIEWER_ZIP_SHA256
            and existing.get("holdout100") == "SEALED"
            and pdf_path.is_file()
            and sha256_file(pdf_path) == existing.get("reviewbook_pdf_sha256")
        ):
            print(json.dumps(existing, indent=2))
            return 0
        raise RuntimeError("existing reviewbook result is not an admissible completed result")

    require(reviewer_root.is_dir(), f"reviewer root missing: {reviewer_root}")
    require(reviewer_zip.is_file(), f"reviewer ZIP missing: {reviewer_zip}")
    require(bundle_digest(reviewer_root) == EXPECTED_REVIEWER_BUNDLE_DIGEST, "reviewer bundle digest mismatch")
    require(sha256_file(reviewer_zip) == EXPECTED_REVIEWER_ZIP_SHA256, "reviewer ZIP SHA mismatch")

    manifest_path = reviewer_root / "REVIEWER_MANIFEST.json"
    require(manifest_path.is_file(), "REVIEWER_MANIFEST.json missing")
    manifest = read_json(manifest_path)
    require(manifest.get("case_count") == EXPECTED_CASES, "reviewer manifest case_count mismatch")
    require(manifest.get("views_per_case") == 26, "reviewer manifest views_per_case mismatch")
    require(manifest.get("holdout100") == "SEALED", "reviewer manifest holdout mismatch")
    rows = manifest.get("cases", [])
    require(len(rows) == EXPECTED_CASES, "reviewer manifest row count mismatch")
    ids = [x.get("review_id") for x in rows]
    require(ids == REVIEW_IDS, "reviewer IDs/order mismatch")

    case_sheets = []
    for rid in REVIEW_IDS:
        d = reviewer_root / rid
        require(d.is_dir(), f"reviewer case directory missing: {rid}")
        sheet = d / "case_sheet.png"
        require(sheet.is_file(), f"case sheet missing: {rid}")
        # Required exact evidence remains present beside the presentation sheet.
        require((d / "source.png").is_file(), f"source missing: {rid}")
        require((d / "source_zoom.png").is_file(), f"source zoom missing: {rid}")
        for i in range(1, 27):
            require((d / f"view_{i:02d}.png").is_file(), f"view {i:02d} missing: {rid}")
        case_sheets.append((rid, sheet))

    # Prevent accidental reuse of a stale reviewbook.
    require(not pdf_path.exists(), f"reviewbook PDF already exists without admissible result: {pdf_path}")

    pages = build_lossless_pdf(case_sheets, pdf_path)
    require(len(pages) == EXPECTED_CASES, "reviewbook page count mismatch")

    page_manifest = {
        "stage": STAGE,
        "status": "READY_FOR_PRIMARY_REVIEW",
        "case_count": EXPECTED_CASES,
        "page_count": EXPECTED_CASES,
        "page_order": REVIEW_IDS,
        "pages": pages,
        "reviewer_bundle_digest": EXPECTED_REVIEWER_BUNDLE_DIGEST,
        "reviewer_zip_sha256": EXPECTED_REVIEWER_ZIP_SHA256,
        "reviewbook_pdf": str(pdf_path),
        "reviewbook_pdf_sha256": sha256_file(pdf_path),
        "reviewbook_pdf_bytes": pdf_path.stat().st_size,
        "presentation_transform": "lossless decoded-RGB embedding of existing case_sheet.png; one opaque review ID per page; no resampling",
        "private_mapping_accessed": False,
        "review_performed": False,
        "labels_materialized": False,
        "scoring_performed": False,
        "holdout_accessed": False,
        "holdout100": "SEALED",
    }

    result = dict(page_manifest)
    result["status"] = "COMPLETE"
    result["verdict"] = PASS_VERDICT
    result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "stage": STAGE,
        "verdict": PASS_VERDICT,
        "case_count": EXPECTED_CASES,
        "page_count": EXPECTED_CASES,
        "reviewbook_pdf": str(pdf_path),
        "reviewbook_pdf_sha256": result["reviewbook_pdf_sha256"],
        "reviewbook_pdf_bytes": result["reviewbook_pdf_bytes"],
        "private_mapping_accessed": False,
        "review_performed": False,
        "labels_materialized": False,
        "holdout100": "SEALED",
    }, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
