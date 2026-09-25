from __future__ import annotations

import json
import tempfile
from pathlib import Path

from product_web_runner import JobManager, is_under, progress_from_line, safe_suffix


def test_safe_suffix():
    assert safe_suffix("a.PNG") == ".png"
    assert safe_suffix("b.jpg") == ".jpg"
    assert safe_suffix("c.JPEG") == ".jpeg"
    try:
        safe_suffix("bad.gif")
    except ValueError:
        pass
    else:
        raise AssertionError("GIF must be rejected")


def test_progress_mapping():
    assert progress_from_line("  INPUT PREPARED    : x")[0] == "GENERATING_3D"
    assert progress_from_line("  RAW GLB           : x")[0] == "SMART_MESH"
    assert progress_from_line("  DECISION          : KEEP_REPAIRED")[0] == "FINALIZING"
    assert progress_from_line("  FINAL GLB         : x")[0] == "FINALIZING"
    assert progress_from_line(
        "ARCH        : A-LITE INPUT PREP -> LOCAL TRIPOSR -> SMART MESH V0.1 -> E-LITE -> FINAL GLB"
    ) == (None, None)


def test_is_under():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        inside = root / "a" / "b.txt"
        inside.parent.mkdir()
        inside.write_text("x", encoding="utf-8")
        assert is_under(inside, root)
        assert not is_under(root.parent / "outside.txt", root)


def test_result_paths_accepts_only_job_output():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        repo = root / "repo"
        repo.mkdir()
        jobs = root / "jobs"
        manager = JobManager(repo, jobs, powershell="unused")
        job_id = "0123456789abcdef"
        job_root = jobs / job_id
        output = job_root / "output"
        final = output / "case" / "final" / "asset.glb"
        prepared = output / "case" / "prepared" / "source_rgba.png"
        preview = output / "case" / "final" / "previews" / "a.png"
        for p in (final, prepared, preview):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"x")
        status = {
            "job_id": job_id,
            "status": "SUCCESS",
            "output_root": str(output),
            "final_glb": str(final),
            "prepared_rgba": str(prepared),
            "preview_paths": [str(preview)],
            "decision": "KEEP_RAW_NOOP",
            "selected": "RAW",
            "background_removal_applied": True,
        }
        job_root.mkdir(parents=True, exist_ok=True)
        (job_root / "job_status.json").write_text(json.dumps(status), encoding="utf-8")
        result = manager.result_paths(job_id)
        assert result["final_glb"] == final.resolve()
        assert result["prepared_rgba"] == prepared.resolve()
        assert result["preview_paths"] == [preview.resolve()]


TESTS = [
    test_safe_suffix,
    test_progress_mapping,
    test_is_under,
    test_result_paths_accepts_only_job_output,
]


if __name__ == "__main__":
    failed = []
    for test in TESTS:
        try:
            test()
            print("PASS", test.__name__)
        except Exception as exc:
            failed.append((test.__name__, repr(exc)))
            print("FAIL", test.__name__, repr(exc))
    print("SUMMARY", len(TESTS) - len(failed), "pass", len(failed), "fail")
    raise SystemExit(1 if failed else 0)