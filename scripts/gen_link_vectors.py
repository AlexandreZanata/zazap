#!/usr/bin/env python3
"""Writes the expected bytes of the connection messages, made with Google's protobuf library.

    python3 scripts/gen_link_vectors.py            # rewrites pkg/waproto/link_vectors_tests.blood
    python3 scripts/gen_link_vectors.py --check    # fails when the file is out of date

Developer tool only. The field numbers are the ones of WAProto.proto (see THIRD_PARTY_NOTICES.md);
declaring them here a second time, and encoding with another library, is what makes the test
independent of pkg/waproto.
"""
import pathlib
import sys

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "pkg/waproto/link_vectors_tests.blood"
T = descriptor_pb2.FieldDescriptorProto
KINDS = {"bytes": T.TYPE_BYTES, "string": T.TYPE_STRING, "u32": T.TYPE_UINT32, "u64": T.TYPE_UINT64, "bool": T.TYPE_BOOL, "i32": T.TYPE_INT32}
SHAPES = {
    "ClientHello": [(1, "ephemeral", "bytes")],
    "ServerHello": [(1, "ephemeral", "bytes"), (2, "static", "bytes"), (3, "payload", "bytes")],
    "ClientFinish": [(1, "static", "bytes"), (2, "payload", "bytes")],
    "HandshakeMessage": [(2, "clientHello", ".ClientHello"), (3, "serverHello", ".ServerHello"), (4, "clientFinish", ".ClientFinish")],
    "NoiseCertificate": [(1, "details", "bytes"), (2, "signature", "bytes")],
    "CertChain": [(1, "leaf", ".NoiseCertificate"), (2, "intermediate", ".NoiseCertificate")],
    "Details": [(1, "serial", "u32"), (2, "issuerSerial", "u32"), (3, "key", "bytes"), (4, "notBefore", "u64"), (5, "notAfter", "u64")],
    "AppVersion": [(1, "primary", "u32"), (2, "secondary", "u32"), (3, "tertiary", "u32")],
    "History": [(3, "storageQuotaMb", "u32"), (4, "inlineInitialPayloadInE2EeMsg", "bool"), (6, "supportCallLogHistory", "bool")],
    "DeviceProps": [(1, "os", "string"), (2, "version", ".AppVersion"), (3, "platformType", "i32"), (4, "requireFullSync", "bool"), (5, "historySyncConfig", ".History")],
    "UserAgent": [(1, "platform", "i32"), (2, "appVersion", ".AppVersion"), (3, "mcc", "string"), (4, "mnc", "string"), (5, "osVersion", "string"), (7, "device", "string"), (8, "osBuildNumber", "string"), (10, "releaseChannel", "i32"), (11, "localeLanguageIso6391", "string"), (12, "localeCountryIso31661Alpha2", "string")],
    "WebInfo": [(4, "webSubPlatform", "i32")],
    "Pairing": [(1, "eRegid", "bytes"), (2, "eKeytype", "bytes"), (3, "eIdent", "bytes"), (4, "eSkeyId", "bytes"), (5, "eSkeyVal", "bytes"), (6, "eSkeySig", "bytes"), (7, "buildHash", "bytes"), (8, "deviceProps", "bytes")],
    "ClientPayload": [(1, "username", "u64"), (3, "passive", "bool"), (5, "userAgent", ".UserAgent"), (6, "webInfo", ".WebInfo"), (12, "connectType", "i32"), (13, "connectReason", "i32"), (18, "device", "u32"), (19, "devicePairingData", ".Pairing"), (33, "pull", "bool"), (41, "lidDbMigrated", "bool")],
    "Hmac": [(1, "details", "bytes"), (2, "hmac", "bytes"), (3, "accountType", "i32")],
    "Signed": [(1, "details", "bytes"), (2, "accountSignatureKey", "bytes"), (3, "accountSignature", "bytes"), (4, "deviceSignature", "bytes")],
    "Device": [(1, "rawId", "u32"), (2, "timestamp", "u64"), (3, "keyIndex", "u32"), (4, "accountType", "i32"), (5, "deviceType", "i32")],
}

file = descriptor_pb2.FileDescriptorProto(name="link.proto", syntax="proto2")
for name, fields in SHAPES.items():
    m = file.message_type.add(name=name)
    for number, field, kind in fields:
        f = m.field.add(name=field, number=number, label=T.LABEL_OPTIONAL)
        if kind.startswith("."):
            f.type, f.type_name = T.TYPE_MESSAGE, kind
        else:
            f.type = KINDS[kind]
pool = descriptor_pool.DescriptorPool()
pool.Add(file)
M = {n: message_factory.GetMessageClass(pool.FindMessageTypeByName(n)) for n in SHAPES}


def run(start, count):
    return bytes((start + i) & 255 for i in range(count))


version = dict(primary=2, secondary=3000, tertiary=1060740457)
props = M["DeviceProps"](os="Zazap", version=dict(primary=0, secondary=1, tertiary=0), platformType=7, requireFullSync=False, historySyncConfig=dict(storageQuotaMb=10240, inlineInitialPayloadInE2EeMsg=True, supportCallLogHistory=False))
agent = dict(platform=14, appVersion=version, mcc="000", mnc="000", osVersion="0.1", device="Desktop", osBuildNumber="0.1", releaseChannel=0, localeLanguageIso6391="en", localeCountryIso31661Alpha2="US")
common = dict(userAgent=agent, webInfo=dict(webSubPlatform=0), connectType=1, connectReason=1)
VECTORS = {
    "client_hello": M["HandshakeMessage"](clientHello=dict(ephemeral=run(1, 32))),
    "server_hello": M["HandshakeMessage"](serverHello=dict(ephemeral=run(2, 32), static=run(3, 48), payload=run(4, 200))),
    "client_finish": M["HandshakeMessage"](clientFinish=dict(static=run(5, 48), payload=run(6, 300))),
    "cert_chain": M["CertChain"](leaf=dict(details=run(7, 40), signature=run(8, 64)), intermediate=dict(details=run(9, 41), signature=run(10, 64))),
    "cert_details": M["Details"](serial=300, issuerSerial=0, key=run(11, 32), notBefore=1700000000, notAfter=1900000000),
    "device_props": props,
    "registration": M["ClientPayload"](passive=False, pull=False, devicePairingData=dict(eRegid=(0x1234).to_bytes(4, "big"), eKeytype=b"\x05", eIdent=run(12, 32), eSkeyId=(7).to_bytes(3, "big"), eSkeyVal=run(13, 32), eSkeySig=run(14, 64), buildHash=run(15, 16), deviceProps=props.SerializeToString()), **common),
    "login": M["ClientPayload"](username=5511912345678, device=12, passive=True, pull=True, lidDbMigrated=False, **common),
    "sealed_identity": M["Hmac"](details=run(16, 180), hmac=run(17, 32)),
    "hosted_identity": M["Hmac"](details=run(16, 20), hmac=run(17, 32), accountType=1),
    "signed_identity": M["Signed"](details=run(18, 20), accountSignatureKey=run(19, 32), accountSignature=run(20, 64), deviceSignature=run(21, 64)),
    "device_identity": M["Device"](rawId=123456789, timestamp=1798761600, keyIndex=3),
}


def literal(data):
    return '"' + data.hex() + '"'


lines = ["/// Written by scripts/gen_link_vectors.py with Google's protobuf library. Do not edit.", "namespace waproto", "", "priv fn link_vector(name: str) -> str {"]
for name, message in VECTORS.items():
    lines.append(f'    if name == "{name}" {{ return {literal(message.SerializeToString(deterministic=True))} }}')
lines += ['    ""', "}", ""]
text = "\n".join(lines)
if "--check" in sys.argv:
    if OUT.read_text() != text:
        sys.exit(f"{OUT.relative_to(ROOT)} is out of date: run scripts/gen_link_vectors.py")
    print(f"ok: {len(VECTORS)} messages")
else:
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(VECTORS)} messages")
