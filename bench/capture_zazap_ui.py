#!/usr/bin/env python3
"""Capture the deterministic Zazap UI: every theme, the responsive sizes and every screen.

Each picture is one run of the release binary with --ephemeral and a --state script, so a run
never reads or writes the user's preferences. Runs are independent and four go at a time.
"""
import argparse
import concurrent.futures
import pathlib
import struct
import subprocess
import sys
import zlib

THEMES = ["classic-dark", "classic-light", "minimal-light", "minimal-dark"]
# name, theme, width and height in points (half the picture's pixels), state
RESPONSIVE = [
    ("1280x720-classic-dark", "classic-dark", 640, 360, ""),
    ("1920x1080-classic-dark", "classic-dark", 960, 540, ""),
    ("1920x1080-minimal-light-preview", "minimal-light", 960, 540, "chat:1,preview:3"),
    ("scale125-classic-dark", "classic-dark", 634, 397, ""),
    ("scale150-minimal-dark", "minimal-dark", 528, 331, ""),
    ("zoom75-classic-light", "classic-light", 793, 496, "zoom:75"),
    ("zoom150-classic-dark", "classic-dark", 793, 496, "zoom:150"),
    ("zoom200-minimal-dark", "minimal-dark", 793, 496, "zoom:200"),
    ("narrow-list-minimal-light", "minimal-light", 360, 496, "list"),
    ("narrow-chat-classic-dark", "classic-dark", 360, 496, "chat:0"),
    ("narrow-settings-classic-light", "classic-light", 360, 496, "settings:appearance"),
]
# Every screen once, spread over the four themes.
SCREENS = [
    ("link-qr", "classic-dark", "link:qr"),
    ("link-expired", "minimal-dark", "link:expired"),
    ("link-phone", "classic-light", "link:phone"),
    ("link-code", "minimal-light", "link:code"),
    ("link-failed", "classic-dark", "link:failed"),
    ("chat-media", "classic-dark", "chat:1"),
    ("chat-files", "minimal-light", "chat:5"),
    ("chat-draft", "classic-light", "draft:uma|duas|tres"),
    ("chat-sent", "minimal-dark", "draft:oi,send"),
    ("search-empty", "minimal-light", "search:zzz"),
    ("filter-unread", "classic-light", "filter:unread"),
    ("privacy", "classic-dark", "privacy"),
    ("english", "minimal-light", "locale:en"),
    ("menu-main", "classic-light", "menu:main"),
    ("menu-message", "classic-dark", "menu:message:3"),
    ("menu-emoji", "minimal-dark", "menu:emoji"),
    ("attach-error", "minimal-light", "attach:/nao/existe.pdf"),
    ("confirm-unlink", "minimal-dark", "settings:devices,menu:unlink"),
    ("preview-pdf", "classic-dark", "chat:1,preview:3"),
    ("preview-pdf-page-3", "minimal-light", "chat:1,preview:3,page:2"),
    ("preview-image", "minimal-dark", "chat:1,preview:4"),
    ("preview-damaged", "classic-light", "chat:5,preview:1"),
    ("preview-unsupported", "classic-dark", "chat:5,preview:2"),
    ("preview-missing", "minimal-light", "chat:6,preview:1"),
    ("status", "minimal-dark", "section:status,pick:1"),
    ("channels", "classic-light", "section:channels,pick:1"),
    ("communities", "classic-dark", "section:communities"),
    ("archived", "minimal-light", "section:archived"),
    ("starred", "minimal-dark", "section:starred"),
    ("calls", "classic-light", "section:calls"),
    ("call-ringing", "classic-dark", "ring"),
    ("call-active", "minimal-light", "call:voice,answer"),
    ("business", "classic-dark", "section:business,product:1"),
    ("settings-appearance", "classic-dark", "settings:appearance"),
    ("settings-general", "minimal-light", "settings:general"),
    ("settings-notifications", "classic-light", "desktop,settings:notifications"),
    ("settings-privacy", "minimal-dark", "settings:privacy"),
    ("settings-network", "classic-dark", "settings:network,proxy"),
    ("settings-devices", "minimal-light", "settings:devices"),
    ("notifications-unavailable", "minimal-dark", "settings:notifications"),
    ("voice-playing", "classic-dark", "chat:3,hear:2:9000"),
    ("voice-recording", "classic-light", "chat:3,tape:7300"),
    ("voice-no-microphone", "minimal-dark", "chat:3,tape:0:none"),
    ("lock-create", "minimal-light", "settings:privacy,lock:create"),
    ("lock-screen", "classic-dark", "lock:set,lock:on"),
    ("lock-wrong", "minimal-dark", "lock:set,lock:on,lock:wrong"),
    ("lang-de-settings", "classic-light", "locale:de,desktop,settings:notifications"),
    ("lang-ru-business", "classic-dark", "locale:ru,section:business,product:1"),
    ("arabic-emoji", "minimal-light", "chat:0,receive:0:مرحبا 👋 كيف حالك اليوم؟ 😀,receive:0:שלום לכולם ❤️🎉"),
]


def chunks(data):
    at = 8
    while at < len(data):
        size = struct.unpack(">I", data[at:at + 4])[0]
        yield data[at + 4:at + 8], data[at + 8:at + 8 + size]
        at += size + 12


def repack(path: pathlib.Path):
    """Compress the same pixels harder and return the picture's size."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"not a PNG: {path}")
    out, body, head = [data[:8]], b"", b""
    for kind, part in chunks(data):
        if kind == b"IHDR":
            head = part
        elif kind == b"IDAT":
            body += part
    for kind, part in ((b"IHDR", head), (b"IDAT", zlib.compress(zlib.decompress(body), 9)), (b"IEND", b"")):
        out.append(struct.pack(">I", len(part)) + kind + part + struct.pack(">I", zlib.crc32(kind + part)))
    small = b"".join(out)
    if len(small) < len(data):
        path.write_bytes(small)
    return struct.unpack(">II", head[:8])


def capture(binary: pathlib.Path, job):
    out, theme, width, height, state = job
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(binary), "--theme", theme, "--width", str(width), "--height", str(height), "--ephemeral"]
    if state:
        cmd += ["--state", state]
    subprocess.run(cmd + ["--screenshot", str(out)], check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    size = repack(out)
    return f"{theme:14s} {width}x{height} pt -> {size[0]}x{size[1]} px  {out}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--binary", required=True)
    ap.add_argument("--out", default="docs/design/zazap/captures")
    ap.add_argument("--only", default="", help="capture only the pictures whose path contains this text")
    args = ap.parse_args()
    binary = pathlib.Path(args.binary).resolve()
    out = pathlib.Path(args.out)
    jobs = [(out / f"{t}.png", t, 793, 496, "") for t in THEMES]
    jobs += [(out / "responsive" / f"{n}.png", t, w, h, state) for n, t, w, h, state in RESPONSIVE]
    jobs += [(out / "screens" / f"{n}.png", t, 793, 496, state) for n, t, state in SCREENS]
    jobs = [j for j in jobs if args.only in str(j[0])]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for line in pool.map(lambda j: capture(binary, j), jobs):
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
