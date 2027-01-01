#!/usr/bin/env python3
"""Checks that the live transport really goes through a proxy, without leaving this computer.

    python3 scripts/check_proxy.py

Plays a SOCKS5 proxy, an HTTP proxy and a TLS 1.3 WebSocket server on loopback ports, with a
throwaway certificate authority, and runs the gated test in pkg/watransport against each case.
"""
import base64
import hashlib
import os
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading

NAME = "chat.zazap.test"
USER, PASSWORD = "ana", "s3nha"
seen = []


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


def listen(handler):
    s = socket.create_server(("127.0.0.1", 0))

    def one(c):
        try:
            handler(c)
        except (OSError, EOFError, ssl.SSLError):
            pass
        finally:
            c.close()

    def loop():
        while True:
            c, _ = s.accept()
            c.settimeout(10)
            threading.Thread(target=one, args=(c,), daemon=True).start()

    threading.Thread(target=loop, daemon=True).start()
    return s.getsockname()[1]


def server(context):
    """Upgrades to WebSocket and answers each binary message with its bytes reversed."""

    def handle(raw):
        c = context.wrap_socket(raw, server_side=True)
        head = until_blank(c)
        key = next(line.split(": ")[1] for line in head.split("\r\n") if line.lower().startswith("sec-websocket-key"))
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        c.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n".encode())
        while True:
            first, second = exactly(c, 2)
            size = second & 127
            mask = exactly(c, 4)
            data = bytes(b ^ mask[i % 4] for i, b in enumerate(exactly(c, size)))
            if first & 15 == 8:
                c.sendall(bytes([0x88, len(data)]) + data)
                return
            c.sendall(bytes([0x82, size]) + data[::-1])

    return handle


def pipe(a, b):
    def one(x, y):
        try:
            while data := x.recv(65536):
                y.sendall(data)
        except OSError:
            pass
        try:
            y.shutdown(socket.SHUT_WR)
        except OSError:
            pass

    t = threading.Thread(target=one, args=(a, b), daemon=True)
    t.start()
    one(b, a)
    t.join(5)


def socks(ask_password, refuse=0):
    def handle(c):
        count = exactly(c, 2)[1]
        methods = exactly(c, count)
        method = 2 if ask_password else 0
        if method not in methods:
            c.sendall(b"\x05\xff")
            return
        c.sendall(bytes([5, method]))
        if ask_password:
            user = exactly(c, exactly(c, 2)[1])
            password = exactly(c, exactly(c, 1)[0])
            right = (user, password) == (USER.encode(), PASSWORD.encode())
            c.sendall(bytes([1, 0 if right else 1]))
            if not right:
                return
        kind = exactly(c, 4)[3]
        host = exactly(c, exactly(c, 1)[0]).decode() if kind == 3 else "an address"
        port = struct.unpack(">H", exactly(c, 2))[0]
        seen.append(("socks5", host))
        if refuse:
            c.sendall(bytes([5, refuse, 0, 1, 0, 0, 0, 0, 0, 0]))
            return
        up = socket.create_connection(("127.0.0.1", port))
        c.sendall(bytes([5, 0, 0, 1, 127, 0, 0, 1, 1, 187]))
        pipe(c, up)

    return handle


def web(ask_password):
    def handle(c):
        head = until_blank(c)
        want = "Proxy-Authorization: Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
        if ask_password and want not in head:
            c.sendall(b"HTTP/1.1 407 Proxy Authentication Required\r\nProxy-Authenticate: Basic\r\n\r\n")
            return
        host, port = head.split(" ")[1].rsplit(":", 1)
        seen.append(("http", host))
        up = socket.create_connection(("127.0.0.1", int(port)))
        c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        pipe(c, up)

    return handle


def certificate(folder, name):
    run = lambda *a: subprocess.run(["openssl", *a], cwd=folder, check=True, capture_output=True)
    run("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout", f"{name}-ca.key", "-out", f"{name}-ca.crt", "-days", "2", "-subj", "/CN=Zazap check authority", "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign")
    run("req", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout", f"{name}.key", "-out", f"{name}.csr", "-subj", f"/CN={NAME}")
    open(f"{folder}/{name}.ext", "w").write(f"subjectAltName=DNS:{NAME}\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature\nextendedKeyUsage=serverAuth\n")
    run("x509", "-req", "-in", f"{name}.csr", "-CA", f"{name}-ca.crt", "-CAkey", f"{name}-ca.key", "-CAcreateserial", "-out", f"{name}.crt", "-days", "2", "-extfile", f"{name}.ext")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_cert_chain(f"{folder}/{name}.crt", f"{folder}/{name}.key")
    return context


def main():
    failed = 0
    with tempfile.TemporaryDirectory() as folder:
        good, other = certificate(folder, "good"), certificate(folder, "other")
        place, impostor = listen(server(good)), listen(server(other))
        closed = socket.create_server(("127.0.0.1", 0))
        nobody = closed.getsockname()[1]
        closed.close()
        ca = f"{folder}/good-ca.crt"
        cases = [
            ("SOCKS5 without a password", "socks5", listen(socks(False)), "", "", place, "open"),
            ("SOCKS5 with a password", "socks5", listen(socks(True)), USER, PASSWORD, place, "open"),
            ("SOCKS5 with the wrong password", "socks5", listen(socks(True)), USER, "x", place, "proxy Password"),
            ("SOCKS5 that refuses the destination", "socks5", listen(socks(False, 2)), "", "", place, "proxy Refused"),
            ("HTTP without a password", "http", listen(web(False)), "", "", place, "open"),
            ("HTTP with a password", "http", listen(web(True)), USER, PASSWORD, place, "open"),
            ("HTTP that wants a password", "http", listen(web(True)), "", "", place, "proxy Password"),
            ("no proxy at that address", "socks5", nobody, "", "", place, "unreachable"),
            ("something that is not a proxy", "http", listen(lambda c: c.sendall(b"SSH-2.0-x\r\n") or exactly(c, 400)), "", "", place, "proxy Malformed"),
            ("a server with a certificate from someone else", "socks5", listen(socks(False)), "", "", impostor, "tls"),
        ]
        for title, kind, port, user, password, target, want in cases:
            plan = "|".join(map(str, (kind, port, user, password, target, ca, want)))
            # One test, one case: the result must not come from the test cache.
            run = subprocess.run(["blood", "test", "watransport", "-k", "loopback tunnel", "--offline"], env=dict(os.environ, ZA_PROXY_CHECK=plan, BLOOD_NO_VERDICT_CACHE="1"), capture_output=True, text=True)
            ok = run.returncode == 0 and "passed=1" in run.stdout + run.stderr
            failed += not ok
            print(("ok    " if ok else "FAIL  ") + f"{title}: {want}" + ("" if ok else "\n" + (run.stdout + run.stderr)[-600:]), flush=True)
        by_name = len(seen) > 0 and all(host == NAME for _, host in seen)
        failed += not by_name
        print(("ok    " if by_name else "FAIL  ") + f"every proxy received the server's name, never an address looked up here ({len(seen)} requests)")
    sys.exit(1 if failed else 0)


main()
