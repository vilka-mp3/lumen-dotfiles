"""Eclipse clock drawn only on an empty workspace, with zero idle frame ticks."""

import json
import time
from datetime import datetime
from pathlib import Path

import cairo
import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import GLib, Pango, PangoCairo

W, H = 464, 218
assets = Path.home() / ".cache/lumen/colors.json"


def config():
    try:
        return json.loads(assets.read_text())
    except (ValueError, OSError):
        return {}


def empty_workspace(monitors, workspaces):
    """Return the desktop for the widgets, or None while a window covers it."""
    counts = {w["id"]: w["windows"] for w in workspaces}
    visible = []
    for monitor in monitors:
        if not monitor.get("dpmsStatus", True):
            continue
        current = (monitor.get("activeWorkspace") or {}).get("id")
        # A closed special workspace has no id on Hyprland 0.57.
        special = monitor.get("specialWorkspace") or {}
        if special.get("id") or special.get("name") or counts.get(current) != 0:
            return None
        visible.append(current)
    return visible[0] if visible else None


def paint(c, p, ws=1, now=None, t=1):
    now = now or datetime.now()
    k = {"left": 0, "right": 1}.get(p.get("clock"), p.get("clockCorner", 0))
    levels = p.get("cornerLight", [])
    bright = levels[k] if k < len(levels) else p.get("bright", False)
    accent = (
        p.get("dialInk", "#272329") if bright else p.get("dialLight", p.get("accent", "#ff7694"))
    )
    ink = "#121018" if bright else "#fffaf5"
    outline = "#fffaf5" if bright else "#08070b"

    def color(code, opacity=1):
        c.set_source_rgba(*(i / 255 for i in bytes.fromhex(code[1:])), opacity)

    def line(x, y, x1, y1, v=ink, a=0.8, width=1):
        color(v, a)
        c.set_line_width(width)
        c.move_to(x, y)
        c.line_to(x1, y1)
        c.stroke()

    def spark(x, y, r, v):
        color(v)
        c.move_to(x - r, y)
        for dx, dy in [(0, -r * 1.35), (r, 0), (0, r * 1.35), (-r, 0)]:
            c.curve_to(x, y, x, y, x + dx, y + dy)
        c.fill()

    def font(x, y, s, face, size, v=ink, spacing=0, center=True):
        l = PangoCairo.create_layout(c)
        d = Pango.FontDescription.from_string(face)
        d.set_absolute_size(size * Pango.SCALE)
        l.set_font_description(d)
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_letter_spacing_new(int(spacing * Pango.SCALE)))
        l.set_attributes(attrs)
        l.set_text(s, -1)
        rect = l.get_pixel_extents()[0]
        if center:
            x -= rect.width / 2
        y -= rect.height / 2
        for offset in (2, 1, 0):
            if offset:
                color(outline, 0.34)
            else:
                color(v)
            c.move_to(x - rect.x, y - rect.y + offset)
            PangoCairo.show_layout(c, l)

    c.save()
    c.set_operator(cairo.OPERATOR_CLEAR)
    c.paint()
    c.set_operator(cairo.OPERATOR_OVER)
    c.translate(-14 * (1 - t), 0)
    # A feathered glow gives thin strokes contrast over changing video detail.
    c.save()
    c.translate(229, 115)
    c.scale(231, 105)
    g = cairo.RadialGradient(0, 0, 0.1, 0, 0, 1)
    for pos, a in [(0, 0.46), (0.57, 0.33), (1, 0)]:
        g.add_color_stop_rgba(pos, *[i / 255 for i in bytes.fromhex(outline[1:])], a)
    c.set_source(g)
    c.paint()
    c.restore()
    c.save()
    c.translate(230, 107)
    c.rotate(-0.25 + 0.045 * (1 - t))
    for sign in (-1, 1):
        c.save()
        c.scale(sign, sign)
        color(ink, 0.52)
        c.set_line_width(0.9)
        c.move_to(-150, -36)
        c.curve_to(-296, -8, -135, 63, 100, 42)
        c.stroke()
        c.restore()
    c.restore()
    spark(408, 43, 9, accent)
    spark(53, 171, 6, ink)
    font(136, 98, now.strftime("%H"), "Noto Serif Light", 112, ink, -6)
    font(313, 98, now.strftime("%M"), "Noto Serif Light Italic", 106, ink, -6)
    spark(224, 90, 8, accent)
    spark(224, 111, 4, accent)
    dates = [
        "января",
        "февраля",
        "марта",
        "апреля",
        "мая",
        "июня",
        "июля",
        "августа",
        "сентября",
        "октября",
        "ноября",
        "декабря",
    ]
    weekday = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"][
        now.weekday()
    ]
    font(
        228,
        184,
        f"{weekday}   /   {now.day} {dates[now.month - 1]}",
        "Adwaita Sans Medium",
        16,
        ink,
        1.3,
    )
    for i in range(10):
        x = 175 + i * 12
        if i + 1 == ws:
            spark(x, 29, 6, accent)
        else:
            line(x, 27, x, 31, ink, 0.68, 1.1)
    c.restore()


class Clock:
    def __init__(self, Gtk, L):
        self.L = L
        self.window = win = Gtk.Window()
        win.set_visual(win.get_screen().get_rgba_visual())
        win.set_app_paintable(True)
        win.set_default_size(W, H)
        # A childless resizable GTK window can acknowledge the layer configure
        # without ever attaching its first Wayland buffer.
        win.set_size_request(W, H)
        win.set_resizable(False)
        L.init_for_window(win)
        L.set_namespace(win, "lumen-clock")
        L.set_keyboard_mode(win, L.KeyboardMode.NONE)
        L.set_layer(win, L.Layer.BOTTOM)
        win.connect("realize", lambda obj: obj.get_window().set_pass_through(True))
        win.connect("draw", self.draw)
        self.p = {}
        self.ws = 0
        self.tick = 0
        self.timer = 0
        self.start = 0

    def draw(self, w, c):
        t = max(0, min(1, (time.monotonic() - self.start) / 0.48))
        paint(c, self.p, self.ws, t=1 - (1 - t) ** 3)
        return True

    def frame(self):
        self.window.queue_draw()
        if time.monotonic() - self.start < 0.48:
            return True
        self.tick = 0
        return False

    def minute(self):
        self.timer = 0
        if self.window.get_visible():
            self.window.queue_draw()
            self.timer = GLib.timeout_add(int((60 - time.time() % 60) * 1000) + 60, self.minute)
        return False

    def show(self, ws):
        p = config()
        if not ws or p.get("clock") == "off" or (p.get("clock") == "auto" and p.get("sceneClock")):
            self.window.hide()
            if self.timer:
                GLib.source_remove(self.timer)
                self.timer = 0
            return
        if ws == self.ws and p == self.p and self.window.get_visible():
            return
        self.p = p
        self.ws = ws
        E = self.L.Edge
        k = {"left": 0, "right": 1}.get(p.get("clock"), p.get("clockCorner", 0))
        for edge in [E.LEFT, E.RIGHT, E.TOP, E.BOTTOM]:
            self.L.set_anchor(
                self.window,
                edge,
                edge in ((E.RIGHT if k == 1 else E.LEFT), (E.BOTTOM if k == 2 else E.TOP)),
            )
            self.L.set_margin(self.window, edge, 52)
        self.start = time.monotonic() if p.get("motion") == "cinema" else 0
        self.window.show_all()
        if self.start and not self.tick:
            self.tick = GLib.timeout_add(17, self.frame)
        if not self.timer:
            self.minute()
        self.window.queue_draw()


if __name__ == "__main__":
    # Isolated Cairo surface for the studio. No session or wallpaper changes.
    import base64
    import io
    import re
    import sys

    from palette import mix

    if (
        len(sys.argv) != 4
        or sys.argv[1] != "--preview"
        or not re.fullmatch(r"#[\da-fA-F]{6}", sys.argv[2])
    ):
        raise SystemExit('dial.py --preview "#rrggbb" 0|1')
    accent = sys.argv[2]
    p = dict(bright=sys.argv[3] == "1", dialInk=mix(accent, "#060408", 0.61), dialLight=accent)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    paint(cairo.Context(surf), p)
    buffer = io.BytesIO()
    surf.write_to_png(buffer)
    print("data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii"))
