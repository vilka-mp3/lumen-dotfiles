"""Draw two abstract starter prints at install time, without downloading artwork."""

import math
import random
from pathlib import Path

import cairo


def draw(path, color, side):
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 2560, 1440)
    ctx = cairo.Context(surface)
    ctx.set_source_rgb(0.034, 0.032, 0.05)
    ctx.paint()
    ctx.translate(1280 + side * 335, 715)
    glow = cairo.RadialGradient(0, 0, 350, 0, 0, 1530)
    for position, alpha in [(0, 0.74), (0.055, 0.39), (0.26, 0.12), (1, 0)]:
        glow.add_color_stop_rgba(position, *color, alpha)
    ctx.set_source(glow)
    ctx.paint()
    rng = random.Random(31)
    for _ in range(5500):
        ctx.set_source_rgba(1, 0.95, 0.9, rng.uniform(0.04, 0.72))
        ctx.arc(
            rng.uniform(-1670, 1670),
            rng.uniform(-720, 720),
            rng.random() ** 3 * 1.65 + 0.25,
            0,
            math.tau,
        )
        ctx.fill()
    ctx.set_source_rgb(0.022, 0.021, 0.034)
    ctx.arc(0, 0, 383, 0, math.tau)
    ctx.fill_preserve()
    ctx.set_source_rgb(*color)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.rotate(-side * 0.39)
    for i in range(-19, 20):
        ctx.save()
        ctx.rotate(i * 0.006)
        ctx.scale(1, 0.12 + i * 0.002)
        ctx.arc(0, 0, 921 + i * 5, -0.48, math.pi + 0.48)
        ctx.restore()
        ctx.set_line_width(1 if i else 3)
        ctx.set_source_rgba(*color, 0.12 + 0.6 * (1 - abs(i) / 20))
        ctx.stroke()
    ctx.set_source_rgb(1, 0.97, 0.92)
    ctx.arc(0, 111, 8, 0, math.tau)
    ctx.fill()
    surface.write_to_png(str(path))


if __name__ == "__main__":
    root = Path(__file__).parent / "prints"
    root.mkdir(exist_ok=True)
    draw(root / "Garnet.png", (0.99, 0.27, 0.39), 1)
    draw(root / "Glacier.png", (0.36, 0.86, 1), -1)
