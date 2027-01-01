#!/usr/bin/env python3
"""Plays, seeks, pauses, records and sends voice messages through the accessibility tree, and
listens to what the app really sent to the pretend speaker. Run by check_sound.sh."""
import array
import math
import os
import re
import subprocess
import sys
import tempfile
import time

from check_screen_reader_lib import Atspi, application, focus_window

ENV = dict(os.environ, XDG_RUNTIME_DIR=os.environ["PIPEWIRE_RUNTIME_DIR"])
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("ok   " if ok else "FAIL ") + name + (f": {detail}" if detail else ""), flush=True)


def walk(node):
    yield node
    for i in range(node.get_child_count()):
        child = node.get_child_at_index(i)
        if child:
            yield from walk(child)


def find(pattern, last=False):
    found = [n for n in walk(application()) if re.search(pattern, n.get_name() or "")]
    return (found[-1] if last else found[0]) if found else None


def wait(pattern, seconds=5, last=False):
    end = time.time() + seconds
    while time.time() < end:
        node = find(pattern, last)
        if node:
            return node
        time.sleep(0.05)
    return None


def press(pattern, last=False):
    node = wait(pattern, 5, last)
    if not node:
        check(f"control {pattern}", False, "missing")
        return
    node.get_action_iface().do_action(0)
    time.sleep(0.1)


class Ear:
    """What reaches the pretend speaker."""

    def __init__(self):
        self.path = tempfile.mktemp(suffix=".raw")
        self.p = subprocess.Popen(["pw-record", "--target", "zspeaker", "-P", "{ stream.capture.sink=true }", "--rate", "48000", "--channels", "1", "--format", "s16", "--raw", self.path], env=ENV)
        time.sleep(0.4)

    def stop(self):
        self.p.send_signal(2)
        self.p.wait()
        sound = array.array("h")
        with open(self.path, "rb") as f:
            data = f.read()
        os.unlink(self.path)
        sound.frombytes(data[: len(data) // 2 * 2])
        return sound


def loud(sound):
    """Tenths of a second with sound in them."""
    out = []
    for i in range(0, len(sound) - 4799, 4800):
        out.append(math.sqrt(sum(v * v for v in sound[i : i + 4800 : 7]) / 686) > 60)
    return out


def streams():
    return subprocess.run(["pactl", "list", "short", "sink-inputs"], env=dict(ENV, PULSE_SERVER=os.environ["PULSE_SERVER"]), capture_output=True, text=True).stdout.count("\n")


def microphones():
    return subprocess.run(["pactl", "list", "short", "source-outputs"], env=dict(ENV, PULSE_SERVER=os.environ["PULSE_SERVER"]), capture_output=True, text=True).stdout.count("\n")


def seconds_shown():
    node = find(r"^Posição: ")
    m = re.search(r"(\d+):(\d+) de", node.get_name()) if node else None
    return int(m[1]) * 60 + int(m[2]) if m else -1


def main():
    end = time.time() + 20
    while not application() and time.time() < end:
        time.sleep(0.1)
    focus_window()
    check("the app opens no sound by itself", streams() == 0 and microphones() == 0)
    ear = Ear()
    press("^Ouvir áudio$")
    check("pressing play changes the button", wait("^Pausar áudio$") is not None)
    time.sleep(2.6)
    at = seconds_shown()
    press("^Pausar áudio$")
    time.sleep(0.6)
    check("pausing closes the speaker", streams() == 0)
    heard = loud(ear.stop())
    check("the message reached the speaker", 15 <= sum(heard) <= 30, f"{sum(heard) / 10} s of sound")
    check("the place follows the sound", 2 <= at <= 3, f"{at} s")
    check("the place stays while paused", abs(seconds_shown() - at) <= 1, f"{seconds_shown()} s")
    press("^Velocidade 1×$")
    press("^Velocidade 1,5×$")
    before = seconds_shown()
    press("^Ouvir áudio$")
    time.sleep(3)
    gone = seconds_shown() - before
    check("double speed goes twice as fast", 5 <= gone <= 7, f"{gone} s in 3 s")
    press("^Gravar mensagem de voz$")
    check("recording starts", wait("^Gravando mensagem de voz, 0:0[1-9]", 5) is not None)
    check("recording silences the player", streams() == 0 and microphones() == 1, f"{streams()} out, {microphones()} in")
    tone = subprocess.Popen(["pw-play", "-P", "{ node.autoconnect=false node.name=ztone }", sys.argv[1] if len(sys.argv) > 1 else TONE], env=ENV)
    time.sleep(0.4)
    subprocess.run(["pw-link", "ztone:output_MONO", "zmic:input_MONO"], env=ENV, check=True)
    time.sleep(2)
    press("^Pausar gravação$")
    time.sleep(0.3)
    check("pausing closes the microphone", microphones() == 0 and wait("^Gravação em pausa") is not None)
    press("^Continuar gravação$")
    time.sleep(1)
    press("^Enviar$")
    tone.kill()
    tone.wait()
    time.sleep(0.5)
    sent = wait("^Áudio de 0:0[3-5]", 5, last=True)
    check("the recording becomes a message", sent is not None, sent.get_name() if sent else "")
    check("sending closes the microphone", microphones() == 0)
    press("^Velocidade 2×$") if find("^Velocidade 2×$") else None
    ear = Ear()
    press("^Ouvir áudio$", last=True)
    time.sleep(6)
    sound = ear.stop()
    up = sum(1 for a, b in zip(sound, sound[1:]) if a < 0 <= b)
    on = sum(loud(sound)) / 10
    check("the recording plays back what was said", on > 2 and abs(up / on - 700) < 40, f"{on} s at {up / max(on, 0.1):.0f} Hz")
    check("the speaker closes at the end", streams() == 0)
    press("^Gravar mensagem de voz$")
    time.sleep(0.8)
    press("^Descartar gravação$")
    time.sleep(0.3)
    check("discarding leaves nothing behind", microphones() == 0 and wait("^Gravar mensagem de voz$") is not None)
    print(f"{sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    TONE = tempfile.mktemp(suffix=".wav")
    import wave

    with wave.open(TONE, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(array.array("h", (int(9000 * math.sin(2 * math.pi * 700 * i / 48000)) for i in range(48000 * 12))).tobytes())
    try:
        code = main()
    finally:
        os.unlink(TONE)
    sys.exit(code)
