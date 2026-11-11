#!/usr/bin/env python3
"""Generate 700x700 PNG placeholders tinted from the site's primary colour.

    python3 gen_placeholders.py public/images
    python3 gen_placeholders.py public/images --base "#c46a3c"

No third-party deps: PNG chunks are built by hand so this runs on a bare
python3. Six descending tints keep the placeholder grid visually coherent with
whatever palette the brief chose, instead of clashing with it.
"""
import argparse
import os
import struct
import sys
import zlib

SIZE = 700
FALLBACK = (232, 180, 180)


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) != 6:
        raise ValueError(f"bad hex colour: {value}")
    return tuple(int(v[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def tint(rgb: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    """Mix toward white. factor 0.0 = original, 1.0 = white."""
    return tuple(  # type: ignore[return-value]
        int(round(c + (255 - c) * factor)) for c in rgb
    )


def chunk(tag: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def make_png(path: str, rgb: tuple[int, int, int]) -> None:
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    row = b"\x00" + bytes(rgb) * SIZE          # filter byte 0 + RGB pixels
    raw = row * SIZE
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(png)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--base", default="", help="primary colour, e.g. #c46a3c")
    ap.add_argument("--count", type=int, default=6)
    args = ap.parse_args()

    if args.base:
        try:
            base = hex_to_rgb(args.base)
        except ValueError as exc:
            print(f"FATAL: {exc}", file=sys.stderr)
            return 2
    else:
        base = FALLBACK

    os.makedirs(args.outdir, exist_ok=True)
    steps = [0.55, 0.5, 0.45, 0.62, 0.4, 0.35]
    for i in range(args.count):
        rgb = tint(base, steps[i % len(steps)])
        path = os.path.join(args.outdir, f"placeholder-{i + 1}.png")
        make_png(path, rgb)
        print(f"{path}  {os.path.getsize(path)} bytes  rgb{rgb}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
