#!/usr/bin/env python3
"""Checks the live link from the outside, without leaving this computer.

    ~/.pyenv/shims/python3 scripts/check_link.py      (needs cryptography, PyNaCl, OpenCV, protobuf)

Plays WhatsApp's server and the owner's phone on loopback ports: TLS and WebSocket with a
throwaway authority, the Noise handshake, the certificate chain, binary nodes, and a phone that
reads the QR code from the terminal picture with OpenCV. Everything here is written apart from the
Blood code; only the token table is read from pkg/wabinary. No WhatsApp server is contacted and no
real account, key or code is used.
"""
import base64
import hashlib
import hmac
import os
import pathlib
import re
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib

import cv2
import nacl.bindings as sodium
import numpy
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = "chat.zazap.test"
HEADER = bytes([0x57, 0x41, 6, 3])
SERVER = "s.whatsapp.net"
JID = "5511912345678:12@s.whatsapp.net"
P, L = 2**255 - 19, 2**252 + 27742317777372353535851937790883648493

# ---- Keys and signatures ----


def public(secret):
    return sodium.crypto_scalarmult_base(secret)


def clamp(k):
    b = bytearray(k)
    b[0] &= 248
    b[31] = b[31] & 127 | 64
    return bytes(b)


def sign(secret, message):
    """XEdDSA: an Ed25519-like signature made with an X25519 key."""
    a = int.from_bytes(clamp(secret), "little") % L
    point = sodium.crypto_scalarmult_ed25519_base_noclamp(a.to_bytes(32, "little"))
    bit = point[31] & 128
    r = int.from_bytes(hashlib.sha512(b"\xfe" + b"\xff" * 31 + clamp(secret) + message + os.urandom(64)).digest(), "little") % L
    big_r = sodium.crypto_scalarmult_ed25519_base_noclamp(r.to_bytes(32, "little"))
    h = int.from_bytes(hashlib.sha512(big_r + point + message).digest(), "little") % L
    s = bytearray(((r + h * a) % L).to_bytes(32, "little"))
    s[31] |= bit
    return big_r + bytes(s)


def verified(key, message, signature):
    u = int.from_bytes(key, "little")
    y = (u - 1) * pow(u + 1, P - 2, P) % P
    point = bytearray(y.to_bytes(32, "little"))
    point[31] |= signature[63] & 128
    plain = signature[:63] + bytes([signature[63] & 127])
    try:
        Ed25519PublicKey.from_public_bytes(bytes(point)).verify(plain, message)
        return True
    except Exception:
        return False


# ---- Protobuf, by hand ----


def varint(v):
    out = b""
    while v > 127:
        out += bytes([v & 127 | 128])
        v >>= 7
    return out + bytes([v])


def field(number, value):
    if isinstance(value, int):
        return varint(number << 3) + varint(value)
    return varint(number << 3 | 2) + varint(len(value)) + value


def fields(data):
    out, at = {}, 0

    def take():
        nonlocal at
        v = shift = 0
        while True:
            b = data[at]
            at += 1
            v |= (b & 127) << shift
            shift += 7
            if b < 128:
                return v

    while at < len(data):
        key = take()
        if key & 7 == 0:
            out[key >> 3] = take()
        else:
            n = take()
            out[key >> 3] = data[at : at + n]
            at += n
    return out


# ---- Binary nodes ----

SOURCE = (ROOT / "pkg/wabinary/tokens.blood").read_text()


def table(name):
    body = SOURCE.split(f"const {name}:")[1].split("= [", 1)[1].split("\n]", 1)[0]
    return re.findall(r'"((?:[^"\\]|\\.)*)"', body)


SINGLE, DOUBLE = table("SINGLE_BYTE_TOKENS"), table("DOUBLE_BYTE_TOKENS")


def raw(value):
    value = value.encode() if isinstance(value, str) else value
    if len(value) < 256:
        return bytes([252, len(value)]) + value
    return b"\xfd" + len(value).to_bytes(3, "big") + value


def node(tag, attrs=(), content=None):
    """Words go out spelled, never as tokens: the client must read both."""
    attrs = dict(attrs)
    out = bytes([248, 1 + 2 * len(attrs) + (content is not None)]) + raw(tag)
    for k, v in attrs.items():
        out += raw(k) + (b"\xfa\x00" + raw(v) if v == SERVER else raw(v))
    if isinstance(content, list):
        out += b"\xf9" + len(content).to_bytes(2, "big") + b"".join(content)
    elif content is not None:
        out += raw(content)
    return out


class Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def take(self, n):
        part = self.data[self.at : self.at + n]
        assert len(part) == n, "cut node"
        self.at += n
        return part

    def byte(self):
        return self.take(1)[0]

    def string(self, tag=None):
        tag = self.byte() if tag is None else tag
        if tag == 0:
            return ""
        if tag < 236:
            return SINGLE[tag - 1]
        if tag < 240:
            return DOUBLE[(tag - 236) * 256 + self.byte()]
        if tag == 247:
            kind, device = self.byte(), self.byte()
            return f"{self.string()}:{device}@{ {0: SERVER, 1: 'lid'}[kind] }"
        if tag == 250:
            user = self.string()
            return (user + "@" if user else "") + self.string()
        if tag in (251, 255):
            head = self.byte()
            digits = "0123456789-." if tag == 255 else "0123456789ABCDEF"
            text = "".join(digits[n] if n < len(digits) else "" for b in self.take(head & 127) for n in (b >> 4, b & 15))
            return text
        return self.take(self.byte() if tag == 252 else int.from_bytes(self.take(3 if tag == 253 else 4), "big"))

    def text(self):
        s = self.string()
        return s.decode() if isinstance(s, bytes) else s

    def size(self, tag):
        return {0: lambda: 0, 248: self.byte, 249: lambda: int.from_bytes(self.take(2), "big")}[tag]()

    def node(self):
        n = self.size(self.byte())
        tag = self.text()
        attrs = {self.text(): self.text() for _ in range((n - 1) // 2)}
        content = None
        if n % 2 == 0:
            kind = self.byte()
            content = [self.node() for _ in range(self.size(kind))] if kind in (0, 248, 249) else self.string(kind)
        return tag, attrs, content


def child(n, tag):
    return next((c for c in n[2] or [] if c[0] == tag), None)


# ---- The network ----


def exactly(c, n):
    data = b""
    while len(data) < n:
        part = c.recv(n - len(data))
        if not part:
            raise EOFError
        data += part
    return data


def until_blank(c):
    data = b""
    while not data.endswith(b"\r\n\r\n"):
        data += exactly(c, 1)
    return data.decode()


class Web:
    """Server side of a WebSocket, cutting what it sends in odd places."""

    def __init__(self, c):
        self.c, self.held = c, b""
        head = until_blank(c)
        assert head.startswith("GET /ws/chat HTTP/1.1") and "Origin: https://web.whatsapp.com" in head, head
        key = next(line.split(": ")[1] for line in head.split("\r\n") if line.lower().startswith("sec-websocket-key"))
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        c.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n".encode())

    def message(self):
        first, second = exactly(self.c, 2)
        size = second & 127
        size = struct.unpack(">H", exactly(self.c, 2))[0] if size == 126 else struct.unpack(">Q", exactly(self.c, 8))[0] if size == 127 else size
        mask = exactly(self.c, 4)
        data = bytes(b ^ mask[i % 4] for i, b in enumerate(exactly(self.c, size)))
        if first & 15 == 8:
            self.c.sendall(bytes([0x88, len(data)]) + data)
            raise EOFError
        return data if first & 15 == 2 else self.message()

    def read(self, n):
        while len(self.held) < n:
            self.held += self.message()
        part, self.held = self.held[:n], self.held[n:]
        return part

    def frame(self):
        return self.read(int.from_bytes(self.read(3), "big"))

    def send(self, data):
        data = len(data).to_bytes(3, "big") + data
        half = len(data) // 2
        for part in (data[:half], data[half:]):
            size = bytes([len(part)]) if len(part) < 126 else b"\x7e" + struct.pack(">H", len(part))
            self.c.sendall(b"\x82" + size + part)


class Noise:
    def __init__(self, web):
        name = b"Noise_XX_25519_AESGCM_SHA256\0\0\0\0"
        self.web, self.h, self.ck, self.k, self.n = web, name, name, name, 0
        self.mix(HEADER)

    def mix(self, data):
        self.h = hashlib.sha256(self.h + data).digest()

    def key(self, secret, other):
        out = HKDF(SHA256(), 64, self.ck, b"").derive(sodium.crypto_scalarmult(secret, other))
        self.ck, self.k, self.n = out[:32], out[32:], 0

    def seal(self, text):
        out = AESGCM(self.k).encrypt(self.n.to_bytes(12, "big"), text, self.h)
        self.n += 1
        self.mix(out)
        return out

    def open(self, data):
        out = AESGCM(self.k).decrypt(self.n.to_bytes(12, "big"), data, self.h)
        self.n += 1
        self.mix(data)
        return out

    def greet(self, chain, secret):
        """Server side up to the client's introduction."""
        assert self.web.read(4) == HEADER
        theirs = fields(fields(self.web.frame())[2])[1]
        self.mix(theirs)
        mine = os.urandom(32)
        self.mix(public(mine))
        self.key(mine, theirs)
        static = self.seal(public(secret))
        self.key(secret, theirs)
        self.web.send(field(3, field(1, public(mine)) + field(2, static) + field(3, self.seal(chain))))
        finish = fields(fields(self.web.frame())[4])
        device = self.open(finish[1])
        self.key(mine, device)
        intro = fields(self.open(finish[2]))
        keys = HKDF(SHA256(), 64, self.ck, b"").derive(b"")
        self.inward, self.outward, self.i, self.o = keys[:32], keys[32:], 0, 0
        return device, intro

    def tell(self, data, squeeze=False):
        data = b"\x02" + zlib.compress(data) if squeeze else b"\0" + data
        self.web.send(AESGCM(self.outward).encrypt(self.o.to_bytes(12, "big"), data, b""))
        self.o += 1

    def hear(self):
        data = AESGCM(self.inward).decrypt(self.i.to_bytes(12, "big"), self.web.frame(), b"")
        self.i += 1
        assert data[0] == 0
        r = Reader(data[1:])
        n = r.node()
        assert r.at == len(r.data), "bytes after the node"
        return n


ROOT_KEY, MIDDLE_KEY, STATIC_KEY, ACCOUNT_KEY = (os.urandom(32) for _ in range(4))


def chain(root):
    middle = field(1, 5) + field(2, 0) + field(3, public(MIDDLE_KEY)) + field(4, 1) + field(5, 2)
    leaf = field(1, 6) + field(2, 5) + field(3, public(STATIC_KEY))
    return field(1, field(1, leaf) + field(2, sign(MIDDLE_KEY, leaf))) + field(2, field(1, middle) + field(2, sign(root, middle)))


# ---- The phone ----


def read_code(path):
    """The picture as a camera sees it: two squares in each character, light background."""
    end = time.time() + 30
    while not path.exists():
        assert time.time() < end, "no code was shown"
        time.sleep(0.05)
    rows = []
    for line in path.read_text().split("\n"):
        if "\x1b[30;107m" not in line:
            continue
        line = line.replace("\x1b[30;107m", "").replace("\x1b[0m", "")
        rows.append([c in "█▀" for c in line])
        rows.append([c in "█▄" for c in line])
    picture = numpy.where(numpy.array(rows), 0, 255).astype("uint8").repeat(8, 0).repeat(8, 1)
    # The plain detector misses 8% of codes this size, whoever draws them; this one read 300 of 300.
    text, _, _ = cv2.QRCodeDetectorAruco().detectAndDecode(picture)
    assert text.startswith("https://wa.me/settings/linked_devices#"), f"the code could not be read: {text[:40]!r}"
    parts = text.split("#")[1].split(",")
    assert len(parts) == 5 and parts[4] == "7"
    return parts[0], *(base64.b64decode(p) for p in parts[1:4])


def approval(identity, secret, wrong=False):
    device = field(1, 99) + field(2, 1798761600) + field(3, 4)
    signed = field(1, device) + field(2, public(ACCOUNT_KEY)) + field(3, sign(ACCOUNT_KEY, b"\x06\x00" + device + identity))
    seal = hmac.new(os.urandom(32) if wrong else secret, signed, "sha256").digest()
    return device, node("iq", {"from": SERVER, "type": "set", "id": "pair-2"}, [node("pair-success", {}, [
        node("device-identity", {}, field(1, signed) + field(2, seal)), node("device", {"jid": JID, "lid": "4455:12@lid"}), node("platform", {"name": "android"})])])


# ---- One server for each case ----


def trickle(c):
    """A bad network: what the server sends arrives a few bytes at a time, with pauses in the
    middle of everything."""
    near, far = socket.socketpair()
    near.settimeout(40)

    def up():
        try:
            while data := c.recv(65536):
                far.sendall(data)
        except OSError:
            pass
        far.close()

    def down():
        count = 0
        try:
            while data := far.recv(700):
                for part in (data[:3], data[3:]):
                    c.sendall(part)
                    count += 1
                    time.sleep(0.3 if count % 4 == 0 else 0.02)
        except OSError:
            pass
        c.close()

    for work in (up, down):
        threading.Thread(target=work, daemon=True).start()
    return near


class Case:
    def __init__(self, title, action, want, script, folder=None, root=None):
        self.title, self.action, self.want, self.script, self.root = title, action, want, script, root or ROOT_KEY
        self.folder = folder or pathlib.Path(tempfile.mkdtemp(dir=WORK))
        self.faults, self.seen, self.visits, self.said = [], [], 0, "said.txt"

    def serve(self, context):
        place = socket.create_server(("127.0.0.1", 0))

        def one(c):
            try:
                c.settimeout(40)
                exactly(c, exactly(c, 2)[1])
                c.sendall(b"\x05\x00")
                exactly(c, 4)
                assert exactly(c, exactly(c, 1)[0]).decode() == NAME
                exactly(c, 2)
                c.sendall(bytes([5, 0, 0, 1, 127, 0, 0, 1, 1, 187]))
                self.visits += 1
                if "slow" in self.title:
                    c = trickle(c)
                self.script(self, Noise(Web(context.wrap_socket(c, server_side=True))))
            except (EOFError, ConnectionError):
                pass
            except Exception as e:
                self.faults.append(f"{type(e).__name__}: {e}")
            finally:
                c.close()

        def loop():
            while True:
                threading.Thread(target=one, args=(place.accept()[0],), daemon=True).start()

        threading.Thread(target=loop, daemon=True).start()
        return place.getsockname()[1]

    def plan(self, context, authority):
        return "|".join([self.action, str(self.serve(context)), authority, public(ROOT_KEY).hex(), str(self.folder)])

    def judge(self, output):
        said = self.folder / self.said
        text = said.read_text() if said.exists() else output[-800:]
        ok = self.want(self, text) and not self.faults
        print(("ok    " if ok else "FAIL  ") + self.title + ("" if ok else f"\n{text}\n{self.faults} {self.seen} visits={self.visits} waited={getattr(self, 'waited', None)}"), flush=True)
        return ok


def play(cases, context, authority):
    """All cases in one test run, one after the other."""
    plans = "\n".join(c.plan(context, authority) for c in cases)
    run = subprocess.run(["blood", "test", "zazap", "-k", "loopback link", "--offline", "--timeout", "90"], env=dict(os.environ, ZA_LINK_CHECK=plans, BLOOD_NO_VERDICT_CACHE="1"), capture_output=True, text=True, cwd=ROOT)
    if "refused=0" not in run.stdout + run.stderr:
        sys.exit((run.stdout + run.stderr)[-3000:])
    return [c.judge(run.stdout + run.stderr) and run.returncode == 0 for c in cases]


def register(case, n, squeeze=False):
    """Up to the codes on screen."""
    device, intro = n.greet(chain(case.root), STATIC_KEY)
    assert 1 not in intro and intro.get(3) == 0 and intro[12] == intro[13] == 1, "not a registration"
    version, pairing = fields(fields(intro[5])[2]), fields(intro[19])
    assert pairing[7] == hashlib.md5(f"{version[1]}.{version[2]}.{version[3]}".encode()).digest() and pairing[2] == b"\x05"
    assert verified(pairing[3], b"\x05" + pairing[5], pairing[6]), "the signed key does not hold"
    refs = [node("ref", {}, f"2@{base64.b64encode(os.urandom(90)).decode()}") for _ in range(6)]
    n.tell(node("iq", {"from": SERVER, "type": "set", "id": "pair-1", "xmlns": "md"}, [node("pair-device", {}, refs)]), squeeze)
    answer = n.hear()
    assert answer[0] == "iq" and answer[1] == {"to": SERVER, "type": "result", "id": "pair-1"}, answer
    return device, pairing


def login(case, n, keys):
    _, intro = n.greet(chain(case.root), STATIC_KEY)
    assert intro[1] == 5511912345678 and intro[18] == 12 and intro[3] == 1 and 19 not in intro, "not a login"
    n.tell(node("success", {"t": "1798761600", "lid": "4455:12@lid"}))
    if keys:
        offer = n.hear()
        listed = child(offer, "list")[2]
        values = {child(k, "value")[2] for k in listed}
        assert offer[1]["xmlns"] == "encrypt" and len(listed) == len(values) == 30 and all(len(v) == 32 for v in values), offer[1]
        signed = child(offer, "skey")
        assert verified(child(offer, "identity")[2], b"\x05" + child(signed, "value")[2], child(signed, "signature")[2])
        if "refuses" in case.title:
            return n.tell(node("iq", {"from": SERVER, "type": "error", "id": offer[1]["id"]}, [node("error", {"code": "406"})]))
        n.tell(node("iq", {"from": SERVER, "type": "result", "id": offer[1]["id"]}))
        case.seen.append("keys")


def whole(case, n):
    if case.visits == 2 and "drop" in case.title:
        return
    if case.visits > 1:
        login(case, n, True)
        return n.hear()
    device, pairing = register(case, n, squeeze=True)
    _, noise, identity, secret = read_code(case.folder / "code-1.txt")
    assert noise == device and identity == pairing[3], "the code is not about this device"
    # A person takes their time with the phone; silence must not end the connection.
    time.sleep(1.5)
    if "new secret" in case.title:
        n.tell(node("notification", {"from": SERVER, "type": "companion_reg_refresh", "id": "n1"}, [node("pair-device-rotate-qr")]))
        assert n.hear()[0] == "ack"
        fresh = read_code(case.folder / "code-2.txt")[3]
        assert fresh != secret
        secret = fresh
    about, message = approval(identity, secret)
    n.tell(message)
    answer = n.hear()
    sent = child(child(answer, "pair-device-sign"), "device-identity")
    proof = fields(sent[2])
    assert answer[1]["id"] == "pair-2" and sent[1] == {"key-index": "4"} and 2 not in proof
    assert verified(identity, b"\x06\x01" + about + identity + public(ACCOUNT_KEY), proof[4]), "the device's signature does not hold"
    n.tell(node("stream:error", {"code": "515"}))


def known(case, n):
    login(case, n, False)
    n.tell(node("iq", {"from": SERVER, "type": "get", "id": "ping-1", "xmlns": "urn:xmpp:ping"}))
    n.hear()


def flighty(case, n):
    login(case, n, False)
    n.tell(node("stream:error", {"code": "503"}))


def mute(case, n):
    n.web.read(4)
    case.since = time.time()
    try:
        n.web.frame()
        n.web.frame()
    except (EOFError, OSError):
        case.waited = time.time() - case.since


def unlinked(case, n):
    login(case, n, False)
    asked = n.hear()
    gone = child(asked, "remove-companion-device")
    assert gone[1] == {"jid": JID, "reason": "user_initiated"}, asked
    n.tell(node("stream:error", {"code": "401"}, [node("conflict", {"type": "device_removed"})]))
    case.seen.append("gone")


def impostor(case, n):
    try:
        n.greet(chain(case.root), STATIC_KEY)
        case.faults.append("the client introduced itself to an impostor")
    except EOFError:
        case.seen.append("silence")


def stranger(case, n):
    _, pairing = register(case, n)
    n.tell(approval(pairing[3], b"", wrong=True)[1])
    try:
        case.faults.append(f"answered {n.hear()[0]} to a false approval")
    except EOFError:
        case.seen.append("silence")


def old(case, n):
    n.greet(chain(case.root), STATIC_KEY)
    n.tell(node("failure", {"reason": "405", "location": "x"}))


def certificate(folder):
    run = lambda *a: subprocess.run(["openssl", *a], cwd=folder, check=True, capture_output=True)
    run("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout", "ca.key", "-out", "ca.crt", "-days", "2", "-subj", "/CN=Zazap check authority", "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign")
    run("req", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout", "s.key", "-out", "s.csr", "-subj", f"/CN={NAME}")
    open(f"{folder}/s.ext", "w").write(f"subjectAltName=DNS:{NAME}\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature\nextendedKeyUsage=serverAuth\n")
    run("x509", "-req", "-in", "s.csr", "-CA", "ca.crt", "-CAkey", "ca.key", "-CAcreateserial", "-out", "s.crt", "-days", "2", "-extfile", "s.ext")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_cert_chain(f"{folder}/s.crt", f"{folder}/s.key")
    return context, f"{folder}/ca.crt"


def main():
    global WORK
    with tempfile.TemporaryDirectory() as WORK:
        context, authority = certificate(WORK)
        ready = lambda c, t: t.endswith("exit 0") and "approved by the phone" in t and c.seen == ["keys"]
        first = Case("a new device: code read from the screen, approved, logged in, keys taken", "login", ready, whole)
        side = [
            first,
            Case("a new secret for the code on screen: only the new code counts", "login", ready, whole),
            Case("a connection that drops before the login comes back by itself", "login", lambda c, t: ready(c, t) and c.visits == 3, whole),
            Case("a slow network that cuts everything in pieces", "login", ready, whole),
            Case("a server with certificates from someone else hears nothing about this device", "login", lambda c, t: "could not prove" in t and "exit 1" in t and c.seen == ["silence"], impostor, root=os.urandom(32)),
            Case("an approval by someone who did not see the code is refused", "login", lambda c, t: "was not signed" in t and "exit 1" in t and c.seen == ["silence"], stranger),
            Case("a server that refuses the one-time keys is not taken for success", "login", lambda c, t: "did not take the one-time keys" in t and "exit 1" in t, whole),
            Case("a version too old is explained", "login", lambda c, t: "--wa-version" in t and "exit 1" in t, old),
        ]
        results = play(side, context, authority)
        results += play([Case("a server that never answers is given up on after half a minute", "login", lambda c, t: "no connection" in t and "exit 1" in t and 25 < c.waited < 40 and c.visits == 1, mute)], context, authority)
        # These two go on with the account linked by the first case.
        (first.folder / "said.txt").unlink(missing_ok=True)
        results += play([Case("the saved device logs in again without a code", "login", lambda c, t: "linked" in t and "exit 0" in t and c.visits == 1, known, folder=first.folder)], context, authority)
        (first.folder / "said.txt").unlink(missing_ok=True)
        results += play([Case("a server that lets in and hangs up is asked less and less, and not for ever", "run", lambda c, t: 2 <= c.visits <= 5 and "exit 0" in t, flighty, folder=first.folder)], context, authority)
        (first.folder / "said.txt").unlink(missing_ok=True)
        results += play([Case("unlinking is told to the account and confirmed", "logout", lambda c, t: t == "exit 0" and c.seen == ["gone"], unlinked, folder=first.folder)], context, authority)
        mode = oct((first.folder / "link.db").stat().st_mode & 0o777)
        private = mode == "0o600"
        print(("ok    " if private else "FAIL  ") + f"the file with the keys is readable only by its owner ({mode})")
        results.append(private)
    print(f"{sum(results)}/{len(results)}")
    sys.exit(0 if all(results) else 1)


main()
