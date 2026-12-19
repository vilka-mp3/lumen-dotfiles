"""Small, deterministic palette analysis for local wallpapers. No network or daemon."""

import colorsys
from functools import lru_cache
from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf as P


def rgb(code):
    return [v / 255 for v in bytes.fromhex(code[1:])]


def hexcolor(c):
    return "#" + "".join(f"{min(255, max(0, round(v * 255))):02x}" for v in c)


def mix(a, b, x):
    return hexcolor([u + (v - u) * x for u, v in zip(rgb(a), rgb(b))])


def luminance(c):
    return sum(
        k * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
        for k, v in zip((0.2126, 0.7152, 0.0722), rgb(c))
    )


def contrast(a, b):
    hi, lo = sorted([luminance(a), luminance(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def readable(c, bg, ratio):
    for _ in range(24):
        if contrast(c, bg) >= ratio:
            break
        c = mix(c, "#ffffff", 0.08)
    return c


@lru_cache(maxsize=12)
def inspect_image(path, stamp):
    # The 96 × 54 sample intentionally gives small, saturated details more
    # weight than flat regions. Dark neutrals never contribute arbitrary hues.
    try:
        # Match the compositor's centred cover crop, including portrait artwork.
        info, w, h = P.Pixbuf.get_file_info(str(path))
        if not info or w <= 0 or h <= 0:
            raise ValueError("unreadable image")
        scale = max(96 / w, 54 / h)
        dx, dy = max(96, round(w * scale)), max(54, round(h * scale))
        if dx * dy > 500_000:
            dx, dy = 96, 54
        p = P.Pixbuf.new_from_file_at_scale(str(path), dx, dy, False)
        buf = p.get_pixels()
        stride, channels = p.get_rowstride(), p.get_n_channels()
        start = ((p.get_height() - 54) // 2) * stride + ((p.get_width() - 96) // 2) * channels
        pixels = [
            (buf[i] / 255, buf[i + 1] / 255, buf[i + 2] / 255)
            for y in range(54)
            for x in range(96)
            for i in [start + y * stride + x * channels]
        ]
    except Exception:
        pixels = [(0.1, 0.1, 0.1)] * (96 * 54)
    hist = [0.0] * 36
    luma = []
    for col in pixels:
        h, s, v = colorsys.rgb_to_hsv(*col)
        chroma = s * v
        if chroma > 0.073 and s > 0.11:
            w = (chroma**1.54) * (0.6 + 0.4 * s)
            i = round(h * 36) % 36
            hist[i] += w
            hist[i - 1] += 0.55 * w
            hist[(i + 1) % 36] += 0.55 * w
        luma.append(0.2126 * col[0] + 0.7152 * col[1] + 0.0722 * col[2])
    peak = max(range(36), key=hist.__getitem__)
    mono = hist[peak] < 1.9
    hue = 347 / 360 if mono else peak / 36
    distant = [i for i in range(36) if 5 <= abs(peak - i) <= 31]
    second = max(distant, key=hist.__getitem__)
    h2 = (hue + 0.087) % 1 if mono or hist[second] < hist[peak] * 0.045 else second / 36

    def zone(x0, y0):
        xs = [y * 96 + x for y in range(y0, y0 + 10) for x in range(x0, x0 + 19)]
        avg = sum(luma[i] for i in xs) / len(xs)
        grain = sum(abs(luma[i] - luma[i + 1]) + abs(luma[i] - luma[i + 96]) for i in xs) / len(xs)
        return grain + 0.04 * avg, avg

    zones = [zone(x, y) for x, y in ((3, 2), (75, 2), (3, 41))]
    index = min(range(3), key=lambda k: zones[k][0])
    left = sum(luma[::96] + luma[1::96]) / 108
    return hue, h2, mono, sum(luma) / len(luma), left, index, tuple(v[1] for v in zones)


def analyze(path, tone="film", light=False):
    p = Path(path)
    hue, h2, mono, mean, left, index, zones = inspect_image(
        str(p), p.stat().st_mtime_ns if p.exists() else 0
    )
    sat = {"film": 0.53, "ink": 0.1, "vivid": 0.74}[tone]
    if mono and tone == "film":
        sat = 0.6
    accent = hexcolor(colorsys.hsv_to_rgb(hue, sat, 1))
    alt = hexcolor(colorsys.hsv_to_rgb(h2, sat * 0.53, 0.96))
    if tone == "ink":
        accent = "#e7e5df"
        alt = "#bfbbbd"
    base = "#09090e" if mean < 0.45 else "#141419"
    bg = mix(base, accent, 0.043 if tone != "vivid" else 0.08)
    fg = mix("#f7f5f1", alt, 0.085)
    panel = mix(bg, fg, 0.071)
    accent = readable(accent, panel, 5.25)
    alt = readable(alt, panel, 5.25)
    red = readable("#ff6b80", panel, 5)
    result = dict(
        bg=bg,
        fg=fg,
        panel=panel,
        accent=accent,
        alt=alt,
        red=red,
        tone=tone,
        mono=mono,
        clockCorner=index,
        bright=zones[index] > 0.58,
        cornerLight=[v > 0.58 for v in zones],
        dialInk=mix(accent, "#060408", 0.61),
        dialLight=accent,
        density=round(0.84 + 0.13 * left, 3),
        brightness=round(mean, 3),
    )
    if light:
        result.update(
            bg="#f2efec",
            fg="#17151a",
            panel=mix("#fffefe", accent, 0.14),
            accent=mix(accent, "#060408", 0.61),
            alt=mix(alt, "#060408", 0.65),
            red="#95213f",
        )
    return result


def variant(p):
    bg, fg, panel, a, b, error = (p[k] for k in ("bg", "fg", "panel", "accent", "alt", "red"))
    # Keep ANSI status hues meaningful; tint neutral surfaces, selection and cursor.
    light = luminance(bg) > 0.5
    hues = (
        ["#a01e39", "#137747", "#864d00", "#2c4fa8", "#744799", "#05616e"]
        if light
        else ["#ff6e87", "#82e7ac", "#ffcf80", "#92b5ff", "#dc9af9", "#78dede"]
    )
    names = ["red", "green", "yellow", "blue", "magenta", "cyan"]
    regular = {n: mix(v, a, 0.075) for n, v in zip(names, hues)}
    bright = {n: mix(v, fg, 0.19) for n, v in regular.items()}
    regular.update(black=panel, white=mix(fg, bg, 0.17))
    bright.update(black=mix(bg, fg, 0.54), white=fg)
    return dict(
        primary=a,
        on_primary=bg,
        secondary=b,
        on_secondary=bg,
        tertiary=mix(a, b, 0.5),
        on_tertiary=bg,
        error=error,
        on_error=bg,
        surface=bg,
        on_surface=fg,
        surface_container=panel,
        on_surface_variant=mix(fg, bg, 0.22),
        outline_variant=mix(fg, bg, 0.65),
        hover=mix(bg, a, 0.25),
        on_hover=fg,
        terminal=dict(
            background=bg,
            foreground=fg,
            cursor=a,
            cursor_text=bg,
            normal=regular,
            bright=bright,
            selection_bg=mix(bg, a, 0.34),
            selection_fg=fg,
        ),
    )


def noctalia(path, tone):
    return {
        "version": 2,
        "base": "Lumen",
        "dark": variant(analyze(path, tone, False)),
        "light": variant(analyze(path, tone, True)),
    }
