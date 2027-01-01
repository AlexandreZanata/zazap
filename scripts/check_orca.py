#!/usr/bin/python3
"""Runs the real Orca screen reader against the app and records what it would say.

    scripts/private_session.sh APP --ephemeral -- /usr/bin/python3 scripts/check_orca.py

Speech goes to a small server in this file instead of speech-dispatcher, so nothing is heard and
every sentence can be checked. Orca gets its own empty home folder.
"""
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib  # noqa: E402

said = []


def serve(client):
    stream = client.makefile("rb")
    number = 0

    def reply(*lines):
        client.sendall(("\r\n".join(lines) + "\r\n").encode())

    for raw in stream:
        line = raw.decode("utf-8", "replace").strip()
        word = line.split(" ")[0].upper()
        if word == "SPEAK":
            reply("230 OK RECEIVING DATA")
            text = []
            for more in stream:
                piece = more.decode("utf-8", "replace").rstrip("\r\n")
                if piece == ".":
                    break
                text.append(piece)
            number += 1
            said.append(re.sub(r"<[^>]+>", "", " ".join(text)).strip())
            reply(f"225-{number}", "225 OK MESSAGE QUEUED")
        elif word in ("CHAR", "KEY", "SOUND_ICON"):
            number += 1
            said.append(line.split(" ", 1)[1])
            reply(f"225-{number}", "225 OK MESSAGE QUEUED")
        elif word == "LIST":
            what = line.upper()
            if "OUTPUT_MODULES" in what:
                reply("250-record", "250 OK MODULE LIST SENT")
            elif "SYNTHESIS" in what:
                reply("249-record\tpt\tnone", "249 OK VOICE LIST SENT")
            else:
                reply("249-MALE1", "249 OK VOICE LIST SENT")
        elif word == "GET":
            reply("251-0", "251 OK GET RETURNED")
        elif word == "HISTORY":
            reply("245-1", "245 OK CLIENT ID SENT")
        elif word == "QUIT":
            reply("231 HAPPY HACKING")
            break
        else:
            reply("200 OK")


def listen(path):
    server = socket.socket(socket.AF_UNIX)
    server.bind(path)
    server.listen(8)
    while True:
        client, _ = server.accept()
        threading.Thread(target=serve, args=(client,), daemon=True).start()


def pump(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        while GLib.MainContext.default().pending():
            GLib.MainContext.default().iteration(False)
        time.sleep(0.01)


def find(node, role, part):
    if node.get_role() == role and part in (node.get_name() or ""):
        return node
    for i in range(node.get_child_count()):
        child = node.get_child_at_index(i)
        hit = child and find(child, role, part)
        if hit:
            return hit
    return None


def main():
    from check_screen_reader_lib import application, focus_window

    home = tempfile.mkdtemp(prefix="zazap-orca-")
    path = os.path.join(home, "speech.sock")
    threading.Thread(target=listen, args=(path,), daemon=True).start()
    env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home, XDG_DATA_HOME=home, XDG_CACHE_HOME=home, SPEECHD_ADDRESS=f"unix_socket:{path}", PULSE_SERVER="unix:/nonexistent", LANG="pt_BR.UTF-8", LANGUAGE="pt_BR", GSETTINGS_BACKEND="memory")
    log = os.path.join(home, "orca.log")
    orca = subprocess.Popen(["orca", "--debug-file", log], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    failures = []
    try:
        app = None
        # Orca takes a while to start on a busy machine; it speaks once when it is ready.
        for _ in range(300):
            app = application()
            if app and said:
                break
            pump(0.1)
        pump(1.0)

        def step(what, act, *wanted):
            said.clear()
            act()
            heard, end = "", time.monotonic() + 15
            while time.monotonic() < end and not all(w.lower() in heard.lower() for w in wanted):
                pump(0.2)
                heard = " | ".join(said)
            pump(0.5)
            ok = all(w.lower() in heard.lower() for w in wanted)
            print(("ok    " if ok else "FAIL  ") + f"{what}: {heard!r}")
            if not ok:
                failures.append(what)

        step("the window becomes active", focus_window, "Zazap")
        frame = app.get_child_at_index(0)
        step("the composer takes the focus", lambda: find(frame, Atspi.Role.ENTRY, "ensagem").get_component_iface().grab_focus(), "Digite uma mensagem")
        step("a button takes the focus", lambda: find(frame, Atspi.Role.PUSH_BUTTON, "Anexar").get_component_iface().grab_focus(), "Anexar")
        step("a conversation takes the focus", lambda: find(frame, Atspi.Role.LIST_ITEM, "Pedro Alves").get_component_iface().grab_focus(), "Pedro Alves", "Fechou, valeu!")
        if "--log" in sys.argv:
            print(open(log, errors="replace").read()[-6000:])
    finally:
        orca.terminate()
        try:
            orca.wait(5)
        except subprocess.TimeoutExpired:
            orca.kill()
    print(json.dumps({"failures": failures}, ensure_ascii=False))
    return 1 if failures else 0


sys.exit(main())
