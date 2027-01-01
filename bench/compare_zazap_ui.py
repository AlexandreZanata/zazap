#!/usr/bin/env python3
"""Measure the captures against the design references: geometry, colours and icons.

Developer tool only: it needs Pillow and NumPy, and neither the app nor its tests use it.
Every number comes from running the same detector on both images:
  * geometry: the strongest colour step across a band, inside a small window around an edge;
  * colours: the median of a flat patch at the same coordinates;
  * icons: weighted overlap (intersection over union) of the ink in the reference crop listed in
    icons/manifest.json and in the capture, at the best shift of up to 18 px.
With --baseline the same measures run on an older set of captures, for a before/after table.
"""
import argparse
import json
import pathlib
import statistics
import sys

import numpy as np
from PIL import Image

DESIGN = pathlib.Path(__file__).resolve().parent.parent / "docs/design/zazap"
THEMES = ["classic-dark", "classic-light", "minimal-light", "minimal-dark"]
# A step below this (sum over R, G and B) is noise or anti-aliasing, not an edge.
MIN_STEP = 9.0
# How far an icon may have moved and still be compared, in image px.
REACH = 18

# name, axis of the edge position, band across the other axis, window along the axis (image px)
EDGES = [
    ("rail / sidebar line", "x", (640, 780), (60, 100)),
    ("sidebar / chat line", "x", (300, 312), (482, 502)),
    ("header line", "y", (900, 1300), (76, 100)),
    ("search box left", "x", (104, 112), (86, 104)),
    ("search box top", "y", (330, 440), (74, 96)),
    ("search box bottom", "y", (330, 440), (124, 144)),
    ("open chat row left", "x", (222, 232), (80, 96)),
    ("open chat row right", "x", (222, 232), (476, 490)),
    ("open chat row bottom", "y", (300, 420), (290, 310)),
    ("received bubble left", "x", (190, 200), (571, 586)),
    ("received bubble top", "y", (700, 800), (164, 182)),
    ("sent bubble top", "y", (1300, 1380), (268, 285)),
    ("sent bubble bottom", "y", (1300, 1380), (328, 346)),
    ("code block top", "y", (1000, 1150), (424, 446)),
    ("code header line", "y", (1000, 1150), (472, 488)),
    ("composer left", "x", (935, 945), (500, 524)),
    ("composer right", "x", (935, 945), (1554, 1580)),
    ("composer top", "y", (1000, 1300), (888, 914)),
    ("composer bottom", "y", (1000, 1300), (956, 982)),
]

# colour role in zazap-tokens.json -> flat patch (x0, y0, x1, y1)
PATCHES = {
    "rail": (4, 560, 14, 780),
    "panel": (300, 20, 380, 60),
    "field": (330, 95, 400, 122),
    "selected": (300, 222, 420, 232),
    "canvas": (1180, 840, 1200, 860),
    "nav": (14, 104, 20, 112),
    "received": (900, 184, 1000, 200),
    "sent": (1440, 284, 1550, 296),
    "code": (900, 540, 1200, 575),
}

def load(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(float)


def edge(img, axis, band, window):
    a = img[band[0]:band[1]] if axis == "x" else img[:, band[0]:band[1]].transpose(1, 0, 2)
    line = np.median(a, axis=0)[window[0]:window[1]]
    step = np.abs(np.diff(line, axis=0)).sum(axis=1)
    at = int(np.argmax(step))
    return window[0] + at + 1 if step[at] >= MIN_STEP else None


def patch(img, box):
    x0, y0, x1, y1 = box
    return np.median(img[y0:y1, x0:x1].reshape(-1, 3), axis=0)


def hex_of(rgb):
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in rgb)


def ink(img, box):
    """How far each pixel is from its background, from 0 to 1."""
    x, y, w, h = box
    grey = img[max(y, 0):y + h, max(x, 0):x + w].mean(axis=2)
    off = np.abs(grey - np.median(grey))
    top = np.percentile(off, 99.0)
    if top < 4.0:
        return np.zeros_like(off)
    out = np.clip(off / top, 0.0, 1.0)
    return np.where(out < 0.25, 0.0, out)


def overlap(ref, img, box):
    x, y, w, h = box
    want = ink(ref, box)
    best = (0.0, 0, 0)

    def probe(dx, dy):
        nonlocal best
        if abs(dx) > REACH or abs(dy) > REACH or x + dx < 0 or y + dy < 0 or x + dx + w > img.shape[1] or y + dy + h > img.shape[0]:
            return
        got = ink(img, (x + dx, y + dy, w, h))
        total = np.maximum(want, got).sum()
        score = float(np.minimum(want, got).sum() / total) if total else 0.0
        if score > best[0]:
            best = (score, dx, dy)

    for dy in range(-REACH, REACH + 1, 2):
        for dx in range(-REACH, REACH + 1, 2):
            probe(dx, dy)
    _, cx, cy = best
    for dy in range(cy - 1, cy + 2):
        for dx in range(cx - 1, cx + 2):
            probe(dx, dy)
    return best


def measure(captures, icons):
    out = {"edges": [], "colors": [], "icons": []}
    tokens = json.loads((DESIGN / "zazap-tokens.json").read_text())["themes"]
    for theme in THEMES:
        ref = load(DESIGN / tokens[theme]["reference"])
        img = load(captures / f"{theme}.png")
        for name, axis, band, window in EDGES:
            out["edges"].append((theme, name, edge(ref, axis, band, window), edge(img, axis, band, window)))
        for role, box in PATCHES.items():
            a, b = patch(ref, box), patch(img, box)
            token = tokens[theme]["colors"][role]
            out["colors"].append((theme, role, hex_of(a), token, hex_of(b), int(round(np.abs(a - b).max()))))
        for icon in icons:
            if pathlib.Path(tokens[theme]["reference"]).name == icon["reference"]["image"]:
                out["icons"].append((icon["name"], *overlap(ref, img, icon["reference"]["crop"])))
    return out


def summary(m):
    off = [abs(a - b) for _, _, a, b in m["edges"] if a is not None and b is not None]
    lost = sum(1 for _, _, a, b in m["edges"] if a is not None and b is None)
    shade = [row[5] for row in m["colors"]]
    marks = [row[1] for row in m["icons"]]
    return [
        ("edges found in both", f"{len(off)} of {len(off) + lost}"),
        ("mean edge offset (px at 2x)", f"{statistics.mean(off):.2f}"),
        ("largest edge offset (px at 2x)", f"{max(off)}"),
        ("edges within 2 px", f"{sum(1 for v in off if v <= 2)}"),
        ("mean colour difference (0-255)", f"{statistics.mean(shade):.1f}"),
        ("largest colour difference (0-255)", f"{max(shade)}"),
        ("mean icon overlap", f"{statistics.mean(marks):.3f}"),
        ("icons above 0.60 overlap", f"{sum(1 for v in marks if v > 0.6)} of {len(marks)}"),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--captures", type=pathlib.Path, default=DESIGN / "captures")
    ap.add_argument("--baseline", type=pathlib.Path)
    ap.add_argument("--json", type=pathlib.Path, help="also write every measurement here")
    args = ap.parse_args()
    icons = [i for i in json.loads((DESIGN / "icons/manifest.json").read_text())["icons"] if i.get("reference")]
    now = measure(args.captures, icons)
    print("| edge (px at 2x) | " + " | ".join(THEMES) + " |\n|---|" + "---|" * len(THEMES))
    for name, _, _, _ in EDGES:
        cells = []
        for theme in THEMES:
            a, b = next((a, b) for t, n, a, b in now["edges"] if t == theme and n == name)
            cells.append("-" if a is None else f"{a} / not found" if b is None else f"{a} / {b} ({b - a:+d})")
        print(f"| {name} | " + " | ".join(cells) + " |")
    print("\n| theme | role | reference | token | capture | difference |\n|---|---|---|---|---|---|")
    for row in now["colors"]:
        print("| " + " | ".join(str(v) for v in row) + " |")
    print("\n| icon | overlap | shift x | shift y |\n|---|---|---|---|")
    for name, score, dx, dy in sorted(now["icons"], key=lambda r: r[1]):
        print(f"| {name} | {score:.2f} | {dx:+d} | {dy:+d} |")
    old = measure(args.baseline, icons) if args.baseline else None
    print("\n| measure | " + ("before | now |\n|---|---|---|" if old else "now |\n|---|---|"))
    before = summary(old) if old else None
    for i, (name, value) in enumerate(summary(now)):
        print(f"| {name} | " + (f"{before[i][1]} | " if before else "") + f"{value} |")
    if args.json:
        args.json.write_text(json.dumps({"now": now, "before": old}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
