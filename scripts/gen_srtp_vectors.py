#!/usr/bin/env python3
"""Writes sealed call packets made with the `cryptography` library, for pkg/wartc's tests.

    ~/.pyenv/shims/python3 scripts/gen_srtp_vectors.py [--check]

Developer tool only: RFC 3711 publishes values for the key stream and the keys but not for whole
packets, so these are made by a second implementation written from the text of the RFC.
"""
import hashlib
import hmac
import pathlib
import struct
import sys

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "pkg/wartc/srtp_vectors_tests.blood"
KEY, SALT = bytes.fromhex("E1F97A0D3E018BE0D64FA32C06DE4139"), bytes.fromhex("0EC675AD498AFEEBB6960B3AABE6")


def stream(key, start, n):
    return Cipher(algorithms.AES(key), modes.CTR(start)).encryptor().update(bytes(n))


def derive(label, n):
    start = int.from_bytes(SALT, "big") ^ label << 48
    return stream(KEY, (start << 16).to_bytes(16, "big"), n)


CIPHER, AUTH, MASK = derive(0, 16), derive(1, 20), derive(2, 14)


def protect(packet, header, turn):
    sequence, _, source = struct.unpack(">HII", packet[2:12])
    iv = int.from_bytes(MASK, "big") << 16 ^ source << 64 ^ (turn << 16 | sequence) << 16
    body = packet[:header] + bytes(a ^ b for a, b in zip(packet[header:], stream(CIPHER, iv.to_bytes(16, "big"), len(packet) - header)))
    return body + hmac.new(AUTH, body + struct.pack(">I", turn), hashlib.sha1).digest()[:10]


def rtp(sequence, size, extension=b"", sources=()):
    head = bytes([0x80 | (16 if extension else 0) | len(sources), 111]) + struct.pack(">HII", sequence, 1000 + sequence * 960 & 0xFFFFFFFF, 0xCAFEBABE)
    head += b"".join(struct.pack(">I", s) for s in sources) + extension
    return head + bytes((sequence + i * 3) & 255 for i in range(size)), len(head)


rows = []
# In order, across the point where the 16-bit number starts again.
for sequence, turn, size in ((65533, 0, 0), (65534, 0, 1), (65535, 0, 160), (0, 1, 33), (1, 1, 1200), (20000, 1, 20), (20001, 1, 17)):
    extra = dict(extension=b"\xbe\xde\x00\x01\x10\xff\x00\x00", sources=(7, 8)) if sequence == 1 else {}
    packet, header = rtp(sequence, size, **extra)
    rows.append(f'        ("{packet.hex()}", "{protect(packet, header, turn).hex()}"),')
text = "\n".join(["/// Written by scripts/gen_srtp_vectors.py with the `cryptography` library. Do not edit.", "namespace wartc", "", "/// Packets before and after sealing, in the order they are sent.", "priv fn srtp_vectors() -> Vec<(str, str)> {", "    [", *rows, "    ]", "}", ""])
if "--check" in sys.argv:
    if OUT.read_text() != text:
        sys.exit(f"{OUT.relative_to(ROOT)} is out of date: run scripts/gen_srtp_vectors.py")
    print(f"ok: {len(rows)} packets")
else:
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} packets")
