#!/usr/bin/env python3
"""Writes the digests of QR codes made by the `qrcode` Python library, for pkg/waqr's tests.

    python3 scripts/gen_qr_vectors.py            # rewrites pkg/waqr/qr_vectors_tests.blood
    python3 scripts/gen_qr_vectors.py --check    # fails when the file is out of date

Developer tool only. Each of the 40 sizes is made once full and once one byte short, with a
different mask each time; the digest covers every square of the code.
"""
import hashlib
import pathlib
import sys

import qrcode
from qrcode.util import MODE_8BIT_BYTE, QRData

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "pkg/waqr/qr_vectors_tests.blood"


def capacity(version):
    blocks = qrcode.base.rs_blocks(version, qrcode.constants.ERROR_CORRECT_L)
    bits = sum(b.data_count for b in blocks) * 8
    return (bits - 4 - (8 if version < 10 else 16)) // 8


def digest(version, count, mask):
    data = bytes((i * 7 + version) & 255 for i in range(count))
    code = qrcode.QRCode(version=version, error_correction=qrcode.constants.ERROR_CORRECT_L, mask_pattern=mask)
    code.add_data(QRData(data, mode=MODE_8BIT_BYTE), optimize=0)
    code.make(fit=False)
    squares = "".join("1" if c else "0" for row in code.modules for c in row)
    return hashlib.sha256(squares.encode()).hexdigest()


lines = ["/// Written by scripts/gen_qr_vectors.py with the `qrcode` Python library. Do not edit.", "namespace waqr", "", "/// Version, bytes, mask and SHA-256 of the squares, row by row, as 0 and 1.", "priv fn qr_vectors() -> Vec<(u64, u64, u64, str)> {", "    ["]
for version in range(1, 41):
    for count, mask in ((capacity(version), version % 8), (capacity(version) - 1, (version + 3) % 8)):
        lines.append(f'        ({version}u64, {count}u64, {mask}u64, "{digest(version, count, mask)}"),')
lines += ["    ]", "}", ""]
text = "\n".join(lines)
if "--check" in sys.argv:
    if OUT.read_text() != text:
        sys.exit(f"{OUT.relative_to(ROOT)} is out of date: run scripts/gen_qr_vectors.py")
    print("ok: 80 codes")
else:
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}: 80 codes")
