#!/usr/bin/python3
"""Reads the running window with Atspi, the library screen readers use on Linux.

Run it inside a private session (see scripts/private_session.sh), never on a desktop in use:

    scripts/private_session.sh APP -- /usr/bin/python3 scripts/check_screen_reader.py

It walks the whole tree, presses a conversation, focuses the composer and checks that the events
a screen reader depends on arrive. Exits 1 when something is missing.
"""
import json
import os
import sys
import time

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_screen_reader_lib import application, focus_window  # noqa: E402

events = []
failures = []


def pump(seconds):
    end = time.monotonic() + seconds
    context = GLib.MainContext.default()
    while time.monotonic() < end:
        while context.pending():
            context.iteration(False)
        time.sleep(0.01)


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        failures.append(what)


def walk(node, depth=0, out=None):
    out = [] if out is None else out
    out.append((depth, node))
    for i in range(node.get_child_count()):
        child = node.get_child_at_index(i)
        if child:
            walk(child, depth + 1, out)
    return out


def named(tree, role, part):
    for _, node in tree:
        if node.get_role() == role and part in (node.get_name() or ""):
            return node
    return None


def main():
    Atspi.init()
    listener = Atspi.EventListener.new(lambda e: events.append((e.type, e.source.get_name() if e.source else "", e.detail1, str(e.any_data))))
    for kind in ("object:state-changed:focused", "object:children-changed", "object:text-changed", "window:activate", "object:announcement", "object:property-change:accessible-name"):
        listener.register(kind)
    app = None
    for _ in range(100):
        app = application()
        if app:
            break
        pump(0.1)
    expect(app is not None, "the application registered with the screen reader bus")
    if not app:
        return
    events.clear()
    focus_window()
    pump(0.5)
    expect(any(e[0].startswith("window:activate") for e in events), "the window tells when it becomes active")
    began = time.monotonic()
    tree = walk(app)
    took = time.monotonic() - began
    print(f"{len(tree)} objects in {took * 1000:.0f} ms")
    expect(len(tree) > 40, "the whole window is exposed")
    if "--tree" in sys.argv:
        for depth, node in tree:
            box = node.get_extents(Atspi.CoordType.WINDOW)
            print("  " * depth + f"{node.get_role_name()} {node.get_name()!r} {box.x},{box.y} {box.width}x{box.height}")
    frame = app.get_child_at_index(0)
    expect(frame.get_role() == Atspi.Role.FRAME and frame.get_name().endswith("Zazap"), "the window is a named frame")
    unnamed = [n.get_role_name() for _, n in tree if n.get_role() in (Atspi.Role.PUSH_BUTTON, Atspi.Role.ENTRY, Atspi.Role.RADIO_BUTTON, Atspi.Role.TOGGLE_BUTTON, Atspi.Role.LIST_ITEM) and not n.get_name()]
    expect(not unnamed, f"every control has a name {unnamed}")
    outside = []
    size = frame.get_extents(Atspi.CoordType.WINDOW)
    for _, n in tree:
        b = n.get_extents(Atspi.CoordType.WINDOW)
        if n.get_role() == Atspi.Role.PUSH_BUTTON and (b.width <= 0 or b.x < 0 or b.x + b.width > size.width + 1):
            outside.append(n.get_name())
    expect(not outside, f"buttons sit inside the window {outside}")
    entry = next((n for _, n in tree if n.get_role() == Atspi.Role.ENTRY and "ensagem" in n.get_name()), None)
    expect(entry is not None, "the composer is an entry")
    if entry:
        events.clear()
        entry.get_component_iface().grab_focus()
        pump(0.6)
        expect(entry.get_state_set().contains(Atspi.StateType.FOCUSED), "the composer takes the focus")
        expect(any(e[0].startswith("object:state-changed:focused") and e[2] == 1 for e in events), "moving the focus is announced")
    chat = next((n for _, n in tree if n.get_role() in (Atspi.Role.LIST_ITEM, Atspi.Role.PUSH_BUTTON) and "Pedro Alves" in n.get_name()), None)
    expect(chat is not None, "a conversation can be found by name")
    if chat:
        events.clear()
        chat.get_action_iface().do_action(0)
        pump(0.8)
        expect(any("children-changed" in e[0] or "accessible-name" in e[0] for e in events), f"pressing a conversation changes the window {events[:12]}")
        after = walk(app)
        heads = [n.get_name() for _, n in after if n.get_role() == Atspi.Role.HEADING]
        expect(any("Pedro Alves" in h for h in heads), f"the pressed conversation opened {heads}")
    print(json.dumps({"objects": len(tree), "walk_ms": round(took * 1000), "failures": failures}, ensure_ascii=False))


main()
sys.exit(1 if failures else 0)
