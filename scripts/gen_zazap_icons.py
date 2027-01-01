#!/usr/bin/env python3
"""Compile docs/design/zazap/icons/*.svg into the native vector table.

The SVG files are the source of truth. `pkg/ui` has no runtime SVG loader and
adding a parser package would be a new dependency, so this standard-library
script lowers a small SVG subset to the primitives `ui.canvas` anti-aliases
(lines, quadratic curves, circular arcs) plus interior triangles for fills.

Usage:
  python3 scripts/gen_zazap_icons.py            # rewrite the generated table and the icon index
  python3 scripts/gen_zazap_icons.py --check    # fail when either is stale

Supported subset: <path> with absolute M L H V C A Z, <circle>, stroke-width,
stroke-linecap (butt|round), stroke/fill of none, currentColor, #RRGGBB and
var(--icon-knockout, ...). Anything else is an error, never silently dropped.
"""
from __future__ import annotations

import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "docs/design/zazap/icons"
MANIFEST = ICONS / "manifest.json"
OUT = ROOT / "apps/zazap-ui/icon_paths.blood"
INDEX = ICONS / "README.md"
INDEX_MARKS = ("<!-- icons:start -->", "<!-- icons:end -->")
NS = "{http://www.w3.org/2000/svg}"
TOLERANCE = 0.06  # maximum curve error, in SVG units
FILL_EDGE = 1.1  # width of the anti-aliased outline that covers a filled edge

INK_PRIMARY, INK_KNOCKOUT, INK_LITERAL = 0, 1, 2
OP_END, OP_LINE, OP_QUAD, OP_ARC, OP_TRI, OP_INK = range(6)
MAX_STROKES, MAX_TRIS = 256, 128


class SvgError(ValueError):
    pass


def tokens(data: str) -> list[str]:
    found = re.findall(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)", data)
    if re.sub(r"[\s,]+", "", data) != "".join(found):
        raise SvgError(f"unsupported path data: {data}")
    return found


def endpoint_arc(p0, rx, ry, large, sweep, p1):
    """SVG endpoint arc without rotation -> centre, radii, start and sweep."""
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    scale = math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
    if scale > 1:
        rx, ry = rx * scale, ry * scale
    num = max(0.0, (rx * ry) ** 2 - (rx * dy) ** 2 - (ry * dx) ** 2)
    den = (rx * dy) ** 2 + (ry * dx) ** 2
    k = math.sqrt(num / den) * (-1 if large == sweep else 1)
    cxp, cyp = k * rx * dy / ry, -k * ry * dx / rx
    cx, cy = cxp + (p0[0] + p1[0]) / 2, cyp + (p0[1] + p1[1]) / 2
    a0 = math.atan2((p0[1] - cy) / ry, (p0[0] - cx) / rx)
    a1 = math.atan2((p1[1] - cy) / ry, (p1[0] - cx) / rx)
    delta = a1 - a0
    if sweep and delta < 0:
        delta += math.tau
    if not sweep and delta > 0:
        delta -= math.tau
    return cx, cy, rx, ry, a0, delta


def ellipse_quads(cx, cy, rx, ry, a0, delta):
    count = max(1, math.ceil(abs(delta) / math.radians(30)))
    step = delta / count
    bulge = 1 / math.cos(step / 2)
    out = []
    for i in range(count):
        t0, t1 = a0 + step * i, a0 + step * (i + 1)
        mid = (t0 + t1) / 2
        at = lambda t, k=1.0: (cx + rx * k * math.cos(t), cy + ry * k * math.sin(t))
        out.append(("quad", at(t0), at(mid, bulge), at(t1)))
    return out


def cubic_quads(p0, c1, c2, p1):
    err = math.hypot(p1[0] - 3 * c2[0] + 3 * c1[0] - p0[0], p1[1] - 3 * c2[1] + 3 * c1[1] - p0[1])
    count = max(1, math.ceil((err * math.sqrt(3) / 36 / TOLERANCE) ** (1 / 3)))

    def point(t):
        u = 1 - t
        return tuple(u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d for a, b, c, d in zip(p0, c1, c2, p1))

    def tangent(t):
        u = 1 - t
        return tuple(3 * u * u * (b - a) + 6 * u * t * (c - b) + 3 * t * t * (d - c) for a, b, c, d in zip(p0, c1, c2, p1))

    out = []
    for i in range(count):
        t0, t1 = i / count, (i + 1) / count
        a, b = point(t0), point(t1)
        ta, tb = tangent(t0), tangent(t1)
        ctrl = tuple(((a[k] + b[k]) / 2) + (t1 - t0) * (ta[k] - tb[k]) / 4 for k in (0, 1))
        out.append(("quad", a, ctrl, b))
    return out


def parse_path(data: str):
    """Absolute path data -> list of (segments, closed)."""
    toks, i = tokens(data), 0
    subpaths, segs, cur, start, cmd = [], [], None, None, ""

    def num():
        nonlocal i
        i += 1
        return float(toks[i - 1])

    def flush(closed):
        nonlocal segs
        if segs:
            subpaths.append((segs, closed))
        segs = []

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
        elif cmd == "M":
            cmd = "L"
        if cmd == "M":
            flush(False)
            cur = start = (num(), num())
        elif cmd in "LHV":
            if cmd == "L":
                nxt = (num(), num())
            elif cmd == "H":
                nxt = (num(), cur[1])
            else:
                nxt = (cur[0], num())
            segs.append(("line", cur, nxt))
            cur = nxt
        elif cmd == "C":
            c1, c2, nxt = (num(), num()), (num(), num()), (num(), num())
            segs += cubic_quads(cur, c1, c2, nxt)
            cur = nxt
        elif cmd == "A":
            rx, ry, rot, large, sweep = num(), num(), num(), num(), num()
            nxt = (num(), num())
            if rot:
                raise SvgError("rotated arcs are not supported")
            cx, cy, rx, ry, a0, delta = endpoint_arc(cur, rx, ry, bool(large), bool(sweep), nxt)
            if abs(rx - ry) < 1e-6:
                segs.append(("arc", (cx, cy), rx, a0, a0 + delta))
            else:
                segs += ellipse_quads(cx, cy, rx, ry, a0, delta)
            cur = nxt
        elif cmd == "Z":
            if math.dist(cur, start) > 1e-6:
                segs.append(("line", cur, start))
            cur = start
            flush(True)
        else:
            raise SvgError(f"unsupported path command {cmd}")
    flush(False)
    return subpaths


def outline(segs):
    """Flatten a closed subpath to a polygon for filling."""
    pts = []
    for s in segs:
        if s[0] == "line":
            pts.append(s[2])
        elif s[0] == "quad":
            for k in (0.5, 1.0):
                pts.append(tuple((1 - k) ** 2 * a + 2 * k * (1 - k) * b + k * k * c for a, b, c in zip(*s[1:])))
        else:
            _, (cx, cy), r, a0, a1 = s
            n = max(2, math.ceil(abs(a1 - a0) / math.radians(24)))
            pts += [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(1, n + 1)]
    out = []
    for p in pts:
        if not out or math.dist(out[-1], p) > 0.02:
            out.append(p)
    if len(out) > 1 and math.dist(out[0], out[-1]) <= 0.02:
        out.pop()
    return out


def area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def inset(poly, d):
    """Offset a simple polygon inward by d with mitred corners."""
    if area(poly) < 0:
        poly = poly[::-1]
    out = []
    for prev, cur, nxt in zip(poly[-1:] + poly[:-1], poly, poly[1:] + poly[:1]):
        n0 = (-(cur[1] - prev[1]), cur[0] - prev[0])
        n1 = (-(nxt[1] - cur[1]), nxt[0] - cur[0])
        l0, l1 = math.hypot(*n0), math.hypot(*n1)
        n0, n1 = (n0[0] / l0, n0[1] / l0), (n1[0] / l1, n1[1] / l1)
        den = 1 + n0[0] * n1[0] + n0[1] * n1[1]
        den = max(den, 0.35)
        out.append((cur[0] + d * (n0[0] + n1[0]) / den, cur[1] + d * (n0[1] + n1[1]) / den))
    return out


def ear_clip(poly):
    idx, tris = list(range(len(poly))), []
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guard = 0
    while len(idx) > 3:
        guard += 1
        if guard > 4000:
            raise SvgError("fill is not a simple polygon")
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if cross(a, b, c) <= 1e-9:
                if abs(cross(a, b, c)) <= 1e-9:
                    idx.pop(k)
                    break
                continue
            inside = any(
                cross(a, b, poly[j]) >= 0 and cross(b, c, poly[j]) >= 0 and cross(c, a, poly[j]) >= 0
                for j in idx
                if j not in (i0, i1, i2)
            )
            if not inside:
                tris.append((a, b, c))
                idx.pop(k)
                break
    tris.append(tuple(poly[j] for j in idx))
    return tris


def ink_of(value: str):
    if value == "currentColor":
        return (INK_PRIMARY, 0, 0, 0)
    if value.startswith("var(--icon-knockout"):
        return (INK_KNOCKOUT, 0, 0, 0)
    if re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
        return (INK_LITERAL, *(int(value[k : k + 2], 16) for k in (1, 3, 5)))
    raise SvgError(f"unsupported paint {value}")


def compile_svg(path: Path):
    """One SVG -> (view box size, primitive list). Primitives keep float units."""
    root = ET.parse(path).getroot()
    x, y, w, h = (float(v) for v in root.get("viewBox").split())
    if x or y:
        raise SvgError("viewBox must start at the origin")
    prims, ink = [], (INK_PRIMARY, 0, 0, 0)

    def use(new):
        nonlocal ink
        if new != ink:
            prims.append(("ink", new))
            ink = new

    for el in root:
        tag = el.tag.removeprefix(NS)
        if tag == "title":
            continue
        get = lambda k, d=None: el.get(k, root.get(k, d))
        width, caps = float(get("stroke-width")), 1 if get("stroke-linecap") == "round" else 0
        if tag == "circle":
            cx, cy, r = (float(el.get(k)) for k in ("cx", "cy", "r"))
            if get("fill") != "none":
                use(ink_of(get("fill")))
                # A zero-length round line is an exact anti-aliased disc.
                prims.append(("line", (cx, cy), (cx, cy), 2 * r, 1))
            if get("stroke") != "none":
                use(ink_of(get("stroke")))
                prims.append(("arc", (cx, cy), r, 0.0, math.tau, width, 0))
            continue
        if tag != "path":
            raise SvgError(f"unsupported element <{tag}>")
        for segs, closed in parse_path(el.get("d")):
            if get("fill") != "none":
                if not closed:
                    raise SvgError("filled subpaths must be closed")
                use(ink_of(get("fill")))
                ring = inset(outline(segs), FILL_EDGE / 2)
                prims += [("tri", *t) for t in ear_clip(ring)]
                prims += [("line", a, b, FILL_EDGE, 1) for a, b in zip(ring, ring[1:] + ring[:1])]
            if get("stroke") != "none":
                use(ink_of(get("stroke")))
                prims += [(*s, width, caps) for s in segs]
    strokes = sum(p[0] in ("line", "quad", "arc") for p in prims)
    tris = sum(p[0] == "tri" for p in prims)
    if strokes > MAX_STROKES or tris > MAX_TRIS:
        raise SvgError(f"{strokes} strokes / {tris} triangles exceed one canvas")
    return (w, h), prims


def encode(prims) -> list[int]:
    c = lambda v: round(v * 100)
    rad = lambda v: round(v * 2000)
    out: list[int] = []
    for p in prims:
        if p[0] == "ink":
            out += [OP_INK, *p[1]]
        elif p[0] == "line":
            out += [OP_LINE, c(p[1][0]), c(p[1][1]), c(p[2][0]), c(p[2][1]), c(p[3]), p[4]]
        elif p[0] == "quad":
            out += [OP_QUAD, *(c(v) for q in p[1:4] for v in q), c(p[4]), p[5]]
        elif p[0] == "arc":
            out += [OP_ARC, c(p[1][0]), c(p[1][1]), c(p[2]), rad(p[3]), rad(p[4]), c(p[5]), p[6]]
        else:
            out += [OP_TRI, *(c(v) for q in p[1:4] for v in q)]
    out.append(OP_END)
    if any(not -32768 <= v <= 32767 for v in out):
        raise SvgError("coordinate outside the i16 table range")
    return out


def variant(name: str) -> str:
    return "".join(part.capitalize() for part in name.split("-"))


def generate() -> str:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    names = [icon["name"] for icon in manifest["icons"]]
    files = sorted(p.stem for p in ICONS.glob("*.svg"))
    if sorted(names) != files:
        raise SvgError(f"manifest and files disagree: {sorted(set(names) ^ set(files))}")
    table, starts, sizes = [], [], []
    for name in names:
        try:
            size, prims = compile_svg(ICONS / f"{name}.svg")
        except SvgError as error:
            raise SvgError(f"{name}.svg: {error}") from None
        starts.append(len(table))
        sizes.append(size)
        table += encode(prims)
    rows = [", ".join(f"{v}i16" for v in table[i : i + 14]) for i in range(0, len(table), 14)]
    lines = [
        "/// GENERATED by scripts/gen_zazap_icons.py from docs/design/zazap/icons/*.svg. Do not edit.",
        "/// Coordinates are SVG units x100, angles are radians x2000.",
        "namespace zazap_ui_app",
        "",
        "/// Every icon in the design set, in manifest order. `None` draws nothing.",
        "@derive(Copy, Eq, Show)",
        "pub enum Icon {",
        "    None,",
        *[f"    {variant(n)}," for n in names],
        "}",
        "",
        f"pub const ICON_COUNT: u64 = {len(names)}u64",
        "",
        "/// The offset of the icon's first operation in `ICON_OPS`, and its view box.",
        "pub fn icon_entry(icon: Icon) -> (u64, f32, f32) {",
        "    match icon {",
        f"        Icon.None => ({len(table) - 1}u64, 44.0, 44.0)",
        *[f"        Icon.{variant(n)} => ({s}u64, {w:.1f}, {h:.1f})" for n, s, (w, h) in zip(names, starts, sizes)],
        "    }",
        "}",
        "",
        "/// Every icon, for exhaustive drawing tests.",
        f"pub const ALL_ICONS: [Icon; {len(names)}] = [",
        *[f"    Icon.{variant(n)}," for n in names],
        "]",
        "",
        f"pub const ICON_OPS: [i16; {len(table)}] = [",
        *[f"    {r}," for r in rows],
        "]",
        "",
    ]
    return "\n".join(lines)


def index() -> str:
    """The icon table of icons/README.md, placed between its two markers."""
    rows = ["| Icon | File | Used in | Reference crop (image: x, y, w x h px) | Box | Stroke |", "|---|---|---|---|---|---|"]
    for icon in json.loads(MANIFEST.read_text(encoding="utf-8"))["icons"]:
        root = ET.parse(ICONS / icon["file"]).getroot()
        _, _, width, height = root.get("viewBox", "0 0 0 0").split()
        ref = icon.get("reference")
        crop = "none: drawn in the same style" if not ref else "{}: {}, {}, {} x {}".format(ref["image"][:2], *ref["crop"])
        rows.append(f'| ![]({icon["file"]}) | `{icon["file"]}` | {icon["use"]} | {crop} | {width} x {height} | {root.get("stroke-width", "fill")} |')
    text = INDEX.read_text(encoding="utf-8")
    start, end = (text.index(mark) for mark in INDEX_MARKS)
    return text[:start + len(INDEX_MARKS[0])] + "\n" + "\n".join(rows) + "\n" + text[end:]


def main(argv: list[str]) -> int:
    try:
        outputs = {OUT: generate(), INDEX: index()}
    except (SvgError, ValueError) as error:
        print(f"gen_zazap_icons: {error}", file=sys.stderr)
        return 1
    for path, text in outputs.items():
        if "--check" not in argv:
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)} ({len(text)} characters)")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            print(f"{path.relative_to(ROOT)} is stale; run scripts/gen_zazap_icons.py", file=sys.stderr)
            return 1
    if "--check" in argv:
        print("icon table and index are current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
