"""What the accessibility checks share: finding the app and giving it the keyboard."""
import ctypes

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi  # noqa: E402


def focus_window():
    """Gives the keyboard to the app, as a window manager would: the private server has none."""
    x = ctypes.CDLL("libX11.so.6")
    x.XOpenDisplay.restype = ctypes.c_void_p
    display = ctypes.c_void_p(x.XOpenDisplay(None))
    root = x.XDefaultRootWindow(display)
    r, parent, children, count = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.POINTER(ctypes.c_ulong)(), ctypes.c_uint()
    x.XQueryTree(display, ctypes.c_ulong(root), ctypes.byref(r), ctypes.byref(parent), ctypes.byref(children), ctypes.byref(count))
    for i in range(count.value):
        name = ctypes.c_char_p()
        x.XFetchName(display, ctypes.c_ulong(children[i]), ctypes.byref(name))
        if not name.value or not name.value.endswith(b"Zazap"):
            continue
        x.XSetInputFocus(display, ctypes.c_ulong(children[i]), 1, 0)
        x.XSync(display, 0)
    x.XCloseDisplay(display)


def application():
    desktop = Atspi.get_desktop(0)
    for i in range(desktop.get_child_count()):
        app = desktop.get_child_at_index(i)
        if app and app.get_name() == "Zazap":
            return app
    return None


def _display():
    x = ctypes.CDLL("libX11.so.6")
    x.XOpenDisplay.restype = ctypes.c_void_p
    return x, ctypes.c_void_p(x.XOpenDisplay(None))


def _window(x, display):
    root = x.XDefaultRootWindow(display)
    r, parent, children, count = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.POINTER(ctypes.c_ulong)(), ctypes.c_uint()
    x.XQueryTree(display, ctypes.c_ulong(root), ctypes.byref(r), ctypes.byref(parent), ctypes.byref(children), ctypes.byref(count))
    for i in range(count.value):
        name = ctypes.c_char_p()
        x.XFetchName(display, ctypes.c_ulong(children[i]), ctypes.byref(name))
        if name.value and name.value.endswith(b"Zazap"):
            return ctypes.c_ulong(children[i])
    return None


def type_text(text):
    """Presses real keys on the private X server."""
    x, display = _display()
    test = ctypes.CDLL("libXtst.so.6")
    for letter in text:
        symbol = 0xFF0D if letter == "\n" else ord(letter)
        code = x.XKeysymToKeycode(display, ctypes.c_ulong(symbol))
        test.XTestFakeKeyEvent(display, code, 1, 0)
        test.XTestFakeKeyEvent(display, code, 0, 0)
        x.XFlush(display)
        import time

        time.sleep(0.02)
    x.XCloseDisplay(display)


class _ClientMessage(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int), ("display", ctypes.c_void_p), ("window", ctypes.c_ulong), ("message_type", ctypes.c_ulong), ("format", ctypes.c_int), ("data", ctypes.c_long * 5), ("pad", ctypes.c_long * 24)]


def ask_close():
    """What a window manager sends when the close button is pressed."""
    x, display = _display()
    x.XInternAtom.restype = ctypes.c_ulong
    window = _window(x, display)
    event = _ClientMessage(type=33, window=window.value, message_type=x.XInternAtom(display, b"WM_PROTOCOLS", 0), format=32)
    event.data[0] = x.XInternAtom(display, b"WM_DELETE_WINDOW", 0)
    x.XSendEvent(display, window, 0, ctypes.c_long(0), ctypes.byref(event))
    x.XSync(display, 0)
    x.XCloseDisplay(display)


class _Attributes(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int), ("y", ctypes.c_int), ("width", ctypes.c_int), ("height", ctypes.c_int), ("border_width", ctypes.c_int), ("depth", ctypes.c_int), ("visual", ctypes.c_void_p), ("root", ctypes.c_ulong), ("c_class", ctypes.c_int), ("bit_gravity", ctypes.c_int), ("win_gravity", ctypes.c_int), ("backing_store", ctypes.c_int), ("backing_planes", ctypes.c_ulong), ("backing_pixel", ctypes.c_ulong), ("save_under", ctypes.c_int), ("colormap", ctypes.c_ulong), ("map_installed", ctypes.c_int), ("map_state", ctypes.c_int), ("tail", ctypes.c_long * 16)]


def is_mapped():
    x, display = _display()
    window = _window(x, display)
    shown = False
    if window:
        info = _Attributes()
        x.XGetWindowAttributes(display, window, ctypes.byref(info))
        shown = info.map_state == 2
    x.XCloseDisplay(display)
    return shown
