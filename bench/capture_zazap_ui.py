#!/usr/bin/env python3
"""Capture the deterministic Zazap UI scene for every theme and responsive size."""
import argparse
import pathlib
import subprocess
import sys

THEMES = ["classic-dark", "classic-light", "minimal-light", "minimal-dark"]
RESPONSIVE = [
    ("1280x720-classic-dark", "classic-dark", 640, 360),
    ("1920x1080-classic-dark", "classic-dark", 960, 540),
    ("scale125-classic-dark", "classic-dark", 634, 397),
    ("scale150-minimal-dark", "minimal-dark", 528, 331),
]


def png_size(path: pathlib.Path):
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"not a PNG: {path}")
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def capture(binary: pathlib.Path, theme: str, width: int, height: int, out: pathlib.Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(binary), "--theme", theme, "--width", str(width), "--height", str(height),
           "--ephemeral", "--screenshot", str(out)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    size = png_size(out)
    print(f"{theme:14s} {width}x{height} pt -> {size[0]}x{size[1]} px  {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", required=True)
    ap.add_argument("--out", default="docs/design/zazap/captures")
    args = ap.parse_args()
    binary = pathlib.Path(args.binary)
    out = pathlib.Path(args.out)
    for theme in THEMES:
        capture(binary, theme, 793, 496, out / f"{theme}.png")
    for name, theme, width, height in RESPONSIVE:
        capture(binary, theme, width, height, out / "responsive" / f"{name}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
