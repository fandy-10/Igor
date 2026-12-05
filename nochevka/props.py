"""Реквизит и декорации: куча, мухи, детская комната ночью, кровать, телефон, коридор."""
from __future__ import annotations

import math

import cairo

from face import stink_lines
from gfx import *  # noqa: F401,F403


# --------------------------------------------------------------------------- #
# Куча
# --------------------------------------------------------------------------- #
def poo(cr, x, y, s, t, eaten=0.0, bite=0.0, stink=1.0, seed=0, shine=True, flies_n=2):
    """Классическая «мягкая» куча-завиток. eaten 0..1 — сколько съедено, bite — след укуса на макушке."""
    if eaten >= 0.999:
        return
    k = 1 - eaten
    lw = 5.2 / max(0.7, s) ** 0.35
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    # лужица-пятно на простыне
    wellipse(cr, 0, 8, 150, 34, seed=seed + 1, amp=2.0, n=22)
    fill(cr, alpha(POO_D, 0.35))
    tiers = [(0, 0, 118, 46), (0, -48, 92, 40), (6, -90, 66, 34), (14, -124, 40, 26)]
    nt = max(1, math.ceil(len(tiers) * k))
    for i, (tx, ty, rx, ry) in enumerate(tiers[:nt]):
        last = i == nt - 1
        f = 1.0 if not last else clamp((k * len(tiers)) - i, 0.35, 1.0)
        cr.save()
        if bite > 0 and last:
            # укус: «выкусываем» круги из верхнего яруса
            cr.new_path()
            cr.rectangle(-300, -400, 600, 600)
            for j in range(3):
                ell(cr, tx + rx * 0.55 + j * 14 - 14, ty - ry * 0.7 + j * 9, 18 * bite, 16 * bite)
            cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            cr.clip()
            cr.set_fill_rule(cairo.FILL_RULE_WINDING)
        erx, ery = rx * (0.75 + 0.25 * f), ry * f
        wellipse(cr, tx, ty, erx, ery, seed=seed + 10 + i, amp=1.4, n=20)
        paint(cr, POO, INK, lw)
        # тень снизу и блик сверху (внутри яруса)
        cr.save()
        ell(cr, tx, ty, erx - lw * 0.5, ery - lw * 0.5)
        cr.clip()
        ell(cr, tx, ty + ery * 0.55, erx * 0.95, ery * 0.6)
        fill(cr, alpha(POO_D, 0.55))
        if shine:
            cr.new_path()
            cr.save()
            cr.translate(tx - erx * 0.15, ty - ery * 0.05)
            cr.scale(erx * 0.6, ery * 0.6)
            cr.arc(0, 0, 1, 1.12 * math.pi, 1.5 * math.pi)
            cr.restore()
            stroke(cr, alpha(POO_L, 0.95), lw * 1.1)
        cr.restore()
        cr.restore()
    if nt == len(tiers) and bite <= 0:   # хвостик-завиток
        cr.new_path()
        cr.move_to(4, -142)
        cr.curve_to(10, -170, 40, -168, 30, -150)
        paint(cr, None, INK, lw)
        wpoly(cr, [(0, -140), (14, -168), (36, -166), (28, -146)], seed=seed + 30, amp=0.6)
        paint(cr, POO, INK, lw)
    if stink > 0:
        stink_lines(cr, 0, -150, t, stink * k, n=3, spread=70, height=120, lw=6)
    cr.restore()
    flies(cr, x, y - 120 * s, s, t, n=flies_n, seed=seed, k=k)


def chunk(cr, x, y, s, t, bite=0.0, seed=0, rot=0.0):
    """Кусок в руке."""
    lw = 5.0 / max(0.7, s) ** 0.35
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    cr.scale(s, s)
    if bite > 0:
        cr.new_path()
        cr.rectangle(-200, -200, 400, 400)
        for j in range(3):
            ell(cr, 30 + j * 4, -26 + j * 22, 17 * bite, 15 * bite)
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        cr.clip()
        cr.set_fill_rule(cairo.FILL_RULE_WINDING)
    wpoly(cr, [(-40, 10), (-30, -24), (-6, -40), (22, -34), (40, -10), (34, 22), (6, 34), (-24, 30)], seed=seed,
          amp=1.2)
    paint(cr, POO, INK, lw)
    cr.new_path()
    cr.arc(-8, -8, 22, 1.1 * math.pi, 1.5 * math.pi)
    stroke(cr, POO_L, lw)
    cr.restore()
    stink_lines(cr, x, y - 40 * s, t, 0.8, n=2, spread=30, height=60, lw=4)


def flies(cr, x, y, s, t, n=2, seed=0, k=1.0):
    for i in range(n):
        a = t * (3.1 + i * 0.7) + i * 2.4 + seed
        fx = x + math.cos(a) * 110 * s * (0.6 + 0.4 * math.sin(a * 0.7))
        fy = y + math.sin(a * 1.3) * 50 * s - 30 * s
        ws = math.sin(t * 60 + i) * 0.5 + 0.5
        for sd in (-1, 1):
            ell(cr, fx + sd * 6 * s, fy - 6 * s, 6 * s, (3 + 3 * ws) * s, sd * 0.5)
            paint(cr, hexc("#e8f4ff", 0.75 * k), alpha(INK, k), 1.5)
        ell(cr, fx, fy, 5 * s, 4 * s)
        fill(cr, alpha(INK, k))


def crumbs(cr, x, y, t, t0, n=10, seed=0, s=1.0):
    """Брызги-крошки, разлетаются от точки (x, y) начиная с t0."""
    p = t - t0
    if p < 0 or p > 0.9:
        return
    for i in range(n):
        a = -math.pi / 2 + (hrand(seed + i) - 0.5) * 2.6
        v = 260 + 200 * hrand(seed + i, 1)
        px = x + math.cos(a) * v * p * s
        py = y + math.sin(a) * v * p * s + 500 * p * p * s
        ell(cr, px, py, 6 * s, 5 * s)
        paint(cr, alpha(POO, 1 - p), alpha(INK, 1 - p), 2)


# --------------------------------------------------------------------------- #
# Комната
# --------------------------------------------------------------------------- #
def room_bg(cr, t, lamp=1.0, dark=0.0):
    """Стена с окном, луной, плакатом, тумбочкой с ночником."""
    setc(cr, WALL)
    cr.paint()
    # обои: вертикальные полосы
    for i in range(9):
        cr.rectangle(i * 90 + 30, 0, 26, 760)
    fill(cr, alpha(WALL_D, 0.6))
    # окно
    wrect(cr, 450, 170, 210, 250, seed=1, amp=1.2)
    paint(cr, hexc("#1b2150"), INK, 6)
    cr.save()
    wrect(cr, 450, 170, 210, 250, seed=1, amp=1.2)
    cr.clip()
    for i in range(14):
        sx, sy = 460 + hrand(i) * 190, 180 + hrand(i, 2) * 230
        r = 1.5 + 2 * hrand(i, 3) * (0.6 + 0.4 * math.sin(t * 3 + i))
        ell(cr, sx, sy, r, r)
        fill(cr, hexc("#fff6c8"))
    glow(cr, 600, 240, 90, MOON, 0.35)
    ell(cr, 600, 240, 34, 34)
    paint(cr, MOON, INK, 4)
    ell(cr, 590, 232, 7, 6)
    fill(cr, hexc("#f0dc8a"))
    ell(cr, 612, 254, 5, 5)
    fill(cr, hexc("#f0dc8a"))
    cr.restore()
    cr.new_path()
    cr.move_to(555, 172)
    cr.line_to(555, 418)
    cr.move_to(452, 295)
    cr.line_to(658, 295)
    stroke(cr, INK, 6)
    wrect(cr, 436, 412, 238, 22, seed=2, amp=0.8, r=4)
    paint(cr, WOOD, INK, 5)
    # плакат с ракетой
    wrect(cr, 70, 190, 160, 220, seed=3, amp=1.2, r=4)
    paint(cr, hexc("#1f8a9a"), INK, 5)
    for i in range(6):
        ell(cr, 85 + hrand(i, 7) * 130, 205 + hrand(i, 8) * 120, 2.5, 2.5)
        fill(cr, WHITE)
    wpoly(cr, [(150, 230), (175, 280), (175, 345), (125, 345), (125, 280)], seed=4, amp=0.8)
    paint(cr, hexc("#f1f1f1"), INK, 4)
    ell(cr, 150, 290, 13, 13)
    paint(cr, hexc("#7fd3ff"), INK, 3.5)
    fl = 1 + 0.2 * math.sin(t * 20)
    wpoly(cr, [(132, 347), (150, 347 + 40 * fl), (168, 347)], seed=5, amp=0.8)
    paint(cr, hexc("#ff9a3c"), INK, 3.5)
    text(cr, "КОСМОС", 150, 385, 22, YELLOW, INK, 4)
    # пол
    cr.rectangle(0, 760, W, H - 760)
    fill(cr, FLOOR)
    for i in range(7):
        cr.move_to(0, 800 + i * 70)
        cr.line_to(W, 800 + i * 70)
    stroke(cr, alpha(FLOOR_D, 0.9), 4)
    cr.new_path()
    cr.move_to(0, 760)
    cr.line_to(W, 760)
    stroke(cr, INK, 6)
    if dark > 0:
        tint(cr, (0.03, 0.03, 0.1), dark)


def nightstand(cr, t, x=630):
    wrect(cr, x - 20, 600, 120, 170, seed=6, amp=1.0)
    paint(cr, WOOD, INK, 5)
    cr.new_path()
    cr.move_to(x - 18, 680)
    cr.line_to(x + 98, 680)
    stroke(cr, INK, 4)
    ell(cr, x + 40, 650, 7, 7)
    paint(cr, YELLOW, INK, 3)
    # ночник-грибок
    fl = 0.9 + 0.1 * math.sin(t * 2.3)
    glow(cr, x + 40, 520, 230 * fl, LAMP, 0.28)
    wrect(cr, x + 28, 540, 24, 60, seed=7, amp=0.6, r=6)
    paint(cr, hexc("#f5e6c8"), INK, 4)
    wpoly(cr, [(x - 10, 545), (x + 5, 500), (x + 40, 482), (x + 75, 500), (x + 90, 545)], seed=8, amp=0.8)
    paint(cr, LAMP, INK, 5)
    for i in range(3):
        ell(cr, x + 15 + i * 25, 520 - (i % 2) * 14, 7, 6)
        fill(cr, hexc("#fff3c4"))


def headboard(cr, x0=100, x1=620, y0=470, y1=720):
    wrect(cr, x0, y0, x1 - x0, y1 - y0, seed=9, amp=1.2, r=24)
    paint(cr, WOOD, INK, 6)
    wrect(cr, x0 + 26, y0 + 26, x1 - x0 - 52, y1 - y0 - 70, seed=10, amp=1.0, r=16)
    paint(cr, WOOD_D, INK, 4)
    for xx in (x0 + 8, x1 - 8):
        wellipse(cr, xx, y0 - 6, 22, 22, seed=11 + xx, amp=0.6, n=16)
        paint(cr, WOOD, INK, 5)


def pillow(cr, x, y, w=230, h=120, seed=0):
    wpoly(cr, [(x - w / 2, y - h / 2 + 10), (x, y - h / 2 + 2), (x + w / 2, y - h / 2 + 10), (x + w / 2 - 6, y),
               (x + w / 2, y + h / 2 - 10), (x, y + h / 2 - 2), (x - w / 2, y + h / 2 - 10), (x - w / 2 + 6, y)],
          seed=seed, amp=1.2)
    paint(cr, PILLOW, INK, 5)
    cr.new_path()
    cr.move_to(x - w / 2 + 20, y + h / 2 - 24)
    cr.curve_to(x - w / 4, y + h / 2 - 34, x + w / 4, y + h / 2 - 34, x + w / 2 - 20, y + h / 2 - 24)
    stroke(cr, SHEET_D, 4)


def blanket(cr, y_top, t, x0=80, x1=640, y_bot=1180, seed=0, bump=None):
    """Одеяло, накрывающее кровать от y_top вниз (в перспективе расширяется)."""
    br = 3 * math.sin(t * 1.6)
    pts = [(x0 + 10, y_top + 10), (x0 + 140, y_top - 4 + br), (360, y_top + 18), (x1 - 140, y_top - 4 + br),
           (x1 - 10, y_top + 10), (x1 + 50, y_bot), (x0 - 50, y_bot)]
    if bump:
        pts = [(x0 + 10, y_top + 10), (bump[0] - 120, y_top), (bump[0], y_top - bump[1]), (bump[0] + 120, y_top),
               (x1 - 10, y_top + 10), (x1 + 50, y_bot), (x0 - 50, y_bot)]
    wpoly(cr, pts, seed=seed, amp=1.2)
    paint(cr, BLANKET, INK, 6)
    cr.save()
    wpoly(cr, pts, seed=seed, amp=1.2)
    cr.clip()
    # клетка
    for i in range(8):
        cr.rectangle(0, y_top + 60 + i * 110, W, 26)
    fill(cr, alpha(BLANKET_D, 0.55))
    for i in range(9):
        x = -40 + i * 100
        cr.move_to(x, y_top)
        cr.line_to(x + (x - 360) * 0.35, y_bot)
    stroke(cr, alpha(BLANKET_P, 0.55), 10)
    # отворот-пододеяльник сверху
    cr.rectangle(0, y_top - 40, W, 70)
    fill(cr, alpha(SHEET, 0.95))
    cr.restore()
    cr.new_path()
    cr.move_to(x0 + 10, y_top + 40)
    cr.curve_to(x0 + 150, y_top + 30, x1 - 150, y_top + 30, x1 - 10, y_top + 40)
    stroke(cr, alpha(SHEET_D, 0.9), 4)


def sheet(cr, y0=700, y1=1280, x0=40, x1=680, seed=0):
    wpoly(cr, [(x0 + 30, y0), (x1 - 30, y0), (x1 + 40, y1), (x0 - 40, y1)], seed=seed, amp=1.2)
    paint(cr, SHEET, INK, 6)
    for i in range(4):     # складки
        yy = y0 + 90 + i * 120
        cr.new_path()
        cr.move_to(x0 + 60 + i * 30, yy)
        cr.curve_to(x0 + 160, yy + 18, x0 + 220, yy - 10, x0 + 290, yy + 6)
        stroke(cr, alpha(SHEET_D, 0.8), 4)


# --------------------------------------------------------------------------- #
# Телефон с чатом класса
# --------------------------------------------------------------------------- #
def phone(cr, x, y, s, t, t0):
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    wrect(cr, -150, -280, 300, 560, seed=40, amp=1.0, r=40)
    paint(cr, hexc("#1d1b26"), INK, 6)
    rrect(cr, -132, -250, 264, 500, 26)
    fill(cr, hexc("#eef1f8"))
    rrect(cr, -132, -250, 264, 64, 26)
    fill(cr, hexc("#5b7cf0"))
    cr.rectangle(-132, -210, 264, 24)
    fill(cr, hexc("#5b7cf0"))
    text(cr, "6 «Б» КЛАСС", 0, -218, 22, WHITE, None)
    text(cr, "31 участник", 0, -194, 13, hexc("#dfe6ff"), None, bold=False)
    msgs = [("ХАХАХАХА", "l", "#ffffff"), ("ОН ОБОСРАЛСЯ?!", "l", "#ffffff"), ("ФУУУУ", "r", "#c9f2b0"),
            ("ПОНОСНИК", "l", "#ffffff"), ("😂😂😂", "r", "#c9f2b0"), ("ВСЕ ЗНАЮТ!!!", "l", "#ffffff")]
    for i, (m, side, c) in enumerate(msgs):
        p = t - t0 - 0.28 * i
        if p < 0:
            continue
        k = back_out(p / 0.25)
        yy = -150 + i * 64
        w = min(220, 22 + len(m) * 13)
        xx = -118 if side == "l" else 118 - w
        cr.save()
        cr.translate(xx + w / 2, yy + 22)
        cr.scale(k, k)
        rrect(cr, -w / 2, -22, w, 44, 16)
        paint(cr, hexc(c), INK, 3)
        text(cr, m if "😂" not in m else "ХА-ХА-ХА", 0, 0, 18, INK, None)
        cr.restore()
    # счётчик непрочитанных
    n = int(clamp((t - t0) / 1.5) * 99)
    if n > 0:
        ell(cr, 120, -262, 28, 22)
        paint(cr, RED, INK, 4)
        text(cr, f"{n}+" if n >= 99 else str(n), 120, -262, 18, WHITE, None)
    cr.restore()


# --------------------------------------------------------------------------- #
# Коридор для погони (бесконечная прокрутка влево)
# --------------------------------------------------------------------------- #
def hallway(cr, scroll, t, red=0.0):
    setc(cr, hexc("#3a3168"))
    cr.paint()
    span = 900.0
    off = -(scroll % span)
    for rep in range(-1, 3):
        bx = off + rep * span
        # обои-ромбы
        for i in range(10):
            for j in range(6):
                cx, cy = bx + i * 90 + (45 if j % 2 else 0), 120 + j * 110
                cr.move_to(cx, cy - 16)
                cr.line_to(cx + 12, cy)
                cr.line_to(cx, cy + 16)
                cr.line_to(cx - 12, cy)
                cr.close_path()
        fill(cr, hexc("#463c7a"))
        # дверь
        wrect(cr, bx + 80, 330, 210, 470, seed=50 + rep, amp=1.2, r=6)
        paint(cr, WOOD, INK, 6)
        wrect(cr, bx + 105, 360, 160, 170, seed=52 + rep, amp=0.8, r=6)
        paint(cr, WOOD_D, INK, 4)
        wrect(cr, bx + 105, 560, 160, 200, seed=54 + rep, amp=0.8, r=6)
        paint(cr, WOOD_D, INK, 4)
        ell(cr, bx + 260, 580, 10, 10)
        paint(cr, YELLOW, INK, 3)
        # картина
        wrect(cr, bx + 420, 260, 170, 130, seed=56 + rep, amp=1.0, r=4)
        paint(cr, hexc("#c9a35c"), INK, 6)
        rrect(cr, bx + 436, 276, 138, 98, 4)
        fill(cr, hexc("#7cc0e8"))
        wpoly(cr, [(bx + 436, 374), (bx + 490, 310), (bx + 530, 350), (bx + 574, 300), (bx + 574, 374)], seed=58,
              amp=0.6)
        fill(cr, hexc("#4f9a5b"))
        # бра
        glow(cr, bx + 700, 300, 160, LAMP, 0.25)
        wpoly(cr, [(bx + 670, 320), (bx + 685, 270), (bx + 715, 270), (bx + 730, 320)], seed=59, amp=0.6)
        paint(cr, LAMP, INK, 5)
    # плинтус и пол
    cr.rectangle(0, 800, W, 30)
    fill(cr, WOOD_D)
    cr.rectangle(0, 830, W, H - 830)
    fill(cr, hexc("#5a3e30"))
    for i in range(14):
        x = off * 1.3 % 120 + i * 120 - 120
        cr.move_to(x, 830)
        cr.line_to(x - 140, H)
    stroke(cr, hexc("#47302a"), 5)
    cr.new_path()
    cr.move_to(0, 830)
    cr.line_to(W, 830)
    stroke(cr, INK, 6)
    # ковровая дорожка
    cr.rectangle(0, 930, W, 170)
    fill(cr, hexc("#a8343a"))
    for i in range(12):
        x = (off * 1.3) % 80 + i * 80 - 80
        cr.move_to(x, 945)
        cr.line_to(x + 40, 945)
        cr.move_to(x, 1085)
        cr.line_to(x + 40, 1085)
    stroke(cr, hexc("#f2c14e"), 6)
    if red > 0:
        tint(cr, (0.6, 0.05, 0.05), red)
