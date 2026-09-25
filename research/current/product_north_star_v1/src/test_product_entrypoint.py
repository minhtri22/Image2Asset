from __future__ import annotations

import sys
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
        assert result["background_removal_applied"] is False


def test_prepare_rgba_opaque_requires_background_runtime():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        src = root / "opaque.jpg"
        Image.new("RGB", (16, 16), (255, 255, 255)).save(src)
        try:
            prepare_rgba_input(src, root / "out.png")
        except RuntimeError as exc:
            assert "A-lite background removal" in str(exc)
        else:
            raise AssertionError("opaque input must require A-lite runtime")


def test_prepare_rgba_opaque_uses_background_worker():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        src = root / "opaque.jpg"
        dst = root / "prepared" / "source_rgba.png"
        worker = root / "fake_worker.py"
        Image.new("RGB", (32, 24), (180, 180, 180)).save(src)
        worker.write_text(
            "import argparse,json\n"
            "from PIL import Image\n"
            "p=argparse.ArgumentParser();"
            "p.add_argument('--input');p.add_argument('--output');p.add_argument('--model');a=p.parse_args()\n"
            "im=Image.new('RGBA',(32,24),(0,0,0,0))\n"
            "for y in range(4,20):\n"
            "    for x in range(7,26): im.putpixel((x,y),(20,30,40,255))\n"
            "im.save(a.output)\n"
            "print(json.dumps({'status':'PASS','model':a.model}))\n",
            encoding="utf-8",
        )
        result = prepare_rgba_input(
            src,
            dst,
            background_python=Path(sys.executable),
            background_worker=worker,
            background_model="fake-model",
            background_model_home=root / "models",
        )
        assert result["background_removal_applied"] is True
        assert result["background_model"] == "fake-model"
        assert result["foreground_bbox"] == [7, 4, 26, 20]
        assert result["background_worker_metadata"]["status"] == "PASS"


def test_safe_stem():
    assert safe_stem(Path("My object #1.png")) == "My_object_1"


def test_discover_inputs_accepts_png_jpg_jpeg():
    from run_product_entrypoint import discover_inputs
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        Image.new("RGBA", (8, 8), (255, 0, 0, 0)).save(root / "a.png")
        Image.new("RGB", (8, 8), (255, 255, 255)).save(root / "b.jpg")
        Image.new("RGB", (8, 8), (255, 255, 255)).save(root / "c.jpeg")
        paths = discover_inputs(root, None)
        assert len(paths) == 3


def test_discover_inputs_rejects_four_images():
    from run_product_entrypoint import discover_inputs
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for i in range(4):
            Image.new("RGB", (8, 8), (255, 255, 255)).save(root / f"case_{i}.jpg")
        try:
            discover_inputs(root, None)
        except RuntimeError as exc:
            assert "1-3 image inputs" in str(exc)
        else:
            raise AssertionError("four inputs must be rejected for bounded MVP smoke")


TESTS = [
    test_prepare_rgba_accepts_transparent_foreground,
    test_prepare_rgba_opaque_requires_background_runtime,
    test_prepare_rgba_opaque_uses_background_worker,
    test_safe_stem,
    test_discover_inputs_accepts_png_jpg_jpeg,
    test_discover_inputs_rejects_four_images,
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
