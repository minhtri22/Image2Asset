from __future__ import annotations

import tempfile
from pathlib import Path
from PIL import Image
from product_entrypoint_lib import prepare_rgba_input, safe_stem


def test_prepare_rgba_accepts_transparent_foreground():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        src = root / "input.png"
        dst = root / "prepared" / "source_rgba.png"
        im = Image.new("RGBA", (32, 24), (0, 0, 0, 0))
        for y in range(5, 20):
            for x in range(8, 25):
                im.putpixel((x, y), (220, 50, 30, 255))
        im.save(src)
        result = prepare_rgba_input(src, dst)
        assert dst.is_file()
        assert result["alpha_min"] == 0
        assert result["alpha_max"] == 255
        assert result["foreground_bbox"] == [8, 5, 25, 20]


def test_prepare_rgba_rejects_fully_opaque_input():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        src = root / "opaque.png"
        Image.new("RGB", (16, 16), (255, 255, 255)).save(src)
        try:
            prepare_rgba_input(src, root / "out.png")
        except RuntimeError as exc:
            assert "transparent-background PNG/RGBA" in str(exc)
        else:
            raise AssertionError("opaque input must be rejected in MVP v0")


def test_safe_stem():
    assert safe_stem(Path("My object #1.png")) == "My_object_1"



def test_discover_inputs_accepts_three_pngs():
    from run_product_entrypoint import discover_inputs
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for i in range(3):
            Image.new("RGBA", (8, 8), (255, 0, 0, 0)).save(root / f"case_{i}.png")
        paths = discover_inputs(root, None)
        assert len(paths) == 3


def test_discover_inputs_rejects_four_pngs():
    from run_product_entrypoint import discover_inputs
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for i in range(4):
            Image.new("RGBA", (8, 8), (255, 0, 0, 0)).save(root / f"case_{i}.png")
        try:
            discover_inputs(root, None)
        except RuntimeError as exc:
            assert "1-3 PNG inputs" in str(exc)
        else:
            raise AssertionError("four PNG inputs must be rejected for bounded MVP smoke")


TESTS = [
    test_prepare_rgba_accepts_transparent_foreground,
    test_prepare_rgba_rejects_fully_opaque_input,
    test_safe_stem,
    test_discover_inputs_accepts_three_pngs,
    test_discover_inputs_rejects_four_pngs,
]


if __name__ == "__main__":
    failed = []
    for test in TESTS:
        try:
            test()
            print("PASS", test.__name__)
        except Exception as exc:
            failed.append((test.__name__, repr(exc)))
            print("FAIL", test.__name__, exc)
    print("SUMMARY", len(TESTS) - len(failed), "pass", len(failed), "fail")
    raise SystemExit(1 if failed else 0)