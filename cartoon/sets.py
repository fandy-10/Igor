"""
Декорации (вид сбоку): спальня с двумя отдельными кроватями и кухня.
Пол — y=1000. Кровать жены слева (изголовье у x≈20), кровать мужа справа (изголовье у x≈1600).
"""
from __future__ import annotations

import math

import cairo

from gfx import *  # noqa: F401,F403

FLOOR = 1000


def smooth(cr, pts, closed=False):
    """Плавная кривая через точки (Catmull-Rom -> Безье)."""
    n = len(pts)
    cr.move_to(*pts[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        cr.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        cr.close_path()


def wood_planks(cr, y0, y1, x0=-500, x1=2200, c1="#6b4a3e", c2="#5a3d33"):
    setc(cr, hexc(c1))
    cr.rectangle(x0, y0, x1 - x0, y1 - y0)
    cr.fill()
    setc(cr, hexc(c2))
    cr.set_line_width(3)
    y, k = y0, 0
    while y < y1:
        h = 26 + k * 6
        cr.move_to(x0, y)
        cr.line_to(x1, y)
        cr.stroke()
        off = (k * 173) % 260
        x = x0 + off
        while x < x1:
            cr.move_to(x, y)
            cr.line_to(x, y + h)
            cr.stroke()
            x += 260
        y += h
        k += 1


def window(cr, x, y, w, h, t, curtains=True):
    rrect(cr, x - 14, y - 14, w + 28, h + 28, 10)
    paint(cr, hexc("#d9cbb8"), INK, 5)
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgba(0, *hexc("#0d1238"))
    g.add_color_stop_rgba(1, *hexc("#2b2f6e"))
    cr.rectangle(x, y, w, h)
    cr.set_source(g)
    cr.fill()
    cr.save()
    cr.rectangle(x, y, w, h)
    cr.clip()
    for i in range(18):
        sx, sy = x + w * hrand(i, 21), y + h * 0.8 * hrand(i, 22)
        tw = 0.5 + 0.5 * math.sin(t * 3 + i)
        star_path(cr, sx, sy, 3.5 + 2 * tw, 1.4, 4)
        setc(cr, hexc("#fff8d0", 0.5 + 0.5 * tw))
        cr.fill()
    mx, my = x + w * 0.7, y + h * 0.3
    g = cairo.RadialGradient(mx, my, 10, mx, my, 120)
    g.add_color_stop_rgba(0, 1, 0.97, 0.8, 0.45)
    g.add_color_stop_rgba(1, 1, 0.97, 0.8, 0)
    cr.set_source(g)
    cr.paint()
    ell(cr, mx, my, 40, 40)
    setc(cr, hexc("#fff3c4"))
    cr.fill()
    for cx, cy, r in ((mx - 12, my - 8, 8), (mx + 10, my + 12, 6), (mx + 14, my - 14, 4)):
        ell(cr, cx, cy, r, r)
        setc(cr, hexc("#e8d9a0"))
        cr.fill()
    # силуэт крыш
    setc(cr, hexc("#090b22"))
    cr.move_to(x, y + h)
    for i, (dx, hh) in enumerate([(0, 60), (40, 90), (80, 70), (130, 110), (170, 80), (220, 100), (260, 70), (300, 95)]):
        cr.line_to(x + dx * w / 300, y + h - hh)
        cr.line_to(x + min(w, (dx + 40) * w / 300), y + h - hh)
    cr.line_to(x + w, y + h)
    cr.close_path()
    cr.fill()
    for i in range(6):
        ell(cr, x + w * (0.1 + 0.15 * i), y + h - 40 - 20 * hrand(i, 3), 4, 6)
        setc(cr, hexc("#ffd36b", 0.7 * (0.5 + 0.5 * math.sin(t * 0.7 + i * 2))))
        cr.fill()
    cr.restore()
    cr.move_to(x + w / 2, y)
    cr.line_to(x + w / 2, y + h)
    cr.move_to(x, y + h / 2)
    cr.line_to(x + w, y + h / 2)
    stroke(cr, hexc("#d9cbb8"), 9)
    rrect(cr, x - 24, y + h + 8, w + 48, 18, 6)
    paint(cr, hexc("#e8dccb"), INK, 4)
    if curtains:
        sway = 4 * math.sin(t * 0.8)
        for side in (-1, 1):
            cx = x - 30 if side < 0 else x + w + 30
            cr.move_to(cx - 45, y - 40)
            cr.line_to(cx + 45, y - 40)
            cr.curve_to(cx + 30 + sway, y + h * 0.5, cx + 50, y + h * 0.8, cx + 40 + sway, y + h + 60)
            cr.line_to(cx - 40, y + h + 60)
            cr.curve_to(cx - 50, y + h * 0.7, cx - 30, y + h * 0.4, cx - 45, y - 40)
            cr.close_path()
            paint(cr, hexc("#c95b86"), INK, 4)
            for k in (-20, 0, 20):
                cr.move_to(cx + k, y - 30)
                cr.curve_to(cx + k + sway, y + h * 0.4, cx + k, y + h * 0.7, cx + k + sway, y + h + 50)
            stroke(cr, hexc("#a8436c"), 4)
        rrect(cr, x - 90, y - 54, w + 180, 16, 8)
        paint(cr, hexc("#8a6a4a"), INK, 3)


def frame_pic(cr, x, y, w, h, kind):
    rrect(cr, x - 10, y - 10, w + 20, h + 20, 6)
    paint(cr, hexc("#c8963e"), INK, 4)
    cr.rectangle(x, y, w, h)
    paint(cr, hexc("#f3e9d2"), INK, 2)
    if kind == "wedding":
        heart_path(cr, x + w / 2, y + h * 0.42, w * 0.55)
        setc(cr, hexc("#ffb3c8"))
        cr.fill()
        for dx, c in ((-16, "#4f7bd0"), (16, "#ffffff")):
            ell(cr, x + w / 2 + dx, y + h * 0.42, 8, 8)
            paint(cr, SKIN_W, INK, 2)
            cr.move_to(x + w / 2 + dx, y + h * 0.5)
            cr.line_to(x + w / 2 + dx - 12, y + h * 0.85)
            cr.line_to(x + w / 2 + dx + 12, y + h * 0.85)
            cr.close_path()
            paint(cr, hexc(c), INK, 2)
    else:
        ell(cr, x + w / 2, y + h / 2, w * 0.32, h * 0.2)
        paint(cr, hexc("#7fb2d8"), INK, 2.5)
        cr.move_to(x + w / 2 + w * 0.3, y + h / 2)
        cr.line_to(x + w / 2 + w * 0.44, y + h / 2 - 12)
        cr.line_to(x + w / 2 + w * 0.44, y + h / 2 + 12)
        cr.close_path()
        paint(cr, hexc("#7fb2d8"), INK, 2.5)
        ell(cr, x + w / 2 - w * 0.16, y + h / 2 - 3, 3, 3)
        setc(cr, INK)
        cr.fill()


def digital_clock(cr, x, y, txt, s=1.0):
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    rrect(cr, -50, -32, 100, 64, 16)
    paint(cr, hexc("#d23c3c"), INK, 4)
    rrect(cr, -40, -22, 80, 44, 8)
    paint(cr, hexc("#1b1420"), None, 0)
    text(cr, txt, 0, 0, 25, hexc("#6dff8a"), None)
    for sx in (-30, 30):
        rrect(cr, sx - 8, 30, 16, 8, 3)
        paint(cr, hexc("#a42c2c"), INK, 2)
    cr.restore()


# --------------------------------------------------------------------------- #
# Спальня
# --------------------------------------------------------------------------- #
def bedroom_back(cr, f):
    t = f.t
    setc(cr, hexc("#5d4a7e"))
    cr.rectangle(-500, -800, 2700, 1800)
    cr.fill()
    setc(cr, hexc("#54426f"))
    for i in range(-10, 60):
        cr.rectangle(i * 48, -800, 22, 1800)
    cr.fill()
    for i in range(-10, 60):
        for j in range(-16, 22):
            if (i + j) % 2 == 0:
                star_path(cr, i * 48 + 11, j * 48 + 24, 5, 2, 4)
    setc(cr, hexc("#6d5a8e"))
    cr.fill()
    wood_planks(cr, FLOOR, 2700)
    setc(cr, hexc("#3a2a36"))
    cr.rectangle(-500, FLOOR - 16, 2700, 18)
    cr.fill()
    ell(cr, 760, 1060, 560, 46)
    paint(cr, hexc("#3f6f73"), INK, 4)
    ell(cr, 760, 1060, 500, 34)
    paint(cr, None, hexc("#5f9a9c"), 5)
    window(cr, 560, 250, 260, 300, t)
    frame_pic(cr, 210, 380, 130, 100, "wedding")
    frame_pic(cr, 1250, 380, 140, 90, "fish")
    # полка с кубком
    rrect(cr, 1080, 520, 170, 16, 5)
    paint(cr, WOOD, INK, 3)
    cr.move_to(1130, 520)
    cr.line_to(1120, 470)
    cr.line_to(1160, 470)
    cr.line_to(1150, 520)
    cr.close_path()
    paint(cr, hexc("#f2c94c"), INK, 3)
    rrect(cr, 1190, 480, 36, 40, 4)
    paint(cr, hexc("#5c9e5a"), INK, 3)
    # луч луны
    cr.move_to(570, 560)
    cr.line_to(810, 560)
    cr.line_to(1080, 1200)
    cr.line_to(700, 1200)
    cr.close_path()
    setc(cr, hexc("#cfe0ff", 0.07))
    cr.fill()


def nightstand(cr, f):
    rrect(cr, 800, 870, 160, 130, 10)
    paint(cr, WOOD, INK, 4)
    for y in (890, 940):
        rrect(cr, 812, y, 136, 40, 6)
        paint(cr, hexc("#9a6a4c"), INK, 3)
        ell(cr, 880, y + 20, 6, 6)
        paint(cr, hexc("#e2c07a"), INK, 2)
    # ночник
    lamp = f.v["lamp"]
    rrect(cr, 830, 830, 22, 40, 6)
    paint(cr, hexc("#b8a27a"), INK, 3)
    cr.move_to(806, 832)
    cr.line_to(876, 832)
    cr.line_to(862, 772)
    cr.line_to(820, 772)
    cr.close_path()
    paint(cr, mixc(hexc("#d8c9a3"), hexc("#fff3b0"), lamp), INK, 4)
    digital_clock(cr, 915, 840, f.clock, 0.6)
    ell(cr, 948, 860, 9, 9)
    paint(cr, hexc("#bfe6ff", 0.7), INK, 2.5)


def wife_bed_back(cr, f):
    rrect(cr, 18, 560, 80, 440, 30)
    paint(cr, WOOD2, INK, 5)
    heart_path(cr, 58, 640, 46)
    paint(cr, hexc("#a87552"), INK, 3)
    for x in (110, 740):
        rrect(cr, x - 10, 900, 22, 100, 6)
        paint(cr, WOOD2, INK, 4)
    rrect(cr, 85, 832, 680, 58, 18)
    paint(cr, SHEET, INK, 4)
    rrect(cr, 80, 884, 690, 34, 10)
    paint(cr, WOOD, INK, 4)
    rrect(cr, 742, 720, 46, 280, 16)
    paint(cr, WOOD2, INK, 5)
    ell(cr, 185, 818, 108, 38)
    paint(cr, PILLOW, INK, 4)
    cr.move_to(110, 812)
    cr.curve_to(150, 800, 220, 806, 268, 800)
    stroke(cr, hexc("#d5d9ea"), 4)
    # мокрое пятно от слюны
    wet = f.v.get("wet", 0.0)
    if wet > 0.02:
        ell(cr, 238, 834, 22 * wet + 6, 7 * wet + 2)
        setc(cr, hexc("#a9c9ea", 0.7))
        cr.fill()


def wife_blanket(cr, s):
    x0 = lerp(232, 398, s)
    top = [(x0, 832), (x0 + 6, 800 - 6 * (1 - s)), (x0 + 50, 784 + 18 * s), (440, 790), (530, 786),
           (612, 778), (700, 790), (768, 806)]
    cr.new_path()
    smooth(cr, top)
    cr.line_to(782, 904)
    cr.curve_to(600, 918, 300, 898, x0 - 12, 912)
    cr.line_to(x0 - 6, 840)
    cr.close_path()
    path = cr.copy_path()
    setc(cr, BLANKET)
    cr.fill()
    cr.save()
    cr.append_path(path)
    cr.clip()
    setc(cr, alpha(WHITE, 0.13))
    cr.set_line_width(3)
    for i in range(-10, 20):
        cr.move_to(i * 60, 700)
        cr.line_to(i * 60 + 300, 1000)
        cr.move_to(i * 60, 700)
        cr.line_to(i * 60 - 300, 1000)
    cr.stroke()
    for i in range(14):
        ell(cr, x0 + 40 + i * 32, 860 + 20 * hrand(i, 4), 4, 4)
        setc(cr, alpha(hexc("#ffe680"), 0.6))
        cr.fill()
    cr.restore()
    cr.append_path(path)
    paint(cr, None, INK, 5)
    # отворот простыни
    cr.new_path()
    smooth(cr, top[:3])
    cr.line_to(x0 + 50, 836)
    cr.line_to(x0, 836)
    cr.close_path()
    paint(cr, SHEET, INK, 3.5)


def husband_bed_back(cr, f):
    rrect(cr, 1552, 600, 80, 400, 30)
    paint(cr, WOOD2, INK, 5)
    for x in (1040, 1540):
        rrect(cr, x - 10, 900, 22, 100, 6)
        paint(cr, WOOD2, INK, 4)
    rrect(cr, 1020, 846, 545, 56, 18)
    paint(cr, hexc("#dfe6f2"), INK, 4)
    rrect(cr, 1015, 896, 555, 30, 10)
    paint(cr, WOOD, INK, 4)
    rrect(cr, 988, 760, 44, 240, 16)
    paint(cr, WOOD2, INK, 5)
    ell(cr, 1492, 830, 98, 34)
    paint(cr, PILLOW, INK, 4)


def husband_blanket(cr, cover):
    """cover=1: муж под одеялом, 0: одеяло скомкано на кровати."""
    c = clamp(cover)
    top = [(1030, 846), (1050, 822 - 10 * c), (1150, 812 - 14 * c), (1260, 806 - 30 * c), (1340, 812 - 26 * c),
           (1395, 830 - 20 * c), (1410, 846)]
    if c < 0.5:
        top = [(1040, 846), (1060, 824), (1110, 820), (1150, 806), (1190, 822), (1240, 816), (1300, 836),
               (1330, 846)]
    cr.new_path()
    smooth(cr, top)
    cr.line_to(top[-1][0] + 10, 912)
    cr.line_to(top[0][0] - 8, 912)
    cr.close_path()
    path = cr.copy_path()
    setc(cr, hexc("#3f7f5f"))
    cr.fill()
    cr.save()
    cr.append_path(path)
    cr.clip()
    for i in range(-5, 30):
        cr.rectangle(980 + i * 40, 700, 20, 300)
    setc(cr, alpha(hexc("#4f9a72"), 1))
    cr.fill()
    cr.restore()
    cr.append_path(path)
    paint(cr, None, INK, 5)


# --------------------------------------------------------------------------- #
# Кухня
# --------------------------------------------------------------------------- #
def kitchen_back(cr, f):
    t = f.t
    setc(cr, hexc("#41606e"))
    cr.rectangle(-500, -800, 2700, 1800)
    cr.fill()
    # плитка-фартук
    for i in range(-6, 50):
        for j in range(0, 5):
            c = "#d9e6e8" if (i + j) % 2 else "#a9c3c8"
            cr.rectangle(i * 40, 600 + j * 40, 40, 40)
            setc(cr, hexc(c))
            cr.fill()
    # пол-шахматка
    for i in range(-14, 60):
        for j in range(0, 20):
            c = "#e9e2d0" if (i + j) % 2 else "#4c4a5c"
            cr.rectangle(i * 60 - 400, FLOOR + j * 60, 60, 60)
            setc(cr, hexc(c))
            cr.fill()
    setc(cr, hexc("#2b2a36"))
    cr.rectangle(-500, FLOOR - 14, 2700, 16)
    cr.fill()
    window(cr, 40, 250, 230, 260, t, curtains=False)
    # верхние шкафы
    for x in (620, 760, 900):
        rrect(cr, x, 230, 130, 190, 10)
        paint(cr, hexc("#e8c77a"), INK, 4)
        ell(cr, x + 65, 400, 6, 6)
        paint(cr, hexc("#8a6a4a"), INK, 2)
    # плита и стол-тумба
    rrect(cr, 640, 780, 380, 220, 8)
    paint(cr, hexc("#e8c77a"), INK, 4)
    rrect(cr, 640, 770, 380, 22, 6)
    paint(cr, hexc("#cfd6dd"), INK, 4)
    for x in (700, 830, 960):
        rrect(cr, x - 50, 820, 100, 150, 8)
        paint(cr, hexc("#f0d48f"), INK, 3)
    # большая кастрюля фасоли с паром
    rrect(cr, 720, 690, 120, 84, 14)
    paint(cr, hexc("#c0392b"), INK, 4)
    ell(cr, 780, 692, 60, 12)
    paint(cr, hexc("#9b4524"), INK, 3)
    for i in range(3):
        ph = (t * 0.5 + i / 3) % 1
        x = 760 + i * 20 + 10 * math.sin(ph * 6 + i)
        cr.move_to(x, 680 - ph * 90)
        cr.curve_to(x + 12, 660 - ph * 90, x - 12, 640 - ph * 90, x, 620 - ph * 90)
        stroke(cr, alpha(WHITE, 0.6 * math.sin(math.pi * ph)), 5)
    # холодильник
    rrect(cr, 1040, 380, 160, 620, 18)
    paint(cr, hexc("#e9eef2"), INK, 5)
    cr.move_to(1040, 620)
    cr.line_to(1200, 620)
    stroke(cr, INK, 4)
    for y in (500, 720):
        rrect(cr, 1170, y, 10, 70, 4)
        paint(cr, hexc("#b8c2cc"), INK, 2)
    heart_path(cr, 1100, 470, 30)
    paint(cr, hexc("#ff6f91"), INK, 2)
    # лампа
    cr.move_to(470, -800)
    cr.line_to(470, 200)
    stroke(cr, INK, 4)
    cr.move_to(420, 250)
    cr.line_to(520, 250)
    cr.line_to(495, 200)
    cr.line_to(445, 200)
    cr.close_path()
    paint(cr, hexc("#f6d36b"), INK, 4)
    ell(cr, 470, 256, 16, 10)
    setc(cr, hexc("#fffbe0"))
    cr.fill()


def kitchen_table(cr, f):
    # стул мужа
    rrect(cr, 610, 640, 18, 230, 8)
    paint(cr, WOOD, INK, 4)
    rrect(cr, 500, 852, 130, 18, 6)
    paint(cr, WOOD, INK, 4)
    for x in (512, 612):
        rrect(cr, x - 6, 866, 14, 134, 4)
        paint(cr, WOOD2, INK, 3)
    # стопка тарелок на тумбе
    for i in range(3):
        ell(cr, 920, 762 - i * 12, 48, 9)
        paint(cr, WHITE, INK, 3)


def kitchen_light(cr, f):
    g = cairo.RadialGradient(470, 260, 10, 470, 260, 700)
    g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.35)
    g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
    cr.save()
    cr.set_operator(cairo.OPERATOR_SCREEN)
    cr.set_source(g)
    cr.rectangle(-500, -800, 2700, 2700)
    cr.fill()
    cr.restore()
