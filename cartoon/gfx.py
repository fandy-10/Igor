"""Общие графические утилиты и палитра (pycairo)."""
from __future__ import annotations

import math

import cairo

TAU = 2 * math.pi
W, H = 720, 1280
FONT = "DejaVu Sans"


# --------------------------------------------------------------------------- #
# Утилиты
# --------------------------------------------------------------------------- #
def hexc(h: str, a: float = 1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def mixc(c1, c2, k: float):
    return tuple(a + (b - a) * k for a, b in zip(c1, c2))


def alpha(c, a: float):
    return (c[0], c[1], c[2], c[3] * a)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back_out(x):
    x = clamp(x)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def lerp(a, b, k):
    return a + (b - a) * k


def hrand(i: float, k: float = 0.0) -> float:
    """Детерминированное «случайное» 0..1."""
    v = math.sin(i * 127.1 + k * 311.7 + 0.123) * 43758.5453
    return v - math.floor(v)


def wobble(t, i=0.0, f=1.0):
    return math.sin(t * f * 2.1 + i * 1.7) * 0.6 + math.sin(t * f * 3.3 + i * 4.1) * 0.4


INK = hexc("#2b1d2e")
SKIN_W = hexc("#f7c9a4")
SKIN_H = hexc("#efb98f")
HAIR_W = hexc("#e0592c")
HAIR_W2 = hexc("#f07a3c")
CURLER = hexc("#ff8fc0")
GOWN = hexc("#f6a3bf")
PJ = hexc("#4f7bd0")
PJ2 = hexc("#a9c4f2")
BLANKET = hexc("#7d64c6")
BLANKET2 = hexc("#9a84dc")
SHEET = hexc("#e9ecf8")
PILLOW = hexc("#f4f5fc")
WOOD = hexc("#8a5a3e")
WOOD2 = hexc("#6e452f")
FLOOR = hexc("#5b4256")
FLOOR2 = hexc("#4d3649")
RUG = hexc("#3f6f73")
GAS = hexc("#a6d94a")
GAS_D = hexc("#5f9a22")
PINKGAS = hexc("#ff9fd0")
PINKGAS_D = hexc("#d94f97")
RED = hexc("#e8402a")
YELLOW = hexc("#ffe14d")
WHITE = hexc("#ffffff")
BLUSH = hexc("#ff6f91")


def setc(cr, c):
    cr.set_source_rgba(*c)


def ell(cr, cx, cy, rx, ry, rot=0.0):
    cr.save()
    cr.translate(cx, cy)
    cr.rotate(rot)
    cr.scale(max(rx, 0.01), max(ry, 0.01))
    cr.new_sub_path()
    cr.arc(0, 0, 1, 0, TAU)
    cr.restore()


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def paint(cr, fill=None, line=INK, lw=4.0):
    if fill is not None:
        setc(cr, fill)
        if lw and line is not None:
            cr.fill_preserve()
        else:
            cr.fill()
            return
    if lw and line is not None:
        setc(cr, line)
        cr.set_line_width(lw)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.stroke()
    else:
        cr.new_path()


def stroke(cr, c=INK, lw=4.0):
    setc(cr, c)
    cr.set_line_width(lw)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.stroke()


def heart_path(cr, x, y, s):
    cr.new_sub_path()
    cr.move_to(x, y + s * 0.38)
    cr.curve_to(x - s * 0.62, y - s * 0.02, x - s * 0.48, y - s * 0.62, x, y - s * 0.24)
    cr.curve_to(x + s * 0.48, y - s * 0.62, x + s * 0.62, y - s * 0.02, x, y + s * 0.38)
    cr.close_path()


def star_path(cr, x, y, r1, r2, n=5, rot=-math.pi / 2, jitter=0.0, seed=0):
    cr.new_sub_path()
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        if jitter:
            r *= 1 + jitter * (hrand(seed + i) - 0.5)
        a = rot + i * math.pi / n
        if i == 0:
            cr.move_to(x + r * math.cos(a), y + r * math.sin(a))
        else:
            cr.line_to(x + r * math.cos(a), y + r * math.sin(a))
    cr.close_path()


def text(cr, s, x, y, size, fill=WHITE, outline=INK, lw=None, rot=0.0, anchor="c", weight=True):
    cr.save()
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if weight else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    ext = cr.text_extents(s)
    cr.translate(x, y)
    cr.rotate(rot)
    dx = -ext.x_advance / 2 if anchor == "c" else (-ext.x_advance if anchor == "r" else 0)
    cr.move_to(dx, size * 0.36)
    cr.text_path(s)
    if outline is not None:
        setc(cr, outline)
        cr.set_line_width(lw if lw is not None else size * 0.17)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.stroke_preserve()
    setc(cr, fill)
    cr.fill()
    cr.restore()


def text_w(cr, s, size, weight=True) -> float:
    cr.save()
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if weight else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    w = cr.text_extents(s).x_advance
    cr.restore()
    return w
