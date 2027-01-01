#!/usr/bin/python3
"""Checks the desktop integration of the running app against stand-in services.

    scripts/check_desktop.sh APP

Everything runs in a private X server and private buses. This file plays the notification
daemon, the portal, the tray host and the login manager, then reads the window with Atspi.
"""
import ctypes
import json
import os
import re
import signal
import subprocess
import sys
import time

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, Gio, GLib  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_screen_reader_lib import application, focus_window, type_text, ask_close, is_mapped  # noqa: E402

XML = """
<node>
 <interface name="org.freedesktop.Notifications">
  <method name="GetCapabilities"><arg type="as" direction="out"/></method>
  <method name="Notify"><arg type="s" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="as" direction="in"/><arg type="a{sv}" direction="in"/><arg type="i" direction="in"/><arg type="u" direction="out"/></method>
  <method name="CloseNotification"><arg type="u" direction="in"/></method>
  <signal name="ActionInvoked"><arg type="u"/><arg type="s"/></signal>
  <signal name="NotificationClosed"><arg type="u"/><arg type="u"/></signal>
 </interface>
 <interface name="org.freedesktop.portal.Settings">
  <method name="Read"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/></method>
  <signal name="SettingChanged"><arg type="s"/><arg type="s"/><arg type="v"/></signal>
 </interface>
 <interface name="org.freedesktop.portal.FileChooser">
  <property name="version" type="u" access="read"/>
  <method name="OpenFile"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="a{sv}" direction="in"/><arg type="o" direction="out"/></method>
  <method name="SaveFile"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="a{sv}" direction="in"/><arg type="o" direction="out"/></method>
 </interface>
 <interface name="org.freedesktop.portal.OpenURI">
  <method name="OpenURI"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="a{sv}" direction="in"/><arg type="o" direction="out"/></method>
 </interface>
 <interface name="org.kde.StatusNotifierWatcher">
  <method name="RegisterStatusNotifierItem"><arg type="s" direction="in"/></method>
  <property name="IsStatusNotifierHostRegistered" type="b" access="read"/>
 </interface>
 <interface name="org.freedesktop.login1.Manager">
  <method name="GetSession"><arg type="s" direction="in"/><arg type="o" direction="out"/></method>
  <method name="GetSessionByPID"><arg type="u" direction="in"/><arg type="o" direction="out"/></method>
  <signal name="PrepareForSleep"><arg type="b"/></signal>
 </interface>
 <interface name="org.freedesktop.login1.Session"><signal name="Lock"/></interface>
</node>"""
LOGIN = "/org/freedesktop/login1/session/_31"
calls = []
failures = []
scheme = [1]


def pump(seconds, until=None):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        while GLib.MainContext.default().pending():
            GLib.MainContext.default().iteration(False)
        if until and until():
            return True
        time.sleep(0.01)
    return bool(until and until())


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what, flush=True)
    if not ok:
        failures.append(what)
    return ok


def on_call(_bus, sender, _path, interface, method, args, invocation):
    values = args.unpack()
    calls.append((method, values, sender))
    if method == "GetCapabilities":
        invocation.return_value(GLib.Variant("(as)", (["actions", "body", "persistence"],)))
    elif method == "Notify":
        invocation.return_value(GLib.Variant("(u)", (values[1] or 70 + len([c for c in calls if c[0] == "Notify"]),)))
    elif method == "Read":
        if values[1] == "color-scheme":
            invocation.return_value(GLib.Variant("(v)", (GLib.Variant("v", GLib.Variant("u", scheme[0])),)))
        else:
            invocation.return_dbus_error("org.freedesktop.portal.Error.NotFound", "no")
    elif method in ("OpenFile", "SaveFile", "OpenURI"):
        token = values[2]["handle_token"]
        invocation.return_value(GLib.Variant("(o)", (f"/org/freedesktop/portal/desktop/request/{sender[1:].replace('.', '_')}/{token}",)))
    elif method in ("GetSession", "GetSessionByPID"):
        invocation.return_value(GLib.Variant("(o)", (LOGIN,)))
    else:
        invocation.return_value(None)


def on_get(_bus, _sender, _path, _interface, name):
    return GLib.Variant("u", 4) if name == "version" else GLib.Variant("b", True)


def last(method):
    for name, values, sender in reversed(calls):
        if name == method:
            return values, sender
    return None


def walk(node, out=None):
    out = [] if out is None else out
    out.append(node)
    for i in range(node.get_child_count()):
        child = node.get_child_at_index(i)
        if child:
            walk(child, out)
    return out


def names(app):
    return [n.get_name() or "" for n in walk(app)]


def find(app, role, part):
    for node in walk(app):
        if node.get_role() == role and part in (node.get_name() or ""):
            return node
    return None


def heading(app, name):
    return any(n.get_role() == Atspi.Role.HEADING and n.get_name() == name for n in walk(app))


def press(app, part, role=Atspi.Role.PUSH_BUTTON):
    node = find(app, role, part)
    if not node:
        expect(False, f"there is a control named {part!r}")
        return
    node.get_action_iface().do_action(0)
    pump(0.5)


def pixel(x, y):
    shot = subprocess.run(["import", "-window", "root", "-crop", f"1x1+{x}+{y}", "txt:-"], capture_output=True, text=True).stdout
    color = shot.splitlines()[-1].split("#")[1][:6]
    return sum(int(color[i:i + 2], 16) for i in (0, 2, 4)) / 3


def tooltip(bus, owner):
    got = bus.call_sync(owner, "/StatusNotifierItem", "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", ("org.kde.StatusNotifierItem", "ToolTip")), None, 0, 2000, None)
    return got.unpack()[0][3]


def start(app_path, steps, **extra):
    calls.clear()
    return subprocess.Popen([app_path, "--state", steps], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, LANG="pt_BR.UTF-8", LC_MESSAGES="pt_BR.UTF-8", **extra))


def reach(wanted):
    for _ in range(80):
        app = application()
        if app and all(last(w) for w in wanted):
            return app
        pump(0.1)
    return None


def stop(process):
    if process.poll() is None:
        process.send_signal(signal.SIGTERM)
        process.wait(5)


def resumed(bus, app_path, prefs):
    """With a time without use set, waking the computer locks, even if hiding the window does not."""
    print("-- waking up")
    saved = open(prefs).read()
    open(prefs, "w").write(re.sub(r"lock_after_idle=\d+", "lock_after_idle=3600", re.sub(r"lock_on_hide=\d", "lock_on_hide=0", saved)))
    process = start(app_path, "follow-system")
    try:
        app = reach(["RegisterStatusNotifierItem", "GetSession"]) or reach(["RegisterStatusNotifierItem"])
        if expect(app is not None, "the app opens with the changed settings"):
            focus_window()
            pump(0.3)
            find(app, Atspi.Role.ENTRY, "Senha de bloqueio").get_component_iface().grab_focus()
            pump(0.3)
            type_text("segredo7\n")
            pump(1.2)
            opened = "O Zazap está bloqueado" not in names(app)
            bus.emit_signal(None, "/org/freedesktop/login1", "org.freedesktop.login1.Manager", "PrepareForSleep", GLib.Variant("(b)", (True,)))
            pump(0.5)
            bus.emit_signal(None, "/org/freedesktop/login1", "org.freedesktop.login1.Manager", "PrepareForSleep", GLib.Variant("(b)", (False,)))
            pump(0.8)
            expect(opened and "O Zazap está bloqueado" in names(app), "waking the computer locks the app")
    finally:
        stop(process)
        open(prefs, "w").write(saved)


def strangers(bus, app_path, record):
    """Another start of the same profile: it opens locked, and only the real services are heard."""
    print("-- opening locked")
    process = start(app_path, "arrive:5:Chegou o material")
    try:
        app = reach(["Notify", "RegisterStatusNotifierItem"])
        if not expect(app is not None, "the app opens again"):
            return
        owner = last("RegisterStatusNotifierItem")[1]
        shown = names(app)
        expect("O Zazap está bloqueado" in shown and not any("Pedro" in n for n in shown), "a saved passcode opens the app locked")
        expect(last("Notify")[0][3:5] == ("Zazap", "Nova mensagem"), f"a message that arrives then says nothing about itself {last('Notify')[0][3:5]}")
        expect(tooltip(bus, owner) == "O Zazap está bloqueado", f"and the tray counts nothing {tooltip(bus, owner)!r}")
        focus_window()
        pump(0.3)
        find(app, Atspi.Role.ENTRY, "Senha de bloqueio").get_component_iface().grab_focus()
        pump(0.3)
        type_text("segredo7\n")
        pump(1.2)
        expect("O Zazap está bloqueado" not in names(app) and "não lida" in tooltip(bus, owner), f"once open it counts again {tooltip(bus, owner)!r}")

        print("-- strangers on the bus")
        other = Gio.DBusConnection.new_for_address_sync(os.environ["DBUS_SESSION_BUS_ADDRESS"], Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
        number = len([c for c in calls if c[0] == "Notify"]) + 70
        before = names(app)
        for to in (None, owner):
            other.emit_signal(to, LOGIN, "org.freedesktop.login1.Session", "Lock", None)
            other.emit_signal(to, "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "ActionInvoked", GLib.Variant("(us)", (number, "default")))
            other.emit_signal(to, "/org/freedesktop/portal/desktop", "org.freedesktop.portal.Settings", "SettingChanged", GLib.Variant("(ssv)", ("org.freedesktop.appearance", "color-scheme", GLib.Variant("u", 1))))
        deep = GLib.Variant("u", 1)
        for _ in range(40):
            deep = GLib.Variant("v", deep)
        for odd in (GLib.Variant("(dnqxt)", (1.5, -2, 3, -4, 5)), GLib.Variant("(v)", (deep,)), GLib.Variant("(a{s(iai)})", ({"a": (1, [2, 3])},)), GLib.Variant("(aay)", ([b"\x00\xff"],)), None):
            other.emit_signal(owner, "/x", "a.b", "C", odd)
            other.call(owner, "/StatusNotifierItem", "a.b", "C", odd, None, 0, 500, None, None, None)
        other.flush_sync(None)
        pump(1.0)
        expect(names(app) == before, "a stranger's lock, press and theme change nothing")
        expect(process.poll() is None and "não lida" in tooltip(bus, owner), "and messages of every shape leave it working")

        print("-- locking again, and leaving without the passcode")
        bus.emit_signal(None, LOGIN, "org.freedesktop.login1.Session", "Lock", None)
        pump(1.0)
        closed = last("CloseNotification")
        expect("O Zazap está bloqueado" in names(app) and closed is not None and closed[0][0] == number, f"locking takes back the notice that was on screen {closed and closed[0]}")
        press(app, "Esqueci a senha")
        press(app, "Desvincular")
        pump(1.0)
        shown = names(app)
        expect("Vincule este computador" in shown and not os.path.exists(record), "without the passcode the only way is to unlink, which erases it")
        expect(tooltip(bus, owner) == "Vincule este computador" and not any("Pedro" in n or "Ana" in n for n in shown), "and nothing of the conversations is left on screen")
    finally:
        stop(process)


def restarted_bus(app_path):
    """The session bus ends and starts again, as after an update of the desktop."""
    print("-- a bus that restarts")
    place = os.path.join(os.environ["XDG_RUNTIME_DIR"], "second-bus")
    address = f"unix:path={place}"
    info = Gio.DBusNodeInfo.new_for_xml(XML)

    def serve():
        daemon = subprocess.Popen(["dbus-daemon", "--session", "--nofork", f"--address={address}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            if os.path.exists(place):
                break
            time.sleep(0.1)
        bus = Gio.DBusConnection.new_for_address_sync(address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
        bus.set_exit_on_close(False)
        bus.register_object("/org/freedesktop/Notifications", info.lookup_interface("org.freedesktop.Notifications"), on_call, on_get, None)
        bus.register_object("/StatusNotifierWatcher", info.lookup_interface("org.kde.StatusNotifierWatcher"), on_call, on_get, None)
        for name in ("org.freedesktop.Notifications", "org.kde.StatusNotifierWatcher"):
            bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "RequestName", GLib.Variant("(su)", (name, 0)), None, 0, -1, None)
        return daemon, bus

    daemon, first = serve()
    process = start(app_path, "follow-system", DBUS_SESSION_BUS_ADDRESS=address)
    try:
        expect(pump(8, lambda: last("RegisterStatusNotifierItem") is not None and last("GetCapabilities") is not None), "the app uses the bus it was given")
        daemon.terminate()
        daemon.wait(5)
        pump(1.0)
        expect(process.poll() is None, "it survives the end of the bus")
        if os.path.exists(place):
            os.unlink(place)
        calls.clear()
        daemon, second = serve()
        expect(pump(20, lambda: last("RegisterStatusNotifierItem") is not None and last("GetCapabilities") is not None), "and finds it again by itself, tray and notices included")
    finally:
        stop(process)
        daemon.terminate()
        daemon.wait(5)


def main():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    info = Gio.DBusNodeInfo.new_for_xml(XML)
    places = {
        "org.freedesktop.Notifications": "/org/freedesktop/Notifications",
        "org.freedesktop.portal.Settings": "/org/freedesktop/portal/desktop",
        "org.freedesktop.portal.FileChooser": "/org/freedesktop/portal/desktop",
        "org.freedesktop.portal.OpenURI": "/org/freedesktop/portal/desktop",
        "org.kde.StatusNotifierWatcher": "/StatusNotifierWatcher",
        "org.freedesktop.login1.Manager": "/org/freedesktop/login1",
        "org.freedesktop.login1.Session": LOGIN,
    }
    for interface, path in places.items():
        bus.register_object(path, info.lookup_interface(interface), on_call, on_get, None)
    for name in ("org.freedesktop.Notifications", "org.freedesktop.portal.Desktop", "org.kde.StatusNotifierWatcher", "org.freedesktop.login1"):
        bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "RequestName", GLib.Variant("(su)", (name, 0)), None, 0, -1, None)
    emit = lambda path, interface, member, args: (bus.emit_signal(None, path, interface, member, args), pump(0.6))
    config = os.environ["XDG_CONFIG_HOME"]
    os.makedirs(f"{config}/zazap", exist_ok=True)
    shared = os.path.join(config, "Relatório de campo.txt")
    open(shared, "w").write("uma linha\n")
    app_process = subprocess.Popen([sys.argv[1], "--state", "follow-system,arrive:5:Chegou o <b>material</b>"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, LANG="pt_BR.UTF-8", LC_MESSAGES="pt_BR.UTF-8"))
    try:
        Atspi.init()
        app = None
        for _ in range(80):
            app = application()
            if app and last("Notify") and last("RegisterStatusNotifierItem"):
                break
            pump(0.1)
        if not expect(app is not None, "the app reached the private desktop"):
            print("      calls seen:", sorted({c[0] for c in calls}), "exit:", app_process.poll())
            return

        print("-- notifications")
        notify = last("Notify")
        if expect(notify is not None, "a message that arrives shows a notification"):
            values, owner = notify
            expect(values[3] == "Pedro Alves" and values[4] == "Chegou o &lt;b&gt;material&lt;/b&gt;", f"it names the sender and escapes markup {values[3:5]}")
            expect(values[5][:1] == ["default"], "pressing it is offered")
            bus.emit_signal(None, "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "ActionInvoked", GLib.Variant("(us)", (71, "default")))
            pump(0.8)
            expect(heading(app, "Pedro Alves"), "pressing it opens the conversation")
            expect(pump(1, lambda: last("CloseNotification") is not None), "reading the conversation withdraws it")

        print("-- theme")
        bright = pixel(300, 300)
        scheme[0] = 2
        emit("/org/freedesktop/portal/desktop", "org.freedesktop.portal.Settings", "SettingChanged", GLib.Variant("(ssv)", ("org.freedesktop.appearance", "color-scheme", GLib.Variant("u", 2))))
        light = pixel(300, 300)
        expect(bright < 80 < 170 < light, f"the theme follows the portal at once (brightness {bright:.0f} -> {light:.0f})")

        print("-- tray")
        item = last("RegisterStatusNotifierItem")
        if expect(item is not None, "the tray icon registers"):
            owner = item[1]
            call = lambda path, interface, method, args: bus.call_sync(owner, path, interface, method, args, None, 0, 2000, None)
            props = {}
            for name in ("IconPixmap", "ToolTip", "Menu", "Status"):
                props[name] = call("/StatusNotifierItem", "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", ("org.kde.StatusNotifierItem", name))).unpack()[0]
            w, h, data = props["IconPixmap"][0]
            solid = sum(1 for i in range(0, len(data), 4) if data[i] == 255)
            expect(w == h and len(data) == w * h * 4 and solid > w * h * 0.3, f"its picture is complete ({w}x{h}, {solid} solid pixels)")
            if os.environ.get("ZAZAP_TRAY_PNG"):
                px = bytes(b for i in range(0, len(data), 4) for b in (data[i + 1], data[i + 2], data[i + 3], data[i]))
                subprocess.run(["convert", "-size", f"{w}x{h}", "-depth", "8", "rgba:-", os.environ["ZAZAP_TRAY_PNG"]], input=px, check=True)
            layout = call(props["Menu"], "com.canonical.dbusmenu", "GetLayout", GLib.Variant("(iias)", (0, -1, []))).unpack()
            entries = {e[1].get("label", "-"): e[0] for e in layout[1][2]}
            expect(list(entries)[:2] == ["Abrir o Zazap", "Não perturbe"], f"its menu is in the chosen language {list(entries)}")
            click = lambda label: (call(props["Menu"], "com.canonical.dbusmenu", "Event", GLib.Variant("(isvu)", (entries[label], "clicked", GLib.Variant("i", 0), 0))), pump(0.5))
            click("Não perturbe")
            after = call(props["Menu"], "com.canonical.dbusmenu", "GetLayout", GLib.Variant("(iias)", (0, -1, []))).unpack()
            state = {e[1].get("label", "-"): e[1].get("toggle-state") for e in after[1][2]}
            expect(state["Não perturbe"] == 1, "do not disturb can be turned on from it")
            saved = "".join(open(os.path.join(config, "zazap", f)).read() for f in os.listdir(f"{config}/zazap") if f != "lock")
            expect(re.search(r"^dnd=1$", saved, re.M) is not None, "and the choice is saved")
            click("Não perturbe")
            ask_close()
            pump(0.8)
            expect(app_process.poll() is None and not is_mapped(), "closing the window leaves the app in the tray")
            call("/StatusNotifierItem", "org.kde.StatusNotifierItem", "Activate", GLib.Variant("(ii)", (0, 0)))
            pump(0.8)
            expect(is_mapped(), "pressing the tray icon brings the window back")

        print("-- files and links")
        press(app, "Anexar")
        press(app, "Escolher no computador")
        opened = last("OpenFile")
        if expect(opened is not None, "attaching opens the system's file dialog"):
            values, owner = opened
            path = f"/org/freedesktop/portal/desktop/request/{owner[1:].replace('.', '_')}/{values[2]['handle_token']}"
            uri = GLib.filename_to_uri(shared, None)
            other = next(n for n in walk(app) if n.get_role() == Atspi.Role.LIST_ITEM and n.get_name() and "Pedro Alves" not in n.get_name())
            other.get_action_iface().do_action(0)
            pump(0.5)
            expect(not heading(app, "Pedro Alves"), "another conversation can be opened while the dialog is there")
            emit(path, "org.freedesktop.portal.Request", "Response", GLib.Variant("(ua{sv})", (0, {"uris": GLib.Variant("as", [uri])})))
            expect(heading(app, "Pedro Alves") and any("Relatório de campo.txt" in n for n in names(app)), "the chosen file goes to the conversation that asked for it")
            press(app, "Relatório de campo.txt")
            press(app, "Salvar cópia")
            asked = last("SaveFile")
            if expect(asked is not None, "saving a copy opens the system's dialog"):
                values, owner = asked
                copy = os.path.join(config, "cópia.txt")
                press(app, "Fechar prévia")
                path = f"/org/freedesktop/portal/desktop/request/{owner[1:].replace('.', '_')}/{values[2]['handle_token']}"
                emit(path, "org.freedesktop.portal.Request", "Response", GLib.Variant("(ua{sv})", (0, {"uris": GLib.Variant("as", [GLib.filename_to_uri(copy, None)])})))
                expect(os.path.exists(copy) and open(copy).read() == "uma linha\n", "the copy is the file that was open, even with the preview closed")

        print("-- screen lock")
        focus_window()
        pump(0.3)
        press(app, "Configurações")
        press(app, "Privacidade")
        press(app, "Criar senha")
        for field in ("Nova senha", "Repita a senha"):
            entry = find(app, Atspi.Role.ENTRY, field)
            if expect(entry is not None, f"there is a field {field!r}"):
                entry.get_component_iface().grab_focus()
                pump(0.4)
                type_text("segredo7")
                pump(0.5)
        press(app, "Criar senha")
        pump(1.0)
        record = f"{config}/zazap/lock"
        expect(os.path.exists(record) and os.stat(record).st_mode & 0o777 == 0o600, "the passcode record is private to the user")
        expect(os.path.exists(record) and "segredo7" not in open(record).read(), "and does not contain the passcode")
        emit(LOGIN, "org.freedesktop.login1.Session", "Lock", None)
        pump(0.4)
        shown = names(app)
        expect("O Zazap está bloqueado" in shown and not any("Pedro" in n or "Ana" in n for n in shown), "locking the computer locks the app and hides every conversation")
        field = find(app, Atspi.Role.ENTRY, "Senha de bloqueio")
        expect(field is not None and field.get_state_set().contains(Atspi.StateType.FOCUSED), "the passcode field has the keyboard")
        type_text("errada")
        pump(0.3)
        value = Atspi.Text.get_text(field.get_text_iface(), 0, -1) if field else ""
        expect(value == "•" * 6, f"a screen reader gets bullets, not the passcode {value!r}")
        press(app, "Desbloquear")
        pump(0.8)
        expect("Senha incorreta." in names(app) and "fails=1" in open(record).read(), "a wrong passcode keeps it locked and is counted on disk")
        find(app, Atspi.Role.ENTRY, "Senha de bloqueio").get_component_iface().grab_focus()
        pump(0.3)
        type_text("segredo7\n")
        pump(1.2)
        expect("O Zazap está bloqueado" not in names(app), "the right passcode opens it again")

        print("-- leaving")
        if item:
            try:
                click("Sair do Zazap")
            except GLib.Error:
                pass
            expect(pump(3, lambda: app_process.poll() is not None), "quitting from the tray ends the app")
            expect(app_process.returncode == 0, f"with a clean exit ({app_process.returncode})")
    finally:
        stop(app_process)
    resumed(bus, sys.argv[1], f"{config}/zazap/ui.prefs")
    strangers(bus, sys.argv[1], f"{config}/zazap/lock")
    restarted_bus(sys.argv[1])


main()
print(json.dumps({"failures": failures}, ensure_ascii=False))
sys.exit(1 if failures else 0)
