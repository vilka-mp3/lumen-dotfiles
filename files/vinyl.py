"""Lumen MPRIS companion. --preview outputs a transparent PNG on stdout."""

import json
import math
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import cairo
import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gio, GLib, Pango, PangoCairo

W, H = 398, 124
home = Path.home()
palette = home / ".cache/lumen/colors.json"
motion = home / ".config/lumen/motion"
runtime = Path(os.environ.get("XDG_RUNTIME_DIR", "/run/user/" + str(os.getuid())))
game = runtime / "pc-mode/game"
turn = 0


def theme():
    global colors, reduced
    try:
        p = json.loads(palette.read_text())
        colors = {key: bytes.fromhex(p[key].lstrip("#")) for key in ("bg", "fg", "accent", "alt")}
        if any(len(x) != 3 for x in colors.values()):
            raise ValueError
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        colors = dict(
            bg=b"\x11\x16\x21", fg=b"\xf4\xf9\xff", accent=b"\xb5\xe5\xfc", alt=b"\xee\xc5\xaf"
        )
    try:
        reduced = motion.read_text().strip() == "reduced"
    except OSError:
        reduced = False


def paint(_, c):
    def ink(k, a=1):
        c.set_source_rgba(*(i / 255 for i in colors[k]), a)

    def dot(x, y, r):
        c.arc(x, y, r, 0, math.tau)
        c.fill()

    def line(s, x, y, font, col):
        l = PangoCairo.create_layout(c)
        l.set_font_description(Pango.FontDescription.from_string(font))
        l.set_text(s, -1)
        l.set_single_paragraph_mode(True)
        l.set_width(240 * Pango.SCALE)
        l.set_ellipsize(Pango.EllipsizeMode.END)
        ink(col)
        c.move_to(x, y)
        PangoCairo.show_layout(c, l)

    c.set_operator(cairo.OPERATOR_CLEAR)
    c.paint()
    c.set_operator(cairo.OPERATOR_OVER)
    c.arc(62, 62, 48, math.pi / 2, 1.5 * math.pi)
    c.arc(368, 34, 20, -math.pi / 2, 0)
    c.arc(368, 90, 20, 0, math.pi / 2)
    c.close_path()
    ink("bg", 0.9)
    c.fill_preserve()
    ink("accent", 0.38)
    c.set_line_width(1)
    c.stroke()
    line("S I D E   A    /    33⅓", 132, 28, "JetBrainsMono Nerd Font Bold 9", "accent")
    line(track[0], 131, 46, "Adwaita Sans Bold 15", "fg")
    line(track[1], 132, 74, "Adwaita Sans 11", "alt")
    c.translate(62, 62)
    ink("accent")
    dot(0, 0, 57)
    c.set_source_rgb(0.052, 0.054, 0.067)
    dot(0, 0, 56)
    c.set_line_width(0.66)
    for r in range(23, 56, 2):
        ink("accent", 0.3 if r % 8 == 1 else 0.13)
        c.arc(0, 0, r, 0, math.tau)
        c.stroke()
    c.rotate(turn)
    for i in range(2):
        for j in range(-9, 10):
            c.move_to(0, 0)
            ink("fg", 0.105 - 0.011 * abs(j))
            c.arc(0, 0, 55, j * 0.035, (j + 1) * 0.035)
            c.fill()
        c.rotate(math.pi)
    ink("accent")
    dot(0, 0, 20)
    ink("bg", 0.88)
    c.arc(0, 0, 16, -2.85, -0.29)
    c.fill()
    ink("alt")
    dot(0, 11, 4)
    ink("bg")
    dot(0, 0, 3)
    return True


theme()
if "--preview" in sys.argv:
    track = ("Утренний туман", "North Sound")
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    paint(None, cairo.Context(surf))
    surf.write_to_png(sys.stdout.buffer)
    sys.exit()

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk
from gi.repository import GtkLayerShell as L

w = Gtk.Window()
w.set_visual(w.get_screen().get_rgba_visual())
w.set_app_paintable(True)
w.set_default_size(W, H)
w.set_size_request(W, H)
w.set_resizable(False)
L.init_for_window(w)
L.set_layer(w, L.Layer.BOTTOM)
L.set_namespace(w, "lumen-vinyl")
L.set_keyboard_mode(w, L.KeyboardMode.NONE)
for edge in L.Edge.RIGHT, L.Edge.BOTTOM:
    L.set_anchor(w, edge, True)
    L.set_margin(w, edge, 38)
w.connect("realize", lambda obj: obj.get_window().set_pass_through(True))
w.connect("draw", paint)
import dial

clock = dial.Clock(Gtk, L)
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
iface = "org.mpris.MediaPlayer2.Player"


def call(to, path, i, m, args=None):
    return bus.call_sync(
        to, path, i, m, args, None, Gio.DBusCallFlags.NO_AUTO_START, 350, None
    ).unpack()[0]


def current():
    for name in call(
        "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames"
    ):
        if not name.startswith("org.mpris.MediaPlayer2."):
            continue
        try:
            p = call(
                name,
                "/org/mpris/MediaPlayer2",
                "org.freedesktop.DBus.Properties",
                "GetAll",
                GLib.Variant("(s)", (iface,)),
            )
        except GLib.Error:
            continue
        meta = p.get("Metadata", {})
        if p.get("PlaybackStatus") == "Playing" and meta.get("xesam:title"):
            return meta["xesam:title"], ", ".join(meta.get("xesam:artist", [])) or meta.get(
                "xesam:album"
            ) or name.split(".")[3]


pending = tick = 0


def spin():
    global turn
    turn = time.monotonic() * 0.55
    w.queue_draw()
    return True


def refresh():
    global pending, track, tick
    pending = 0
    track = None
    empty = None
    if not game.exists():
        try:
            mon = json.loads(subprocess.check_output(["hyprctl", "-j", "monitors"], timeout=1))
            ws = json.loads(subprocess.check_output(["hyprctl", "-j", "workspaces"], timeout=1))
            empty = dial.empty_workspace(mon, ws)
            if empty and dial.config().get("vinyl", "on") == "on":
                track = current()
        except (OSError, ValueError, KeyError, GLib.Error, subprocess.SubprocessError) as err:
            print("Lumen widget refresh:", err, file=sys.stderr, flush=True)
    clock.show(empty)
    if tick and (not track or reduced):
        GLib.source_remove(tick)
        tick = 0
    if track:
        w.show_all()
        w.queue_draw()
        if not reduced and not tick:
            tick = GLib.timeout_add(60, spin)
    else:
        w.hide()


def schedule(*args):
    global pending
    if not pending:
        pending = GLib.timeout_add(130, refresh)


feed = socket.socket(socket.AF_UNIX)
feed.connect(str(runtime / "hypr" / os.environ["HYPRLAND_INSTANCE_SIGNATURE"] / ".socket2.sock"))


def events(*args):
    data = feed.recv(65536)
    if not data:
        Gtk.main_quit()
        return False
    if any(
        key in data
        for key in (
            b"workspace",
            b"openwindow",
            b"closewindow",
            b"movewindow",
            b"activespecial",
            b"focusedmon",
            b"changefloatingmode",
            b"fullscreen",
            b"monitoradded",
            b"monitorremoved",
            b"activewindowv2",
        )
    ):
        schedule()
    return True


GLib.io_add_watch(feed, GLib.IO_IN | GLib.IO_HUP, events)
bus.signal_subscribe(
    None,
    "org.freedesktop.DBus.Properties",
    "PropertiesChanged",
    "/org/mpris/MediaPlayer2",
    iface,
    Gio.DBusSignalFlags.NONE,
    lambda *a: (
        schedule() if any(k in a[5].unpack()[1] for k in ("PlaybackStatus", "Metadata")) else None
    ),
)
bus.signal_subscribe(
    "org.freedesktop.DBus",
    "org.freedesktop.DBus",
    "NameOwnerChanged",
    None,
    None,
    Gio.DBusSignalFlags.NONE,
    lambda *a: schedule() if a[5].unpack()[0].startswith("org.mpris.") else None,
)
watch = []
delayed = 0


def ready():
    global delayed
    delayed = 0
    schedule()
    return False


def changed(*args):
    global delayed
    theme()
    schedule()
    if delayed:
        GLib.source_remove(delayed)
    delayed = GLib.timeout_add(1900, ready)


for path in palette, motion, game:
    monitor = Gio.File.new_for_path(str(path)).monitor_file(Gio.FileMonitorFlags.NONE, None)
    monitor.connect("changed", changed)
    watch.append(monitor)
changed()
Gtk.main()
