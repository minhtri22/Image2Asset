from __future__ import annotations

import argparse
import importlib.metadata
import json
import time
from pathlib import Path

from PIL import Image


def main() -> int:
    ap = argparse.ArgumentParser(description="Image2Asset A-lite local background-removal worker")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--model", default="birefnet-general-lite")
    args = ap.parse_args()

    source = Path(args.input).resolve()
    output = Path(args.output).resolve()
    if not source.is_file():
        raise RuntimeError(f"input missing: {source}")

    from rembg import new_session, remove

    started = time.time()
    session = new_session(args.model)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = remove(source.read_bytes(), session=session, force_return_bytes=True)
    output.write_bytes(result)

    with Image.open(output) as im:
        rgba = im.convert("RGBA")
        alpha = rgba.getchannel("A")
        lo, hi = alpha.getextrema()
        bbox = alpha.getbbox()
        width, height = rgba.size
        nonzero = sum(1 for value in alpha.getdata() if value > 0)

    if hi <= 0 or lo >= 255 or bbox is None:
        raise RuntimeError("background model did not produce a meaningful foreground alpha matte")

    print(json.dumps({
        "status": "PASS",
        "backend": "rembg",
        "rembg_version": importlib.metadata.version("rembg"),
        "model": args.model,
        "elapsed_seconds": time.time() - started,
        "width": width,
        "height": height,
        "alpha_min": lo,
        "alpha_max": hi,
        "foreground_fraction_nonzero": nonzero / max(width * height, 1),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
