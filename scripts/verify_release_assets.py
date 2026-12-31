#!/usr/bin/env python3
"""Verify release artifacts: required files, SHA-256 manifest and <20 MiB size budget."""
import argparse
import hashlib
import json
import pathlib
import sys

REQUIRED = ("zazap-linux-x86_64", "zazap-windows-x86_64.exe", "SHA256SUMS")


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", help="release dist directory")
    ap.add_argument("--max-mib", type=float, default=20.0)
    args = ap.parse_args()
    root = pathlib.Path(args.dir)
    max_bytes = int(args.max_mib * 1024 * 1024)
    errors = []
    assets = []
    for name in REQUIRED:
        p = root / name
        if not p.is_file():
            errors.append(f"missing {name}")
            continue
        size = p.stat().st_size
        if size == 0:
            errors.append(f"empty {name}")
        if name != "SHA256SUMS" and size > max_bytes:
            errors.append(f"{name} exceeds {args.max_mib} MiB budget: {size} bytes")
        assets.append({"name": name, "bytes": size, "sha256": sha256(p)})
    manifest = {}
    sums = root / "SHA256SUMS"
    if sums.is_file():
        for line in sums.read_text().splitlines():
            if not line.strip():
                continue
            parts = line.split()
            if len(parts) != 2:
                errors.append("malformed SHA256SUMS line")
                continue
            digest, name = parts
            manifest[name.lstrip("*")] = digest
        for name in REQUIRED[:2]:
            p = root / name
            if p.is_file():
                if name not in manifest:
                    errors.append(f"SHA256SUMS missing {name}")
                elif manifest[name] != sha256(p):
                    errors.append(f"checksum mismatch for {name}")
    if errors:
        print(json.dumps({"ok": False, "errors": errors, "assets": assets}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "max_mib": args.max_mib, "assets": assets}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
