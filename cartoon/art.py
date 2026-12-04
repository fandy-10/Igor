"""
2D-графика мультика (pycairo). Всё рисуется векторно, кадр — вид на кровать сверху.

Логическое поле 720x1280 (9:16); рендер масштабирует его до нужного разрешения.
Мир: кровать, жена (слева), муж (справа). Камера = центр + зум.
"""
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


# --------------------------------------------------------------------------- #
# Геометрия мира
# --------------------------------------------------------------------------- #
BED = (100, 205, 620, 1150)
WHEAD = (235, 340)
WNOSE = (235, 352)
HHEAD = (485, 342)
H_LIE_C = (0, 275)        # центр тела мужа (лёжа) относительно головы
H_AIM_POS = (398, 350)    # центр ягодиц в позе «прицел»
H_AIM_C = (95, 0)


def husband_center(aim: float):
    a = ease(aim)
    lie = (HHEAD[0] + H_LIE_C[0], HHEAD[1] + H_LIE_C[1])
    aimc = (H_AIM_POS[0] + H_AIM_C[0], H_AIM_POS[1] + H_AIM_C[1])
    return lerp(lie[0], aimc[0], a), lerp(lie[1], aimc[1], a) - 40 * math.sin(math.pi * a)


def fart_origin(kind: str):
    if kind == "hip":
        return HHEAD[0] - 10, HHEAD[1] + 280
    return H_AIM_POS[0] - 82, H_AIM_POS[1] + 2


# --------------------------------------------------------------------------- #
# Комната и кровать
# --------------------------------------------------------------------------- #
def draw_room(cr, f):
    # пол из досок
    setc(cr, FLOOR)
    cr.rectangle(-300, -300, 1320, 1900)
    cr.fill()
    setc(cr, FLOOR2)
    cr.set_line_width(3)
    for i in range(-6, 20):
        x = i * 64
        cr.move_to(x, -300)
        cr.line_to(x, 1600)
        cr.stroke()
        for j in range(-3, 14):
            y = j * 150 + (i % 3) * 50
            cr.move_to(x, y)
            cr.line_to(x + 64, y)
            cr.stroke()
    # стена у изголовья
    setc(cr, hexc("#7c5f86"))
    cr.rectangle(-300, -300, 1320, 410)
    cr.fill()
    setc(cr, hexc("#6a4f74"))
    for i in range(-5, 22):
        ell(cr, i * 48 + 24, 60, 6, 6)
        cr.fill()
    setc(cr, hexc("#4b3654"))
    cr.rectangle(-300, 104, 1320, 14)
    cr.fill()
    # ковёр
    ell(cr, 360, 1225, 420, 120)
    paint(cr, RUG, INK, 4)
    ell(cr, 360, 1225, 380, 95)
    paint(cr, None, hexc("#5f9a9c"), 5)

    # тумбочки
    for x0 in (-70, 632):
        rrect(cr, x0, 150, 158, 190, 14)
        paint(cr, WOOD, INK, 4)
        rrect(cr, x0 + 10, 160, 138, 170, 10)
        paint(cr, hexc("#9a6a4c"), None, 0)
    # будильник (слева)
    draw_clock(cr, f, 40, 258)
    # ночник (справа)
    lamp = f.v["lamp"]
    ell(cr, 690, 225, 46, 46)
    paint(cr, mixc(hexc("#d8c9a3"), hexc("#fff3b0"), lamp), INK, 4)
    ell(cr, 690, 225, 16, 16)
    paint(cr, mixc(hexc("#a08f6a"), hexc("#ffffff"), lamp), INK, 3)
    # стакан воды
    ell(cr, 668, 300, 14, 14)
    paint(cr, hexc("#bfe6ff", 0.8), INK, 3)

    # кровать
    x0, y0, x1, y1 = BED
    rrect(cr, x0 - 18, y0 - 10, x1 - x0 + 36, y1 - y0 + 26, 22)
    paint(cr, WOOD, INK, 5)
    rrect(cr, x0, y0 + 20, x1 - x0, y1 - y0 - 18, 14)
    paint(cr, SHEET, INK, 4)
    # изголовье
    rrect(cr, x0 - 30, y0 - 60, x1 - x0 + 60, 62, 18)
    paint(cr, WOOD2, INK, 5)
    for i in range(7):
        ell(cr, x0 + 10 + i * (x1 - x0 - 20) / 6, y0 - 29, 9, 9)
        paint(cr, hexc("#a87552"), INK, 3)
    # подушки
    for px in (118, 368):
        rrect(cr, px, 262, 234, 150, 46)
        paint(cr, PILLOW, INK, 4)
        cr.move_to(px + 30, 292)
        cr.curve_to(px + 90, 282, px + 150, 300, px + 205, 288)
        stroke(cr, hexc("#d5d9ea"), 4)


def draw_clock(cr, f, x, y):
    txt = f.clock
    rrect(cr, x - 46, y - 30, 92, 60, 14)
    paint(cr, hexc("#d23c3c"), INK, 4)
    rrect(cr, x - 36, y - 20, 72, 40, 8)
    paint(cr, hexc("#1b1420"), None, 0)
    text(cr, txt, x, y, 22, hexc("#6dff8a"), None)


def draw_blanket(cr, f):
    x0, y0, x1, y1 = BED
    top = 470
    cr.save()
    rrect(cr, x0 - 10, top, x1 - x0 + 20, y1 - top + 8, 26)
    paint(cr, BLANKET, INK, 5)
    rrect(cr, x0 - 10, top, x1 - x0 + 20, y1 - top + 8, 26)
    cr.clip()
    # стёжка ромбиками
    setc(cr, alpha(hexc("#ffffff"), 0.13))
    cr.set_line_width(3)
    for i in range(-10, 20):
        cr.move_to(x0 - 20 + i * 70, top)
        cr.line_to(x0 - 20 + i * 70 + 700, top + 700)
        cr.move_to(x0 - 20 + i * 70, top)
        cr.line_to(x0 - 20 + i * 70 - 700, top + 700)
    cr.stroke()
    # силуэт ног жены под одеялом
    br = 1 + 0.015 * math.sin(f.t * 1.6)
    for lx in (195, 275):
        ell(cr, lx, 820, 46 * br, 260)
        setc(cr, alpha(BLANKET2, 0.55))
        cr.fill()
    ell(cr, 235, 590, 120 * br, 110 * br)
    setc(cr, alpha(BLANKET2, 0.45))
    cr.fill()
    cr.restore()
    # отворот простыни
    rrect(cr, x0 - 10, top - 6, x1 - x0 + 20, 40, 14)
    paint(cr, SHEET, INK, 4)


def draw_wall(cr):
    for i, (y, r) in enumerate([(268, 0.05), (420, -0.06), (572, 0.04), (724, -0.05), (876, 0.06)]):
        cr.save()
        cr.translate(362, y + 68)
        cr.rotate(r)
        rrect(cr, -38, -76, 76, 152, 26)
        paint(cr, hexc("#fbe9f2") if i % 2 else PILLOW, INK, 4)
        cr.move_to(-18, -50)
        cr.line_to(-18, 50)
        stroke(cr, hexc("#d8d9e8"), 3)
        cr.restore()


# --------------------------------------------------------------------------- #
# Лица: глаза, брови, рты
# --------------------------------------------------------------------------- #
def blink(t, seed):
    ph = (t + seed * 1.37) % 3.9
    return ph < 0.13


def draw_eye(cr, kind, x, y, s, look, t, side, lashes=False, seed=0):
    """side: -1 левый глаз, +1 правый (на экране)."""
    lx, ly = look
    if kind in ("open", "wide", "sparkle", "puppy", "sly", "half", "angry") and blink(t, seed):
        kind = "closed"
    if kind == "peek":
        kind = "closed" if side < 0 else "peekopen"
    if kind == "closed":
        cr.new_path()
        cr.arc(x, y - 6 * s, 12 * s, 0.18 * math.pi, 0.82 * math.pi)
        stroke(cr, INK, 3.6 * s)
        if lashes:
            for k in (-1, 0, 1):
                a = math.pi / 2 + k * 0.45
                cx, cy = x + 12 * s * math.cos(a), y - 6 * s + 12 * s * math.sin(a)
                cr.move_to(cx, cy)
                cr.line_to(cx + 6 * s * math.cos(a), cy + 6 * s * math.sin(a))
                stroke(cr, INK, 2.5 * s)
        return
    if kind == "happy":
        cr.new_path()
        cr.arc(x, y + 6 * s, 12 * s, 1.15 * math.pi, 1.85 * math.pi)
        stroke(cr, INK, 4 * s)
        return
    if kind in ("squeeze", "xx"):
        k = 1.3 if kind == "xx" else 1.0
        d = -side
        cr.move_to(x - d * 11 * s * k, y - 9 * s * k)
        cr.line_to(x + d * 9 * s * k, y)
        cr.line_to(x - d * 11 * s * k, y + 9 * s * k)
        stroke(cr, INK, 4 * s)
        return
    if kind == "spiral":
        cr.new_path()
        for i in range(60):
            a = i * 0.33 + t * 9 * side
            r = i * 0.24 * s
            px, py = x + r * math.cos(a), y + r * math.sin(a)
            (cr.move_to if i == 0 else cr.line_to)(px, py)
        stroke(cr, INK, 2.6 * s)
        return
    if kind == "heart":
        pul = 1 + 0.12 * math.sin(t * 9)
        heart_path(cr, x, y, 30 * s * pul)
        paint(cr, hexc("#ff3d6e"), INK, 3 * s)
        ell(cr, x - 6 * s, y - 7 * s, 3.5 * s, 2.5 * s)
        setc(cr, WHITE)
        cr.fill()
        return
    rx, ry = 11 * s, 14 * s
    pr = 6.5 * s
    if kind == "wide":
        rx, ry, pr = 15 * s, 19 * s, 3.8 * s
    elif kind in ("sparkle", "puppy"):
        rx, ry, pr = 13 * s, 16 * s, 9.5 * s
    ell(cr, x, y, rx, ry)
    paint(cr, WHITE, INK, 3.2 * s)
    px, py = x + lx * (rx - pr - 2 * s), y + ly * (ry - pr - 2 * s)
    ell(cr, px, py, pr, pr)
    setc(cr, INK)
    cr.fill()
    ell(cr, px - pr * 0.35, py - pr * 0.4, pr * 0.32, pr * 0.32)
    setc(cr, WHITE)
    cr.fill()
    if kind in ("sparkle", "puppy"):
        ell(cr, px + pr * 0.35, py + pr * 0.35, pr * 0.18, pr * 0.18)
        setc(cr, WHITE)
        cr.fill()
        if kind == "puppy":
            cr.new_path()
            cr.arc(x, y + 2 * s, rx * 0.95, 0.2 * math.pi, 0.8 * math.pi)
            stroke(cr, hexc("#9fe0ff"), 2.4 * s)
    # веки
    lid = {"sly": 0.5, "half": 0.55, "peekopen": 0.45, "angry": 0.35}.get(kind)
    if lid:
        cr.save()
        ell(cr, x, y, rx, ry)
        cr.clip()
        cr.new_path()
        ly0 = y - ry + 2 * ry * lid
        if kind == "angry":
            xin, xout = x - side * rx, x + side * rx
            yin, yout = ly0 + 6 * s, ly0 - 6 * s
            left, right = ((xin, yin), (xout, yout)) if xin < xout else ((xout, yout), (xin, yin))
            cr.move_to(x - rx - 3, y - ry - 3)
            cr.line_to(x + rx + 3, y - ry - 3)
            cr.line_to(right[0] + 3, right[1])
            cr.line_to(left[0] - 3, left[1])
            cr.close_path()
        else:
            cr.rectangle(x - rx - 3, y - ry - 3, 2 * rx + 6, ly0 - (y - ry - 3))
        setc(cr, f_lid_color[0])
        cr.fill_preserve()
        stroke(cr, INK, 3 * s)
        cr.restore()
        ell(cr, x, y, rx, ry)
        paint(cr, None, INK, 3.2 * s)
    if lashes:
        for k in (0, 1):
            a = -math.pi / 2 + side * (0.6 + k * 0.35)
            cx, cy = x + rx * math.cos(a), y + ry * math.sin(a)
            cr.move_to(cx, cy)
            cr.line_to(cx + 7 * s * math.cos(a), cy + 7 * s * math.sin(a))
            stroke(cr, INK, 2.5 * s)


f_lid_color = [SKIN_W]


def draw_brow(cr, x, y, s, raise_, side, worry=0.0, thick=4.0, color=INK, asym=0.0):
    """raise_: +1 удивление, -1 злость (внутренний край вниз); worry: внутренний край вверх."""
    up = raise_ * 7 * s + asym * side * 6 * s
    xi, xo = x - side * 13 * s, x + side * 13 * s     # внутренний край ближе к центру лица
    yi = yo = y - up
    if raise_ < 0:
        yi += 9 * s * -raise_
        yo -= 4 * s * -raise_
    if worry:
        yi -= 9 * s * worry
        yo += 5 * s * worry
    cr.move_to(xi, yi)
    cr.curve_to(xi + side * 8 * s, yi - 5 * s, xo - side * 8 * s, yo - 5 * s, xo, yo)
    stroke(cr, color, thick * s)


def draw_mouth(cr, kind, x, y, s, talk, t):
    talking = talk > 0.06
    tk = clamp(talk * 1.4)
    if talking and kind in ("sleep", "flat", "smile", "smug", "hmm", "cat", "pout", "o_small", "wavy",
                            "sly", "down", "puff", "wobble", "whistle", "snore", "sleep_big"):
        kind = "talk_smile" if kind in ("smile", "smug", "cat", "sly") else "talk"
    if talking and kind == "grin":
        kind = "talk_smile"
    if talking and kind == "grit":
        kind = "grit_open"
    if talking and kind == "bigsmile":
        kind = "bigsmile_talk"

    if kind == "sleep":
        b = 1 + 0.25 * math.sin(t * 1.6)
        ell(cr, x, y, 5 * s, 4.5 * s * b)
        paint(cr, hexc("#7a2a3a"), INK, 2.5 * s)
    elif kind in ("sleep_big", "snore"):
        b = 0.6 + 0.4 * abs(math.sin(t * (1.8 if kind == "snore" else 2.6)))
        ell(cr, x, y, 10 * s, 10 * s * b)
        paint(cr, hexc("#7a2a3a"), INK, 3 * s)
    elif kind == "flat":
        cr.move_to(x - 13 * s, y)
        cr.line_to(x + 13 * s, y)
        stroke(cr, INK, 3.5 * s)
    elif kind == "smile":
        cr.new_path()
        cr.arc(x, y - 10 * s, 15 * s, 0.2 * math.pi, 0.8 * math.pi)
        stroke(cr, INK, 3.6 * s)
    elif kind == "down":
        cr.new_path()
        cr.arc(x, y + 12 * s, 13 * s, 1.2 * math.pi, 1.8 * math.pi)
        stroke(cr, INK, 3.6 * s)
    elif kind == "pout":
        cr.new_path()
        cr.arc(x, y + 6 * s, 7 * s, 1.15 * math.pi, 1.85 * math.pi)
        stroke(cr, INK, 3.4 * s)
    elif kind == "cat":
        cr.new_path()
        cr.arc(x - 6 * s, y - 2 * s, 6 * s, 0.05 * math.pi, 0.95 * math.pi)
        cr.new_sub_path()
        cr.arc(x + 6 * s, y - 2 * s, 6 * s, 0.05 * math.pi, 0.95 * math.pi)
        stroke(cr, INK, 3.4 * s)
    elif kind == "smug" or kind == "sly":
        cr.move_to(x - 16 * s, y + 2 * s)
        cr.curve_to(x - 4 * s, y + 6 * s, x + 8 * s, y + 2 * s, x + 17 * s, y - 8 * s)
        stroke(cr, INK, 3.6 * s)
        cr.move_to(x + 14 * s, y - 11 * s)
        cr.line_to(x + 19 * s, y - 5 * s)
        stroke(cr, INK, 2.5 * s)
    elif kind == "hmm":
        cr.move_to(x - 4 * s, y + 2 * s)
        cr.line_to(x + 12 * s, y - 2 * s)
        stroke(cr, INK, 3.5 * s)
    elif kind == "wavy":
        cr.new_path()
        for i in range(21):
            px = x - 16 * s + i * 1.6 * s
            py = y + 3.2 * s * math.sin(i * 0.95 + t * 6)
            (cr.move_to if i == 0 else cr.line_to)(px, py)
        stroke(cr, INK, 3.4 * s)
    elif kind == "wobble":
        cr.new_path()
        for i in range(9):
            px = x - 14 * s + i * 3.5 * s
            py = y + (3 * s if i % 2 else -3 * s) + math.sin(t * 30) * s
            (cr.move_to if i == 0 else cr.line_to)(px, py)
        stroke(cr, INK, 3.2 * s)
    elif kind in ("o", "o_small", "whistle"):
        r = {"o": (9, 12), "o_small": (5, 5), "whistle": (5, 6)}[kind]
        ell(cr, x, y, r[0] * s, r[1] * s)
        paint(cr, hexc("#7a2a3a"), INK, 3 * s)
    elif kind == "cough":
        k = 0.6 + 0.4 * abs(math.sin(t * 11))
        ell(cr, x, y, 13 * s, 11 * s * k, 0.2)
        paint(cr, hexc("#7a2a3a"), INK, 3 * s)
    elif kind == "puff":
        cr.move_to(x - 7 * s, y)
        cr.line_to(x + 7 * s, y)
        stroke(cr, INK, 3.5 * s)
    elif kind in ("grin", "talk_smile", "bigsmile", "bigsmile_talk"):
        dep = {"grin": 12, "talk_smile": 8 + 12 * tk, "bigsmile": 20, "bigsmile_talk": 14 + 10 * tk}[kind]
        wid = 20 if kind in ("grin", "talk_smile") else 24
        cr.new_path()
        cr.move_to(x - wid * s, y - 4 * s)
        cr.curve_to(x - wid * 0.6 * s, y - 2 * s, x + wid * 0.6 * s, y - 2 * s, x + wid * s, y - 4 * s)
        cr.curve_to(x + wid * 0.7 * s, y + dep * s, x - wid * 0.7 * s, y + dep * s, x - wid * s, y - 4 * s)
        cr.close_path()
        paint(cr, hexc("#8e2b3e"), INK, 3.2 * s)
        if dep > 10:
            ell(cr, x, y + dep * 0.55 * s, wid * 0.45 * s, dep * 0.28 * s)
            setc(cr, hexc("#ff7d93"))
            cr.fill()
        cr.rectangle(x - wid * 0.7 * s, y - 3.5 * s, wid * 1.4 * s, 4.5 * s)
        setc(cr, WHITE)
        cr.fill()
    elif kind == "talk":
        h = 3 + 13 * tk
        ell(cr, x, y + h * 0.3 * s, (11 + 3 * tk) * s, h * s)
        paint(cr, hexc("#8e2b3e"), INK, 3 * s)
        if h > 8:
            ell(cr, x, y + h * 0.9 * s, 6 * s, 3 * s)
            setc(cr, hexc("#ff7d93"))
            cr.fill()
    elif kind == "scream":
        k = 0.85 + 0.25 * tk + 0.05 * math.sin(t * 25)
        ell(cr, x, y + 8 * s, 24 * s * k, 30 * s * k)
        paint(cr, hexc("#6d1d2c"), INK, 3.6 * s)
        ell(cr, x, y + 26 * s * k, 14 * s * k, 8 * s * k)
        setc(cr, hexc("#ff7d93"))
        cr.fill()
        cr.rectangle(x - 15 * s * k, y - 18 * s * k, 30 * s * k, 7 * s)
        setc(cr, WHITE)
        cr.fill()
        ell(cr, x, y - 4 * s * k, 3 * s, 5 * s)
        setc(cr, hexc("#ff7d93"))
        cr.fill()
    elif kind in ("grit", "grit_open"):
        h = 15 if kind == "grit" else 15 + 10 * tk
        rrect(cr, x - 20 * s, y - h / 2 * s, 40 * s, h * s, 6 * s)
        paint(cr, WHITE, INK, 3 * s)
        if kind == "grit_open":
            cr.rectangle(x - 18 * s, y - 1.5 * s, 36 * s, 3 * s)
            setc(cr, hexc("#6d1d2c"))
            cr.fill()
        for i in (-1, 0, 1):
            cr.move_to(x + i * 10 * s, y - h / 2 * s)
            cr.line_to(x + i * 10 * s, y + h / 2 * s)
            stroke(cr, INK, 2 * s)


# --------------------------------------------------------------------------- #
# Жена
# --------------------------------------------------------------------------- #
WIFE = {
    "sleep": dict(eyes="closed", brows=0.0, mouth="sleep", zzz=1),
    "sleep_smell": dict(eyes="squeeze", brows=-0.6, mouth="wavy", green=0.45, flare=0.6, stink=1),
    "shock": dict(eyes="wide", brows=1.0, mouth="o", green=0.35, sweat=1, frizz=0.6),
    "scream": dict(eyes="xx", brows=-1.0, mouth="scream", green=0.2, frizz=1.0, lift=1.0, shake=1),
    "angry": dict(eyes="angry", brows=-1.0, mouth="grit", red=0.35, vein=1),
    "smug": dict(eyes="closed", brows=0.5, mouth="smug"),
    "cough": dict(eyes="squeeze", brows=-0.4, mouth="cough", green=0.55, tears=1, stink=1, shake=0.4),
    "sniff": dict(eyes="closed", brows=-0.3, mouth="flat", flare=1.0),
    "curious": dict(eyes="open", look=(-0.6, -0.7), brows=0.5, asym=1.0, mouth="hmm"),
    "wait": dict(eyes="open", look=(1.0, 0.0), brows=0.1, mouth="flat", bags=1),
    "idea": dict(eyes="open", look=(0.0, -1.0), brows=0.8, mouth="grin"),
    "fakesleep": dict(eyes="peek", look=(1.0, 0.2), brows=0.3, mouth="sleep_big", zzz=2),
    "secret_sniff": dict(eyes="peek", look=(1.0, 0.0), brows=0.6, mouth="smile", flare=1.0, blush=0.5),
    "taste": dict(eyes="happy", brows=0.7, mouth="o_small", flare=0.8, blush=0.55, hand="waft"),
    "bliss": dict(eyes="happy", brows=0.6, mouth="cat", blush=0.85, sparkle=1),
    "feed": dict(eyes="sparkle", look=(1.0, 0.1), brows=0.5, mouth="bigsmile", blush=0.4, hand="spoon"),
    "beg": dict(eyes="puppy", look=(0.7, -0.1), brows=0.4, worry=1.0, mouth="pout", blush=0.5, hand="clasp"),
    "ecstasy": dict(eyes="heart", brows=0.8, mouth="bigsmile", blush=1.0, lift=1.0, frizz=0.4, sparkle=1, float=1),
    "love": dict(eyes="happy", brows=0.6, mouth="smile", blush=0.8, sparkle=1),
}


def draw_wife(cr, f, part="front"):
    ex = WIFE.get(f.d["w"], WIFE["sleep"])
    t = f.t
    since = t - f.since["w"]
    pop = back_out(since / 0.25)
    talk = f.talk.get("W", 0.0)
    lift = ex.get("lift", 0) * pop
    shake = ex.get("shake", 0)
    fx = (math.sin(t * 47) * 3.5 + math.sin(t * 31) * 2) * shake
    fy = math.cos(t * 41) * 2.5 * shake
    flt = ex.get("float", 0) * math.sin(t * 2.4) * 6
    hx, hy = WHEAD[0] + fx, WHEAD[1] + fy - lift * 10 + flt
    sc = 1 + 0.1 * lift + 0.01 * math.sin(t * 1.6)

    frizz = max(ex.get("frizz", 0), f.blow)
    if part == "back":
        cr.save()
        cr.translate(hx, hy)
        cr.scale(sc, sc)
        # волосы сзади (облако локонов): сначала контур всех кругов, потом заливка — получается единый силуэт
        curls = []
        for i in range(14):
            a = i / 14 * TAU + 0.1
            r = 80 + 8 * hrand(i, 2) + frizz * 14 * hrand(i, 3 + int(t * 8) % 3)
            rr = 40 + 6 * hrand(i, 1) + frizz * 6
            curls.append((math.cos(a) * r, math.sin(a) * r * 0.92 - 4, rr))
        for x, y, r in curls:
            ell(cr, x, y, r, r)
            stroke(cr, INK, 9)
        for x, y, r in curls:
            ell(cr, x, y, r, r)
            setc(cr, HAIR_W)
            cr.fill()
        for i, (x, y, r) in enumerate(curls):
            cr.new_path()
            cr.arc(x, y, r * 0.55, 0.9 * math.pi + i, 1.9 * math.pi + i)
            stroke(cr, HAIR_W2, 5)
        if frizz > 0.3:
            for i in range(10):
                a = i / 10 * TAU
                r0 = 112
                cr.move_to(math.cos(a) * r0, math.sin(a) * r0)
                cr.line_to(math.cos(a + 0.1) * (r0 + 22 * frizz), math.sin(a + 0.1) * (r0 + 22 * frizz))
                stroke(cr, INK, 3)
        # бигуди
        for i, a in enumerate((-2.55, -2.0, -1.45, -0.9)):
            r = 98 + frizz * 10
            cr.save()
            cr.translate(math.cos(a) * r, math.sin(a) * r)
            cr.rotate(a + math.pi / 2 + frizz * 0.4 * math.sin(t * 20 + i))
            rrect(cr, -24, -13, 48, 26, 12)
            paint(cr, CURLER, INK, 3.5)
            for k in (-12, 0, 12):
                cr.move_to(k, -11)
                cr.line_to(k, 11)
                stroke(cr, hexc("#ffc2dc"), 3)
            cr.restore()
        cr.restore()
        # плечи и ночнушка
        cr.save()
        cr.translate(WHEAD[0], 470)
        cr.move_to(-100, 30)
        cr.curve_to(-96, -40, -60, -70, -26, -78)
        cr.line_to(26, -78)
        cr.curve_to(60, -70, 96, -40, 100, 30)
        cr.close_path()
        paint(cr, GOWN, INK, 4)
        for xx in (-55, 55):
            cr.move_to(xx, -66)
            cr.line_to(xx * 0.8, 20)
            stroke(cr, hexc("#ffd1e0"), 6)
        cr.move_to(-26, -78)
        cr.curve_to(-14, -52, 14, -52, 26, -78)
        paint(cr, SKIN_W, INK, 3.5)
        cr.restore()
        return

    cr.save()
    cr.translate(hx, hy)
    cr.scale(sc, sc)
    # лицо
    ell(cr, 0, 0, 66, 68)
    paint(cr, SKIN_W, INK, 4.5)
    cr.save()
    ell(cr, 0, 0, 64, 66)
    cr.clip()
    g = max(ex.get("green", 0) * ease(since / 0.6), 0)
    if g:
        setc(cr, hexc("#8fd14f", g * 0.55))
        cr.paint()
    rd = ex.get("red", 0)
    if rd:
        setc(cr, hexc("#ff4d4d", rd * 0.45))
        cr.paint()
    # чёлка (локоны на лбу)
    for i in range(5):
        ell(cr, -44 + i * 22, -62, 20, 18)
        setc(cr, HAIR_W)
        cr.fill_preserve()
        stroke(cr, INK, 3)
    cr.restore()
    # румянец
    bl = ex.get("blush", 0)
    if bl:
        for sx in (-1, 1):
            ell(cr, sx * 38, 22, 15, 9)
            setc(cr, alpha(BLUSH, 0.55 * bl))
            cr.fill()
            if bl > 0.6:
                for k in range(3):
                    cr.move_to(sx * 38 - 9 + k * 7, 26)
                    cr.line_to(sx * 38 - 5 + k * 7, 18)
                    stroke(cr, alpha(hexc("#d8466c"), bl), 2)
    if ex.get("bags"):
        for sx in (-1, 1):
            cr.new_path()
            cr.arc(sx * 24, 8, 10, 0.2 * math.pi, 0.8 * math.pi)
            stroke(cr, hexc("#b98aa0"), 2.5)
    # глаза и брови
    f_lid_color[0] = SKIN_W
    look = ex.get("look", (0.0, 0.0))
    for side in (-1, 1):
        draw_eye(cr, ex["eyes"], side * 25, -8, 1.0, look, t, side, lashes=True, seed=1.3)
        draw_brow(cr, side * 25, -34, 1.0, ex.get("brows", 0), side, ex.get("worry", 0), 3.6,
                  hexc("#a8401c"), ex.get("asym", 0))
    # нос
    flare = ex.get("flare", 0)
    sn = 1 + flare * 0.18 * (0.5 + 0.5 * math.sin(t * 10))
    ell(cr, 0, 12, 9 * sn, 7 * sn)
    paint(cr, hexc("#f0ad8a"), INK, 2.6)
    for sx in (-1, 1):
        ell(cr, sx * 4 * sn, 15, 2 + 1.6 * flare, 1.6 + 1.2 * flare)
        setc(cr, INK)
        cr.fill()
    if f.v["pin"] > 0.5:
        draw_pin(cr, 0, 12, 0)
    # рот
    draw_mouth(cr, ex["mouth"], 0, 38, 1.0, talk, t)
    if ex.get("vein"):
        cr.save()
        cr.translate(44, -46)
        k = 1 + 0.15 * math.sin(t * 12)
        cr.scale(k, k)
        for a in range(4):
            cr.save()
            cr.rotate(a * math.pi / 2)
            cr.move_to(4, -12)
            cr.curve_to(4, -4, 4, -4, 12, -4)
            stroke(cr, RED, 4)
            cr.restore()
        cr.restore()
    if ex.get("sweat"):
        draw_drop(cr, 58, -28 + (since * 20) % 20, 1.0)
    if ex.get("tears"):
        for sx in (-1, 1):
            draw_drop(cr, sx * 40, 4 + (t * 30 + sx * 7) % 22, 0.7, hexc("#8fd8ff"))
    cr.restore()

    draw_wife_hands(cr, f, ex)


def draw_drop(cr, x, y, s, c=hexc("#9fdcff")):
    cr.move_to(x, y - 12 * s)
    cr.curve_to(x + 9 * s, y, x + 7 * s, y + 9 * s, x, y + 9 * s)
    cr.curve_to(x - 7 * s, y + 9 * s, x - 9 * s, y, x, y - 12 * s)
    cr.close_path()
    paint(cr, c, INK, 2.5 * s)


def draw_pin(cr, x, y, rot):
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    rrect(cr, -30, -7, 60, 14, 5)
    paint(cr, hexc("#e6b36a"), INK, 3)
    rrect(cr, -30, -2, 60, 4, 2)
    paint(cr, hexc("#c08c47"), None, 0)
    ell(cr, 6, 0, 8, 9)
    paint(cr, hexc("#c7ccd6"), INK, 2.5)
    cr.restore()


def draw_hand(cr, x, y, s=1.0, rot=0.0, c=SKIN_W):
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    ell(cr, 0, 0, 17 * s, 15 * s)
    paint(cr, c, INK, 3.4)
    for k in (-1, 0, 1):
        cr.move_to(k * 7 * s, -14 * s)
        cr.line_to(k * 7 * s, -6 * s)
        stroke(cr, INK, 2.2)
    cr.restore()


def draw_wife_hands(cr, f, ex):
    t = f.t
    hand = ex.get("hand")
    if hand == "waft":
        draw_hand(cr, 175, 480)
        x = 318 + 14 * math.sin(t * 7)
        y = 365 + 10 * math.cos(t * 7)
        cr.move_to(290, 470)
        cr.line_to(x, y + 30)
        stroke(cr, GOWN, 20)
        draw_hand(cr, x, y, 1.0, -0.9 + 0.3 * math.sin(t * 7))
        for k in range(3):
            cr.new_path()
            cr.arc(x - 28, y, 18 + k * 9, 2.4, 3.9)
            stroke(cr, alpha(WHITE, 0.6), 2.5)
    elif hand == "clasp":
        cr.move_to(150, 470)
        cr.line_to(222, 430)
        cr.move_to(320, 470)
        cr.line_to(248, 430)
        stroke(cr, GOWN, 22)
        shake = math.sin(t * 18) * 2
        draw_hand(cr, 225 + shake, 425, 1.05, 0.5)
        draw_hand(cr, 245 + shake, 425, 1.05, -0.5)
    elif hand == "spoon":
        draw_hand(cr, 180, 482)
        bx, by = 290, 560
        ell(cr, bx, by + 6, 50, 40)
        paint(cr, hexc("#d6dbe8"), INK, 4)
        ell(cr, bx, by, 50, 38)
        paint(cr, hexc("#f2f4fa"), INK, 4)
        ell(cr, bx, by, 40, 29)
        paint(cr, hexc("#b0532d"), INK, 3)
        for i in range(9):
            a = i * 2.39
            r = 8 + 14 * hrand(i, 5)
            ell(cr, bx + math.cos(a) * r * 1.2, by + math.sin(a) * r * 0.8, 7, 4.5, a)
            paint(cr, hexc("#7a2e1a"), INK, 1.5)
        k = math.sin(t * 3.0)
        sx, sy = 412 + 18 * k, 398 + 8 * math.sin(t * 6)
        cr.move_to(300, 470)
        cr.line_to(sx - 18, sy + 12)
        stroke(cr, GOWN, 20)
        cr.move_to(sx - 20, sy + 6)
        cr.line_to(sx + 40, sy - 8)
        stroke(cr, hexc("#c7ccd6"), 7)
        ell(cr, sx + 52, sy - 10, 16, 11, -0.2)
        paint(cr, hexc("#c7ccd6"), INK, 3)
        for i in range(3):
            ell(cr, sx + 46 + i * 6, sy - 12 + (i % 2) * 4, 5, 3.5, 0.4)
            paint(cr, hexc("#7a2e1a"), INK, 1.2)
        draw_hand(cr, sx - 12, sy + 6, 1.0, 1.2)
    else:
        draw_hand(cr, 180, 482)
        draw_hand(cr, 292, 482)


# --------------------------------------------------------------------------- #
# Муж
# --------------------------------------------------------------------------- #
HUSB = {
    "sleep": dict(eyes="closed", mouth="snore", zzz=1),
    "awake": dict(eyes="open", look=(0.0, -0.3), mouth="flat"),
    "sneak": dict(eyes="sly", look=(-1.0, 0.0), brows=0.5, asym=1.0, mouth="sly", hands="rub"),
    "innocent": dict(eyes="open", look=(0.6, -1.0), brows=0.8, mouth="whistle", notes=1),
    "dizzy": dict(eyes="spiral", mouth="wavy", stars=1),
    "strain": dict(eyes="squeeze", brows=-1.0, mouth="grit", red=0.6, sweat=1, shake=1),
    "shocked": dict(eyes="wide", look=(-1.0, 0.0), brows=1.0, mouth="o"),
    "scared": dict(eyes="wide", look=(-1.0, 0.0), brows=0.6, worry=1.0, mouth="wobble", sweat=1, shake=0.3),
    "stuffed": dict(eyes="half", look=(-0.3, 0.2), brows=0.0, mouth="puff", cheeks=1),
    "exhausted": dict(eyes="half", look=(-0.5, 0.3), brows=0.0, worry=0.6, mouth="down", bags=1, sweat=1),
}


def stripes(cr, x0, y0, w, h, vertical=True, c=PJ2, step=22, lw=8):
    setc(cr, c)
    cr.set_line_width(lw)
    if vertical:
        x = x0
        while x < x0 + w:
            cr.move_to(x, y0)
            cr.line_to(x, y0 + h)
            x += step
    else:
        y = y0
        while y < y0 + h:
            cr.move_to(x0, y)
            cr.line_to(x0 + w, y)
            y += step
    cr.stroke()


def draw_husband_lie(cr, f, ex):
    """Лёжа на спине; начало координат — центр головы."""
    t = f.t
    belly = f.v["belly"]
    talk = f.talk.get("H", 0.0)
    tw = 78 + 26 * max(0, belly) - 18 * max(0, -belly)
    # ноги
    for sx in (-1, 1):
        rrect(cr, sx * 34 - 27, 255, 54, 275, 24)
        paint(cr, PJ, INK, 4)
        cr.save()
        rrect(cr, sx * 34 - 27, 255, 54, 275, 24)
        cr.clip()
        stripes(cr, sx * 34 - 30, 250, 60, 290)
        cr.restore()
        rrect(cr, sx * 34 - 27, 255, 54, 275, 24)
        paint(cr, None, INK, 4)
        ell(cr, sx * 36, 548, 27, 34)
        paint(cr, hexc("#d9d4cc"), INK, 4)
        ell(cr, sx * 36 + sx * 6, 570, 10, 8)
        paint(cr, hexc("#f0c8a0"), INK, 2.5)
    # туловище (контур объединения прямоугольника и живота)
    def torso():
        rrect(cr, -tw, 50, 2 * tw, 235, 46)
        if belly > 0:
            ell(cr, 0, 180, 64 + 52 * belly, 82 + 36 * belly)
    torso()
    stroke(cr, INK, 9)
    torso()
    setc(cr, PJ)
    cr.fill()
    cr.save()
    torso()
    cr.clip()
    stripes(cr, -tw - 60, 40, 2 * tw + 120, 260)
    cr.restore()
    # пуговицы
    for i in range(4):
        ell(cr, 0, 95 + i * 45 + belly * 10 * (i - 1.5), 6, 6)
        paint(cr, WHITE, INK, 2.5)
    # воротник
    cr.move_to(-36, 52)
    cr.line_to(0, 92)
    cr.line_to(36, 52)
    stroke(cr, INK, 4)
    # руки
    hands = ex.get("hands")
    for sx in (-1, 1):
        if hands == "rub":
            hx, hy = sx * 16 + 6 * math.sin(t * 16) * sx, 168
        else:
            hx, hy = sx * (tw + 14), 250
        cr.move_to(sx * (tw - 4), 80)
        cr.line_to(hx, hy - 12)
        stroke(cr, INK, 34)
        cr.move_to(sx * (tw - 4), 80)
        cr.line_to(hx, hy - 12)
        stroke(cr, PJ, 26)
        draw_hand(cr, hx, hy, 1.1, 0, SKIN_H)
    draw_husband_head(cr, f, ex, talk)


def draw_husband_head(cr, f, ex, talk):
    t = f.t
    shake = ex.get("shake", 0)
    cr.save()
    cr.translate(math.sin(t * 43) * 2.5 * shake, math.cos(t * 37) * 2 * shake)
    cheeks = ex.get("cheeks", 0)
    rx = 62 + 9 * cheeks
    # шея
    rrect(cr, -24, 40, 48, 26, 8)
    paint(cr, SKIN_H, INK, 3.5)
    # уши
    for sx in (-1, 1):
        ell(cr, sx * (rx - 2), 2, 14, 17)
        paint(cr, SKIN_H, INK, 3.5)
    ell(cr, 0, 0, rx, 64)
    paint(cr, SKIN_H, INK, 4.5)
    cr.save()
    ell(cr, 0, 0, rx - 2, 62)
    cr.clip()
    rd = ex.get("red", 0)
    if rd:
        setc(cr, hexc("#ff3b3b", rd * 0.5))
        cr.paint()
    # щетина
    for i in range(26):
        a = 0.15 * math.pi + i / 25 * 0.7 * math.pi
        r = 46 + 10 * hrand(i, 9)
        ell(cr, math.cos(a) * r, math.sin(a) * r, 1.6, 1.6)
        setc(cr, hexc("#8a6a5a", 0.8))
        cr.fill()
    cr.restore()
    # лысина и бока
    ell(cr, -16, -40, 16, 8, -0.4)
    setc(cr, alpha(WHITE, 0.55))
    cr.fill()
    for sx in (-1, 1):
        cr.save()
        cr.translate(sx * (rx - 6), -18)
        for k in range(3):
            ell(cr, 0, k * 10, 10, 8)
            paint(cr, hexc("#4a3022"), INK, 2.5)
        cr.restore()
    if cheeks:
        for sx in (-1, 1):
            ell(cr, sx * 46, 22, 16, 14)
            setc(cr, alpha(BLUSH, 0.4))
            cr.fill()
    if ex.get("bags"):
        for sx in (-1, 1):
            cr.new_path()
            cr.arc(sx * 24, 0, 12, 0.15 * math.pi, 0.85 * math.pi)
            stroke(cr, hexc("#9c6b74"), 3)
            cr.new_path()
            cr.arc(sx * 24, 5, 12, 0.2 * math.pi, 0.8 * math.pi)
            stroke(cr, hexc("#9c6b74"), 2)
    f_lid_color[0] = SKIN_H
    look = ex.get("look", (0.0, 0.0))
    for side in (-1, 1):
        draw_eye(cr, ex["eyes"], side * 24, -14, 1.0, look, t, side, seed=2.1)
        draw_brow(cr, side * 24, -40, 1.0, ex.get("brows", 0), side, ex.get("worry", 0), 6.5,
                  hexc("#3c2418"), ex.get("asym", 0))
    draw_mouth(cr, ex["mouth"], 0, 44, 1.0, talk, t)
    # нос-картошка
    ell(cr, 0, 12, 16, 14)
    paint(cr, hexc("#f29a86"), INK, 3.5)
    ell(cr, -5, 7, 4, 3)
    setc(cr, alpha(WHITE, 0.7))
    cr.fill()
    # усы
    for sx in (-1, 1):
        cr.move_to(0, 26)
        cr.curve_to(sx * 14, 20, sx * 30, 22, sx * 38, 36 + talk * 3)
        cr.curve_to(sx * 26, 34, sx * 12, 36, 0, 32)
        cr.close_path()
        paint(cr, hexc("#4a3022"), INK, 3)
    if ex.get("sweat"):
        draw_drop(cr, -60, -26 + (t * 18) % 18, 1.0)
    cr.restore()


def draw_husband_aim(cr, f, jig):
    """Поза «прицел»: на коленях, пятая точка к лицу жены (влево). Начало — центр ягодиц."""
    t = f.t
    belly = f.v["belly"]
    # руки на подушке
    for sy in (-1, 1):
        cr.move_to(150, sy * 60)
        cr.line_to(212, sy * 90)
        stroke(cr, INK, 32)
        cr.move_to(150, sy * 60)
        cr.line_to(212, sy * 90)
        stroke(cr, PJ, 24)
        draw_hand(cr, 222, sy * 92, 1.05, math.pi / 2, SKIN_H)
    # спина
    bw = 72 + 14 * max(0, belly) - 10 * max(0, -belly)
    ell(cr, 98, 0, 102, bw)
    setc(cr, PJ)
    cr.fill_preserve()
    cr.save()
    cr.clip()
    stripes(cr, -10, -bw - 10, 230, 2 * bw + 20, vertical=False)
    cr.restore()
    ell(cr, 98, 0, 102, bw)
    paint(cr, None, INK, 4.5)
    # затылок
    ell(cr, 205, 0, 54, 56)
    paint(cr, SKIN_H, INK, 4.5)
    for sy in (-1, 1):
        ell(cr, 196, sy * 54, 12, 15)
        paint(cr, SKIN_H, INK, 3.5)
    cr.new_path()
    cr.arc(205, 0, 44, -1.25, 1.25)
    stroke(cr, INK, 20)
    cr.new_path()
    cr.arc(205, 0, 44, -1.22, 1.22)
    stroke(cr, hexc("#4a3022"), 14)
    ell(cr, 192, -14, 14, 8, 0.4)
    setc(cr, alpha(WHITE, 0.5))
    cr.fill()
    # ягодицы
    j = jig
    for sy in (-1, 1):
        k = 1 + 0.07 * j * math.sin(t * 46 + sy)
        cx, cy = -14 - 6 * j * math.sin(t * 38), sy * (41 + 3 * j * math.sin(t * 52))
        ell(cr, cx, cy, 66 * k, 64 * k)
        paint(cr, PJ, INK, 5)
        cr.save()
        ell(cr, cx, cy, 64 * k, 62 * k)
        cr.clip()
        stripes(cr, -90, cy - 70, 160, 140, vertical=False)
        cr.restore()
        ell(cr, cx, cy, 66 * k, 64 * k)
        paint(cr, None, INK, 5)
        ell(cr, cx - 20, cy - sy * 20, 16, 9, -0.6 * sy)
        setc(cr, alpha(WHITE, 0.45))
        cr.fill()
    cr.move_to(-78, 0)
    cr.curve_to(-40, 3, 0, -3, 34, 0)
    stroke(cr, INK, 5)
    # резинка штанов
    rrect(cr, 30, -92, 18, 184, 8)
    paint(cr, PJ2, INK, 3.5)


def draw_husband(cr, f):
    ex = HUSB.get(f.d["h"], HUSB["sleep"])
    a = ease(f.v["h_aim"])
    cx, cy = husband_center(f.v["h_aim"])
    jig = f.jiggle
    # тень
    cr.save()
    ell(cr, cx + 10 + 10 * a, cy + 14 + 6 * a, 120 + 30 * a, 280 - 170 * a)
    setc(cr, hexc("#000000", 0.13))
    cr.fill()
    cr.restore()
    cr.save()
    cr.translate(cx, cy)
    breathe = 1 + 0.012 * math.sin(f.t * 1.5)
    if a < 0.5:
        sxs = max(0.04, 1 - 2 * a)
        cr.scale(sxs, breathe)
        cr.translate(-H_LIE_C[0], -H_LIE_C[1])
        draw_husband_lie(cr, f, ex)
    else:
        sxs = max(0.04, 2 * a - 1)
        cr.scale(1.0 + 0.04 * jig * math.sin(f.t * 30), sxs)
        cr.translate(-H_AIM_C[0], -H_AIM_C[1])
        draw_husband_aim(cr, f, jig)
    cr.restore()
    # пыль при развороте
    if 0.08 < a < 0.92:
        k = math.sin(math.pi * a)
        for i in range(9):
            ang = i / 9 * TAU + f.t * 3
            r = 120 + 40 * hrand(i, 4)
            ell(cr, cx + math.cos(ang) * r * 0.7, cy + math.sin(ang) * r, 26 * k, 22 * k)
            paint(cr, hexc("#f3f0f7", 0.85 * k), alpha(INK, k), 3)


# --------------------------------------------------------------------------- #
# Эффекты
# --------------------------------------------------------------------------- #
FART_KIND = {
    #          частиц  выпуск  полёт  жизнь  r0   r1   разброс
    "classic": (26, 0.7, 0.7, 4.6, 16, 46, 105),
    "big":     (40, 0.9, 0.6, 4.8, 20, 58, 140),
    "slow":    (34, 2.4, 2.6, 5.2, 14, 40, 85),
    "squeak":  (12, 0.3, 0.6, 4.6, 12, 34, 75),
    "long":    (38, 2.0, 0.8, 5.0, 16, 48, 120),
    "epic":    (70, 1.6, 1.0, 5.6, 20, 54, 150),
}


def gas_particles(f):
    """Все облачка газа на кадре: (x, y, r, a, pink)."""
    t = f.t
    out = []
    for ev in f.events_of("fart"):
        t0 = ev["t"]
        if t < t0 or t > t0 + 9:
            continue
        n, emit, travel, life, r0, r1, spread = FART_KIND[ev["kind"]]
        ox, oy = fart_origin(ev.get("origin", "butt"))
        heart = ev.get("heart")
        for i in range(n):
            te = t0 + emit * i / n
            age = t - te
            L = life * (0.75 + 0.5 * hrand(i, 7))
            if age < 0 or age > L:
                continue
            r_a = hrand(i, 1) * TAU
            r_d = (0.35 + 0.65 * hrand(i, 2)) * spread
            tx, ty = WHEAD[0] + math.cos(r_a) * r_d, WHEAD[1] + math.sin(r_a) * r_d * 0.8
            pink = False
            if heart and i % 2 == 0:
                u = (i / n) * TAU
                hx = 16 * math.sin(u) ** 3
                hy = -(13 * math.cos(u) - 5 * math.cos(2 * u) - 2 * math.cos(3 * u) - math.cos(4 * u))
                tx, ty = 300 + hx * 11, 330 + hy * 11
                pink = True
            if heart:
                pink = True
            tr = travel * (0.8 + 0.4 * hrand(i, 3))
            p = ease_out(age / tr)
            arc = (90 if ev.get("origin") == "hip" else 30) * math.sin(math.pi * clamp(age / tr))
            x = lerp(ox, tx, p) + 7 * wobble(age, i)
            y = lerp(oy, ty, p) - arc + 7 * wobble(age, i + 9)
            if p >= 1:
                y -= (age - tr) * 6
            r = lerp(r0, r1, ease_out(age / (tr * 1.6))) * (0.8 + 0.4 * hrand(i, 4))
            a = clamp(age / 0.12) * (1 - ease((age - L * 0.6) / (L * 0.4)))
            for inh in f.events_of("inhale"):
                ti, dur = inh["t"], inh["dur"]
                if t >= ti and te < ti:
                    k = ease((t - ti) / dur * (0.8 + 0.4 * hrand(i, 6)))
                    x, y = lerp(x, WNOSE[0], k * 0.97), lerp(y, WNOSE[1], k * 0.97)
                    r *= 1 - 0.85 * k
                    a *= 1 - 0.5 * k
            if a > 0.02 and r > 1:
                out.append((x, y, r, a, pink))
    return out


def draw_gas(cr, f):
    parts = gas_particles(f)
    if not parts:
        return
    for x, y, r, a, pink in parts:
        ell(cr, x, y, r + 3, r + 3)
        setc(cr, alpha(PINKGAS_D if pink else GAS_D, 0.75 * a))
        cr.fill()
    for x, y, r, a, pink in parts:
        ell(cr, x, y, r, r)
        setc(cr, alpha(PINKGAS if pink else GAS, 0.62 * a))
        cr.fill()
        ell(cr, x - r * 0.3, y - r * 0.3, r * 0.3, r * 0.22)
        setc(cr, alpha(WHITE, 0.25 * a))
        cr.fill()


def draw_stink(cr, f, x, y, amount, t):
    for i in range(3):
        cr.new_path()
        x0 = x - 40 + i * 40
        ph = t * 3 + i
        for k in range(16):
            yy = y - k * 4 - (t * 30 + i * 10) % 20
            xx = x0 + 7 * math.sin(k * 0.6 + ph)
            (cr.move_to if k == 0 else cr.line_to)(xx, yy)
        stroke(cr, alpha(GAS_D, 0.8 * amount), 4)


def draw_burst(cr, s, x, y, size, k, rot=-0.12, seed=0, col=YELLOW, txtc=RED):
    if k <= 0:
        return
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    cr.scale(k, k)
    w = max(text_w(cr, s, size) * 0.62 + 26, size * 1.2)
    cr.save()
    cr.scale(1.0, 0.62)
    star_path(cr, 0, 0, w, w * 0.78, 13, jitter=0.25, seed=seed)
    cr.restore()
    paint(cr, col, INK, 5)
    text(cr, s, 0, 0, size, txtc, INK, size * 0.18)
    cr.restore()


def draw_zzz(cr, x, y, t, scale=1.0, big=False):
    for i in range(3):
        ph = ((t * 0.45) + i / 3) % 1
        a = math.sin(math.pi * ph)
        sz = (20 + 18 * ph) * scale * (1.4 if big else 1)
        text(cr, "Z", x + ph * 60 * scale + 8 * math.sin(ph * 7), y - ph * 110 * scale, sz,
             alpha(hexc("#cfe3ff") if not big else hexc("#ffd36b"), a), alpha(INK, a))


def draw_fx(cr, f):
    t = f.t
    w = WIFE.get(f.d["w"], {})
    h = HUSB.get(f.d["h"], {})
    a = ease(f.v["h_aim"])
    # Z-z-z
    if w.get("zzz"):
        draw_zzz(cr, WHEAD[0] + 70, WHEAD[1] - 60, t, 1.0, big=w["zzz"] == 2)
    if h.get("zzz") and a < 0.2:
        draw_zzz(cr, HHEAD[0] + 60, HHEAD[1] - 60, t + 0.7, 1.1)
    # вонючие волны
    if w.get("stink"):
        draw_stink(cr, f, WHEAD[0], WHEAD[1] - 80, 1.0, t)
    # ноты (насвистывает)
    if h.get("notes") and a < 0.3:
        for i in range(3):
            ph = (t * 0.6 + i / 3) % 1
            al = math.sin(math.pi * ph)
            text(cr, "♪", HHEAD[0] + 50 + ph * 70, HHEAD[1] + 30 - ph * 120, 34,
                 alpha(YELLOW, al), alpha(INK, al), 5)
    # звёздочки вокруг головы
    if h.get("stars") and a < 0.3:
        for i in range(5):
            ang = t * 4 + i / 5 * TAU
            star_path(cr, HHEAD[0] + math.cos(ang) * 75, HHEAD[1] - 60 + math.sin(ang) * 22, 13, 6)
            paint(cr, YELLOW, INK, 3)
    # блёстки любви
    if w.get("sparkle"):
        for i in range(7):
            ph = (t * 0.8 + i / 7) % 1
            ang = i * 0.9
            k = math.sin(math.pi * ph)
            x = WHEAD[0] + math.cos(ang) * (110 + 20 * hrand(i))
            y = WHEAD[1] + math.sin(ang) * (100 + 20 * hrand(i, 2))
            star_path(cr, x, y, 12 * k, 3 * k, 4)
            paint(cr, hexc("#fff6a8", k), None, 0)

    # прищепка улетает
    for ev in f.events_of("pin_fly"):
        p = (t - ev["t"]) / 1.3
        if 0 <= p <= 1:
            x = WNOSE[0] - 260 * p
            y = WNOSE[1] - 10 - 420 * p + 520 * p * p
            draw_pin(cr, x, y, p * 14)
    # подушкой по голове
    for ev in f.events_of("pillow_hit"):
        p = (t - ev["t"]) / 0.42
        if 0 <= p <= 1:
            u = ease_out(p)
            x = (1 - u) ** 2 * 190 + 2 * (1 - u) * u * 250 + u * u * 470
            y = (1 - u) ** 2 * 560 + 2 * (1 - u) * u * 120 + u * u * 300
            cr.save()
            cr.translate(x, y)
            cr.rotate(-1.2 + 2.2 * u)
            rrect(cr, -80, -50, 160, 100, 36)
            paint(cr, hexc("#fbe9f2"), INK, 4)
            cr.restore()
        elif 1 < p < 6:
            q = ease_out((p - 1) / 1.5)
            fade = 1 - clamp((p - 4) / 2)
            cr.save()
            cr.translate(470 + 120 * q, 300 + 230 * q)
            cr.rotate(1.0 + 0.8 * q)
            rrect(cr, -80, -50, 160, 100, 36)
            paint(cr, hexc("#fbe9f2", fade), alpha(INK, fade), 4)
            cr.restore()
            k = back_out((p - 1) / 0.6) * (1 - clamp((p - 3.2) / 0.6))
            draw_burst(cr, "БАЦ!", 560, 230, 46, k, 0.15, seed=3, col=hexc("#ffffff"))
    # лампочка-идея
    for ev in f.events_of("bulb"):
        p = t - ev["t"]
        if 0 <= p <= 1.4:
            k = back_out(p / 0.3) * (1 - clamp((p - 1.1) / 0.3))
            cr.save()
            cr.translate(WHEAD[0] + 80, WHEAD[1] - 120)
            cr.scale(k, k)
            for i in range(8):
                ang = i / 8 * TAU
                cr.move_to(math.cos(ang) * 44, math.sin(ang) * 44)
                cr.line_to(math.cos(ang) * 60, math.sin(ang) * 60)
            stroke(cr, YELLOW, 5)
            ell(cr, 0, -4, 30, 32)
            paint(cr, hexc("#fff38a"), INK, 4)
            rrect(cr, -14, 24, 28, 18, 4)
            paint(cr, hexc("#b7bcc8"), INK, 3)
            cr.restore()
    # сердечки
    for ev in f.events_of("hearts"):
        n = ev.get("n", 6)
        for i in range(n):
            st = ev["t"] + 1.2 * i / n
            p = (t - st) / 2.6
            if 0 <= p <= 1:
                ang = hrand(i, 11) * TAU
                r0 = 40 + 60 * hrand(i, 12)
                x = WHEAD[0] + math.cos(ang) * r0 + 30 * math.sin(p * 6 + i)
                y = WHEAD[1] + math.sin(ang) * r0 * 0.5 - p * (240 + 160 * hrand(i, 13))
                s = (22 + 22 * hrand(i, 14)) * back_out(p / 0.15)
                al = 1 - ease((p - 0.7) / 0.3)
                heart_path(cr, x, y, s)
                paint(cr, alpha(hexc("#ff4f84") if i % 3 else hexc("#ff9cc0"), al), alpha(INK, al), 3)
    # надписи пуков
    for ev in f.events_of("fart"):
        p = t - ev["t"]
        if 0 <= p <= 1.9 and ev.get("text"):
            k = back_out(p / 0.28) * (1 - clamp((p - 1.55) / 0.35))
            ox, oy = fart_origin(ev.get("origin", "butt"))
            if ev.get("origin") == "hip":
                ox, oy = ox + 40, oy - 120
            else:
                ox, oy = ox + 40, oy - 175
            big = {"big": 1.25, "epic": 1.45, "squeak": 0.75, "slow": 0.85}.get(ev["kind"], 1.0)
            draw_burst(cr, ev["text"], ox, oy, 44 * big, k, -0.1, seed=int(ev["t"] * 10),
                       col=hexc("#ffb3dd") if ev.get("heart") else YELLOW)


# --------------------------------------------------------------------------- #
# Свет
# --------------------------------------------------------------------------- #
def night_light(cr, f):
    """Ночная тонировка (в экранных координатах)."""
    lamp = f.v["lamp"]
    cr.save()
    cr.set_operator(cairo.OPERATOR_MULTIPLY)
    setc(cr, mixc((0.72, 0.78, 1.0, 1.0), (0.98, 0.92, 0.85, 1.0), lamp * 0.8))
    cr.paint()
    cr.restore()


def lamp_glow(cr, f):
    lamp = f.v["lamp"]
    if lamp < 0.02:
        return
    g = cairo.RadialGradient(690, 225, 10, 690, 225, 520)
    g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.35 * lamp)
    g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
    cr.save()
    cr.set_operator(cairo.OPERATOR_SCREEN)
    cr.set_source(g)
    cr.rectangle(-300, -300, 1400, 1900)
    cr.fill()
    cr.restore()


def moonlight(cr):
    cr.save()
    cr.move_to(-100, 120)
    cr.line_to(260, 120)
    cr.line_to(820, 1500)
    cr.line_to(380, 1500)
    cr.close_path()
    setc(cr, hexc("#cfe0ff", 0.07))
    cr.fill()
    cr.restore()


def vignette(cr):
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.32, W / 2, H / 2, H * 0.78)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0.02, 0.0, 0.06, 0.55)
    cr.set_source(g)
    cr.paint()


# --------------------------------------------------------------------------- #
# Интерфейс
# --------------------------------------------------------------------------- #
METER_WORDS = [(0.12, "ЯРОСТЬ"), (0.22, "ОТВРАЩЕНИЕ"), (0.38, "ЛЮБОПЫТСТВО"), (0.55, "ПРИВЫКАНИЕ"),
               (0.75, "УДОВОЛЬСТВИЕ"), (0.95, "ЗАВИСИМОСТЬ"), (9.0, "ЛЮБОВЬ")]


def meter_word(v):
    for lim, w in METER_WORDS:
        if v < lim:
            return w
    return METER_WORDS[-1][1]


def meter_color(v):
    stops = [(0.0, hexc("#e8402a")), (0.35, hexc("#ff9a3c")), (0.6, hexc("#ffd84d")), (1.0, hexc("#ff4f9a"))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if v <= b:
            return mixc(ca, cb, (v - a) / (b - a))
    return stops[-1][1]


def draw_meter(cr, f, vis):
    if vis <= 0.01:
        return
    v = clamp(f.v["meter"])
    t = f.t
    cr.save()
    cr.push_group()
    rrect(cr, 40, 30, 640, 118, 30)
    paint(cr, hexc("#1d1428", 0.78), hexc("#ffffff", 0.25), 3)
    x0, x1, y = 128, 592, 74
    rrect(cr, x0, y - 15, x1 - x0, 30, 15)
    g = cairo.LinearGradient(x0, 0, x1, 0)
    for pos, c in [(0, "#e8402a"), (0.35, "#ff9a3c"), (0.6, "#ffd84d"), (1.0, "#ff4f9a")]:
        g.add_color_stop_rgba(pos, *hexc(c))
    cr.set_source(g)
    cr.fill_preserve()
    paint(cr, None, INK, 4)
    # иконки
    ell(cr, 88, y, 28, 28)
    paint(cr, hexc("#e8402a"), INK, 4)
    for sx in (-1, 1):
        cr.move_to(88 + sx * 16, y - 12)
        cr.line_to(88 + sx * 5, y - 6)
        stroke(cr, INK, 4)
        ell(cr, 88 + sx * 9, y + 1, 3.5, 3.5)
        setc(cr, INK)
        cr.fill()
    cr.new_path()
    cr.arc(88, y + 18, 10, 1.15 * math.pi, 1.85 * math.pi)
    stroke(cr, INK, 3.5)
    hb = 1 + 0.08 * math.sin(t * 6) * v
    heart_path(cr, 632, y + 2, 58 * hb)
    paint(cr, hexc("#ff3d6e"), INK, 4)
    # бегунок-лицо
    mx = x0 + (x1 - x0) * v
    ell(cr, mx, y, 22, 22)
    paint(cr, meter_color(v), INK, 4)
    if v < 0.3:
        for sx in (-1, 1):
            cr.move_to(mx + sx * 12, y - 9)
            cr.line_to(mx + sx * 4, y - 4)
            stroke(cr, INK, 3)
        cr.new_path()
        cr.arc(mx, y + 12, 7, 1.2 * math.pi, 1.8 * math.pi)
        stroke(cr, INK, 3)
    elif v < 0.6:
        for sx in (-1, 1):
            ell(cr, mx + sx * 7, y - 3, 2.8, 2.8)
            setc(cr, INK)
            cr.fill()
        cr.move_to(mx - 7, y + 8)
        cr.line_to(mx + 7, y + 8)
        stroke(cr, INK, 3)
    elif v < 0.9:
        for sx in (-1, 1):
            cr.new_path()
            cr.arc(mx + sx * 7, y - 1, 4, 1.15 * math.pi, 1.85 * math.pi)
            stroke(cr, INK, 2.6)
        cr.new_path()
        cr.arc(mx, y + 3, 8, 0.2 * math.pi, 0.8 * math.pi)
        stroke(cr, INK, 3)
    else:
        for sx in (-1, 1):
            heart_path(cr, mx + sx * 8, y - 2, 11)
            setc(cr, hexc("#ff2d5f"))
            cr.fill()
        cr.new_path()
        cr.arc(mx, y + 4, 8, 0.15 * math.pi, 0.85 * math.pi)
        stroke(cr, INK, 3)
    word = meter_word(v)
    text(cr, word, 360, 122, 25, meter_color(v), INK, 5)
    cr.pop_group_to_source()
    cr.paint_with_alpha(vis)
    cr.restore()


def draw_title(cr, f, ev):
    p = f.t - ev["t"]
    dur = ev.get("dur", 4.5)
    if p < 0 or p > dur:
        return
    out = 1 - clamp((p - dur + 0.45) / 0.45)
    cr.save()
    rrect(cr, 30, 190, 660, 400, 36)
    setc(cr, hexc("#140d1c", 0.72 * out * ease(p / 0.3)))
    cr.fill()
    lines = [("ЧТО ЕСЛИ…", 62, YELLOW), ("ПЕРДЕТЬ ЖЕНЕ", 70, WHITE), ("В ЛИЦО", 82, WHITE),
             ("КАЖДУЮ НОЧЬ?", 64, hexc("#a6e04a"))]
    for i, (s, size, c) in enumerate(lines):
        k = back_out((p - 0.12 * i) / 0.35) * out
        if k <= 0:
            continue
        cr.save()
        y = 255 + i * 92
        cr.translate(360, y)
        cr.scale(k, k)
        cr.rotate(-0.03 if i % 2 else 0.03)
        text(cr, s, 0, 0, size, c, INK, size * 0.2)
        cr.restore()
    cr.restore()


def draw_card(cr, f, ev):
    p = f.t - ev["t"]
    if p < 0 or p > 2.2:
        return
    k = back_out((p - 0.05) / 0.4) * (1 - clamp((p - 1.6) / 0.45))
    if k <= 0:
        return
    cr.save()
    cr.translate(360, 610)
    cr.scale(k, k)
    # месяц
    cr.new_path()
    cr.arc(0, -120, 52, 0, TAU)
    cr.new_sub_path()
    cr.arc_negative(22, -138, 46, TAU, 0)
    cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    paint(cr, hexc("#ffe98a"), INK, 4)
    cr.set_fill_rule(cairo.FILL_RULE_WINDING)
    for i, (sx, sy) in enumerate([(-120, -150), (110, -90), (-90, -60), (140, -170)]):
        star_path(cr, sx, sy, 12 + 4 * math.sin(f.t * 5 + i), 5, 4)
        paint(cr, hexc("#fff6c0"), None, 0)
    text(cr, ev["text"], 0, 20, 118, hexc("#ffffff"), INK, 20)
    cr.restore()


def draw_end(cr, f, ev):
    p = f.t - ev["t"]
    if p < 0:
        return
    k = back_out(p / 0.4)
    cr.save()
    rrect(cr, 40, 200, 640, 220, 34)
    setc(cr, hexc("#140d1c", 0.75 * clamp(p / 0.3)))
    cr.fill()
    cr.translate(360, 270)
    cr.scale(k, k)
    text(cr, "А ВЫ БЫ ТАК СМОГЛИ?", 0, 0, 48, YELLOW, INK, 9)
    text(cr, "Пишите в комментариях", 0, 70, 36, WHITE, INK, 7)
    by = 118 + 8 * math.sin(f.t * 6)
    cr.move_to(-16, by)
    cr.line_to(16, by)
    cr.line_to(0, by + 18)
    cr.close_path()
    paint(cr, WHITE, INK, 3)
    cr.restore()


ROLE_COLOR = {"W": hexc("#ffb6d3"), "H": hexc("#a9d6ff"), "N": hexc("#ffffff")}


def draw_subtitle(cr, f):
    sub = f.sub
    if not sub:
        return
    role, words, active, k = sub
    size = 46
    maxw = 640
    lines, cur, cw = [], [], 0.0
    sp = text_w(cr, " ", size)
    for i, wd in enumerate(words):
        ww = text_w(cr, wd, size)
        if cur and cw + sp + ww > maxw:
            lines.append(cur)
            cur, cw = [], 0.0
        cur.append((i, wd, ww))
        cw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    lines = lines[-3:]
    y0 = 1150 - (len(lines) - 1) * 58 / 2
    base = ROLE_COLOR.get(role, WHITE)
    cr.save()
    cr.push_group()
    for li, line in enumerate(lines):
        tot = sum(w for _, _, w in line) + sp * (len(line) - 1)
        x = 360 - tot / 2
        for i, wd, ww in line:
            col = YELLOW if i == active else base
            text(cr, wd, x, y0 + li * 58, size, col, INK, 9, anchor="l")
            x += ww + sp
    cr.pop_group_to_source()
    cr.paint_with_alpha(k)
    cr.restore()


# --------------------------------------------------------------------------- #
# Кадр целиком
# --------------------------------------------------------------------------- #
def draw_frame(cr, f):
    cx, cy, zoom = f.v["cx"], f.v["cy"], f.v["zoom"]
    shx, shy = f.shake
    cr.save()
    cr.rectangle(0, 0, W, H)
    cr.clip()
    cr.save()
    cr.translate(W / 2 + shx, H / 2 + shy)
    cr.scale(zoom, zoom)
    cr.translate(-cx, -cy)
    draw_room(cr, f)
    draw_wife(cr, f, "back")
    draw_blanket(cr, f)
    draw_wife(cr, f, "front")
    if f.v["wall"] > 0.5:
        draw_wall(cr)
    draw_husband(cr, f)
    draw_gas(cr, f)
    draw_fx(cr, f)
    moonlight(cr)
    cr.restore()

    night_light(cr, f)
    cr.save()
    cr.translate(W / 2 + shx, H / 2 + shy)
    cr.scale(zoom, zoom)
    cr.translate(-cx, -cy)
    lamp_glow(cr, f)
    cr.restore()
    vignette(cr)

    title_vis = 1.0
    for ev in f.events_of("title"):
        p = f.t - ev["t"]
        if p < ev.get("dur", 4.5) + 0.5:
            title_vis = clamp((p - ev.get("dur", 4.5)) / 0.5)
        draw_title(cr, f, ev)
    draw_meter(cr, f, title_vis)
    for ev in f.events_of("end"):
        draw_end(cr, f, ev)
    draw_subtitle(cr, f)
    if f.black > 0:
        setc(cr, hexc("#07040b", f.black))
        cr.paint()
    for ev in f.events_of("card"):
        draw_card(cr, f, ev)
    cr.restore()
