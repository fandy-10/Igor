"""Мир-разрез: небо, двор, слои земли и все стадии бункера. Состояние стройки задаётся словарём st."""
from __future__ import annotations

import math
import random

import cairo

from gfx import (OUT, P, RAD, WHITE, YEL, box, circle, clamp, ease, ellipse, fill_stroke, glow, hexc, line, mix, poly,
                 rrect, chicken)

# Геометрия (мировые единицы)
TUBE = (-220, 170, 220, 350)          # x0, y0, x1, y1 — бетонные кольца
WALL = 14
FLOOR_Y = 334                          # пол внутри (ноги персонажей)
PIT = (-150, 0, 150, 105)
SHAFT_A = (-300, -230)                 # прямой вход (x0, x1), от 0 до 350
ZZ_V1 = (-490, -430)                   # первый колодец ломаного входа, y 0..130
ZZ_H = (80, 130)                       # горизонтальный ход y0..y1, x от -490 до -240
ZZ_V2 = (-300, -240)                   # второй колодец y 80..350
VENT_X = (112, 136)
VENT_TOP = -110
EXIT_X = (232, 284)
COOP = (180, 470)


def sky(ctx, w, h, mood):
    """mood: словарь {имя_палитры: вес}."""
    tot = sum(mood.values()) or 1
    top = [0, 0, 0]
    bot = [0, 0, 0]
    for k, v in mood.items():
        a, b = P["sky_" + k]
        for i in range(3):
            top[i] += a[i] * v / tot
            bot[i] += b[i] * v / tot
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bot)
    ctx.set_source(g)
    ctx.paint()


def clouds(ctx, t, cam_x, tint=(1, 1, 1), a=0.9):
    rnd = random.Random(11)
    for i in range(6):
        x0 = rnd.uniform(-900, 900)
        y0 = rnd.uniform(-720, -380)
        x = (x0 + t * 8 + 1400) % 2400 - 1200 + cam_x * 0.6
        s = rnd.uniform(0.7, 1.3)
        for dx, dy, r in ((0, 0, 34), (34, 6, 26), (-32, 8, 24), (14, -18, 26)):
            circle(ctx, x + dx * s, y0 + dy * s, r * s, (*tint, a), 0)


def hills(ctx, cam_x):
    ox = cam_x * 0.55
    ctx.new_path()
    ctx.move_to(-2400 + ox, 0)
    for i in range(0, 49):
        x = -2400 + i * 100
        ctx.line_to(x + ox, -40 - 50 * (0.5 + 0.5 * math.sin(i * 0.9)) - 30 * math.sin(i * 0.37))
    ctx.line_to(2400 + ox, 0)
    ctx.close_path()
    ctx.set_source_rgb(*hexc("A6D99A"))
    ctx.fill()


def house(ctx, x, y=0, s=1.0, siren=0.0, t=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    box(ctx, -130, -190, 260, 190, hexc("F3E3C3"), 2)
    poly(ctx, [(-150, -186), (0, -290), (150, -186)], hexc("D9604C"))
    for wx in (-90, 40):
        box(ctx, wx, -150, 50, 56, hexc("8FD0F0"), 3)
        line(ctx, [(wx + 25, -150), (wx + 25, -94)], OUT, 2.4)
        line(ctx, [(wx, -122), (wx + 50, -122)], OUT, 2.4)
    box(ctx, -20, -96, 46, 96, hexc("7A4B2E"), 3)
    circle(ctx, 16, -48, 3, YEL, 1.4)
    # сирена на крыше
    line(ctx, [(70, -240), (70, -330)], OUT, 5)
    box(ctx, 52, -356, 36, 28, hexc("C8CDD2"), 6)
    if siren > 0:
        for i in range(3):
            ph = (t * 1.6 + i / 3) % 1
            r = 30 + ph * 110
            ctx.new_path()
            ctx.arc(70, -342, r, -math.pi * 0.85, -math.pi * 0.15)
            ctx.set_source_rgba(*hexc("FF4D4D"), siren * (1 - ph))
            ctx.set_line_width(5)
            ctx.stroke()
    ctx.restore()


def tree(ctx, x, y=0, s=1.0, sway=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    box(ctx, -12, -110, 24, 110, hexc("8B5A33"), 4)
    ctx.rotate(sway)
    for dx, dy, r in ((0, -170, 62), (-48, -130, 44), (48, -130, 46), (0, -120, 50)):
        circle(ctx, dx, dy, r, hexc("4FAE5A"))
    circle(ctx, -18, -186, 20, (*hexc("7CD27F"), 0.8), 0)
    ctx.restore()


def ground(ctx, x0=-2600, x1=2600):
    # земля: полосы
    g = cairo.LinearGradient(0, 0, 0, 900)
    g.add_color_stop_rgb(0, *P["earth1"])
    g.add_color_stop_rgb(0.45, *P["earth2"])
    g.add_color_stop_rgb(1, *P["earth3"])
    ctx.rectangle(x0, 0, x1 - x0, 1400)
    ctx.set_source(g)
    ctx.fill()
    rnd = random.Random(5)
    for _ in range(170):
        x = rnd.uniform(-1300, 1300)
        y = rnd.uniform(30, 900)
        rx = rnd.uniform(6, 16)
        ellipse(ctx, x, y, rx, rx * 0.55, (*P["stone"], 0.55), 0)
    for _ in range(40):
        x = rnd.uniform(-1300, 1300)
        y = rnd.uniform(40, 800)
        line(ctx, [(x, y), (x + rnd.uniform(-20, 20), y + rnd.uniform(10, 30)), (x + rnd.uniform(-25, 25), y + 40)],
             (*hexc("6E4223"), 0.5), 2)


def grass(ctx, x0=-2600, x1=2600, gaps=()):
    """Травяная кромка; gaps — список (xa, xb), где земля раскопана."""
    segs = [(x0, x1)]
    for a, b in gaps:
        new = []
        for s0, s1 in segs:
            if b <= s0 or a >= s1:
                new.append((s0, s1))
            else:
                if a > s0:
                    new.append((s0, a))
                if b < s1:
                    new.append((b, s1))
        segs = new
    for s0, s1 in segs:
        rrect(ctx, s0, -8, s1 - s0, 18, 5)
        fill_stroke(ctx, P["grass"], 2.6)
        line(ctx, [(s0 + 4, 6), (s1 - 4, 6)], P["grass_d"], 4)


def hole(ctx, x0, y0, x1, y1, color=None):
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.set_source_rgb(*(color or P["hole"]))
    ctx.fill()


def ladder(ctx, x, y0, y1, w=30):
    line(ctx, [(x - w / 2, y0), (x - w / 2, y1)], hexc("8C8F94"), 4)
    line(ctx, [(x + w / 2, y0), (x + w / 2, y1)], hexc("8C8F94"), 4)
    y = y0 + 14
    while y < y1:
        line(ctx, [(x - w / 2, y), (x + w / 2, y)], hexc("8C8F94"), 3.4)
        y += 24


def tube(ctx, lamp=1.0, dark=0.0):
    x0, y0, x1, y1 = TUBE
    # внутренность
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *mix(P["inside_l"], hexc("0E0C14"), dark))
    g.add_color_stop_rgb(1, *mix(P["inside"], hexc("0E0C14"), dark))
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.set_source(g)
    ctx.fill()
    # рёбра колец на задней стенке
    for x in range(int(x0) + 55, int(x1), 55):
        line(ctx, [(x, y0 + WALL), (x, y1 - WALL)], (*mix(P["inside"], OUT, 0.3), 0.6 * (1 - dark)), 3)
    if lamp > 0 and dark < 0.9:
        for lx in (-110, 60):
            line(ctx, [(lx, y0 + WALL), (lx, y0 + 40)], OUT, 2)
            glow(ctx, lx, y0 + 48, 150, hexc("FFE6A8"), 0.35 * lamp * (1 - dark))
            circle(ctx, lx, y0 + 48, 9, hexc("FFF1C4"), 2)
    # пол
    box(ctx, x0 + WALL, FLOOR_Y, x1 - x0 - 2 * WALL, y1 - WALL - FLOOR_Y + 2, mix(P["plank"], OUT, dark * 0.8), 0, 2.4)
    for x in range(int(x0) + 40, int(x1), 40):
        line(ctx, [(x, FLOOR_Y), (x, y1 - WALL)], (*P["plank_d"], 1 - dark * 0.7), 2)


def rings(ctx, n_in=8.0, drop=0.0):
    """Стенки колец. n_in — сколько колец уже на месте (дробное: последнее опускается)."""
    x0, y0, x1, y1 = TUBE
    seg = (x1 - x0) / 8
    for i in range(8):
        k = clamp(n_in - i)
        if k <= 0:
            continue
        dy = (1 - ease(k)) * -420
        xa = x0 + i * seg
        for yy in (y0, y1 - WALL):
            rrect(ctx, xa + 1, yy + dy, seg - 2, WALL, 3)
            fill_stroke(ctx, P["conc"], 2.6)
        if k < 1:
            # кольцо в полёте: бетонная обечайка с тёмной серединой
            box(ctx, xa + 1, y0 + dy, seg - 2, y1 - y0, P["conc"], 4, 2.6)
            box(ctx, xa + 9, y0 + dy + WALL, seg - 18, y1 - y0 - 2 * WALL, P["conc_d"], 3, 2)


def tube_ends(ctx, left_open=True, right_open=False):
    x0, y0, x1, y1 = TUBE
    if not left_open:
        box(ctx, x0 - 2, y0, WALL, y1 - y0, P["conc_d"], 3, 2.6)
    else:
        box(ctx, x0 - 2, y0, WALL, 70, P["conc_d"], 3, 2.6)
    if not right_open:
        box(ctx, x1 - WALL + 2, y0, WALL, y1 - y0, P["conc_d"], 3, 2.6)
    else:
        box(ctx, x1 - WALL + 2, y0, WALL, 40, P["conc_d"], 3, 2.6)


def earth_layers(ctx, n, k_last=1.0, y0=8, y1=168, x0=-235, x1=235, hl=-1):
    """Линии «слоёв половинного ослабления» в насыпи над трубой."""
    step = (y1 - y0) / 10
    for i in range(10):
        if i >= n:
            break
        a = 1.0 if i < n - 1 else k_last
        y = y0 + step * (i + 1)
        xe = x0 + (x1 - x0) * ease(a)
        line(ctx, [(x0, y), (xe, y)], WHITE, 3.2 if i != hl else 5, alpha=0.85)
    if hl >= 0:
        ctx.rectangle(x0, y0 + step * hl, x1 - x0, step)
        ctx.set_source_rgba(*YEL, 0.28)
        ctx.fill()


def vent(ctx, grow=1.0, valve=0.0, valve_closed=0.0, fan_ang=0.0, fan_on=True, hood=True):
    xa, xb = VENT_X
    top = TUBE[1] + (VENT_TOP - TUBE[1]) * ease(grow)
    box(ctx, xa, top, xb - xa, TUBE[1] + 20 - top, hexc("9AA3AC"), 2, 2.6)
    if grow >= 1 and hood and valve <= 0:
        poly(ctx, [(xa - 14, VENT_TOP + 2), ((xa + xb) / 2, VENT_TOP - 22), (xb + 14, VENT_TOP + 2)], hexc("7E8790"))
    if valve > 0:
        vy = VENT_TOP - 4 - (1 - ease(valve)) * 160
        cx = (xa + xb) / 2
        box(ctx, cx - 30, vy - 8, 60, 10, hexc("E2463F"), 3, 2.4)
        for dx in (-22, -8, 8, 22):
            line(ctx, [(cx + dx, vy - 8), (cx + dx, vy - 44)], OUT, 6)
            line(ctx, [(cx + dx, vy - 8), (cx + dx, vy - 44)], YEL, 3)
        box(ctx, cx - 30, vy - 52, 60, 10, hexc("E2463F"), 3, 2.4)
        # заслонка: открыта — вверху, захлопнута — внизу
        py = vy - 40 + 26 * valve_closed
        box(ctx, cx - 16, py, 32, 6, hexc("5F6770"), 1, 2)
    if grow >= 0.98:
        # фильтр и вентилятор внутри
        box(ctx, xa - 30, TUBE[1] + 18, 84, 34, hexc("E8E2D0"), 4, 2.6)
        for i in range(6):
            line(ctx, [(xa - 22 + i * 13, TUBE[1] + 22), (xa - 22 + i * 13, TUBE[1] + 48)], hexc("B3A888"), 2)
        if fan_on:
            fan(ctx, (xa + xb) / 2, TUBE[1] + 78, fan_ang)


def fan(ctx, x, y, ang, s=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    box(ctx, -28, -24, 56, 48, hexc("3E8E5A"), 10, 2.6)
    circle(ctx, 0, 0, 17, hexc("2B6B42"), 2)
    for i in range(3):
        a = ang + i * 2 * math.pi / 3
        ellipse(ctx, math.cos(a) * 9, math.sin(a) * 9, 8, 4, hexc("D8F3E0"), 1.4)
    # ручка
    hx, hy = math.cos(ang * 0.5) * 26, 34 + math.sin(ang * 0.5) * 10
    line(ctx, [(0, 24), (hx * 0.6, hy)], OUT, 4)
    circle(ctx, hx * 0.6, hy, 5, hexc("E2463F"), 1.6)
    ctx.restore()


def door(ctx, kind="wood", ang=0.0, x=None, y=None):
    """Дверь в торце трубы. Петля сверху; ang>0 — откинута внутрь (вправо), ang<0 — наружу (влево)."""
    hx = TUBE[0] + 2 if x is None else x
    hy = 230 if y is None else y
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(-ang)
    if kind == "wood":
        box(ctx, -7, 0, 14, 104, hexc("B07A45"), 3, 2.6)
        line(ctx, [(0, 10), (0, 94)], hexc("8A5A30"), 2)
    else:
        box(ctx, -9, 0, 18, 104, hexc("8E99A3"), 3, 2.8)
        circle(ctx, 0, 52, 7, hexc("E2463F"), 2)
        line(ctx, [(-9, 14), (9, 14)], OUT, 2)
        line(ctx, [(-9, 90), (9, 90)], OUT, 2)
    ctx.restore()


def coop(ctx, chick_t=0.0, panic=0.0, hatch_open=0.0, front=True):
    x0, x1 = COOP
    # задняя стенка
    box(ctx, x0, -150, x1 - x0, 150, hexc("D9A066"), 2)
    for x in range(x0 + 20, x1, 22):
        line(ctx, [(x, -146), (x, -4)], hexc("B57E48"), 2)
    poly(ctx, [(x0 - 20, -146), ((x0 + x1) / 2, -210), (x1 + 20, -146)], hexc("A0522D"))
    # насест
    line(ctx, [(x0 + 120, -70), (x1 - 10, -70)], hexc("7A4B2E"), 6)
    # солома
    for i in range(16):
        xx = x0 + 10 + i * 18
        line(ctx, [(xx, -2), (xx + 10, -12)], hexc("E8C35A"), 3)
    rnd = random.Random(8)
    for i in range(4):
        px = x0 + 160 + i * 34 if i < 3 else x0 + 60
        py = -70 if i < 3 else 0
        jx = math.sin(chick_t * 13 + i) * 22 * panic
        jy = -abs(math.sin(chick_t * 9 + i * 2)) * 40 * panic
        chicken(ctx, px + jx, py + jy, 0.8, 1 if i % 2 else -1, flap=abs(math.sin(chick_t * 20 + i)) * panic)


def hatch(ctx, open_k=0.0):
    xa, xb = EXIT_X
    ctx.save()
    ctx.translate(xa - 4, -4)
    ctx.rotate(-open_k * 1.9)
    box(ctx, 0, -6, xb - xa + 8, 10, hexc("7E8790"), 3, 2.4)
    ctx.restore()


def debris(ctx, k, x0=-300, x1=-230, top=0, bottom=350, seed=4):
    """Обломки, засыпающие колодец входа сверху вниз."""
    if k <= 0:
        return
    rnd = random.Random(seed)
    n = 46
    for i in range(n):
        kk = clamp(k * 1.6 - i / n * 0.6)
        if kk <= 0:
            continue
        x = rnd.uniform(x0 + 8, x1 - 8)
        target = bottom - 30 - (i / n) * (bottom - top - 40)
        y = -200 + (target + 200) * ease(kk)
        rot = rnd.uniform(-1, 1) + (1 - kk) * 3
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(rot)
        kind = rnd.random()
        if kind < 0.5:
            box(ctx, -16, -8, 32, 16, hexc("C2593F"), 2, 2)
        elif kind < 0.8:
            box(ctx, -24, -5, 48, 10, hexc("A97945"), 2, 2)
        else:
            box(ctx, -12, -12, 24, 24, hexc("9AA0A6"), 3, 2)
        ctx.restore()


def fallout(ctx, t, x0, x1, y0, y1, n=140, a=1.0, seed=2, color=None, size=1.0, ground_y=None):
    rnd = random.Random(seed)
    col = color or RAD
    for i in range(n):
        x = rnd.uniform(x0, x1)
        v = rnd.uniform(40, 90)
        y = y0 + ((rnd.uniform(0, 1) * (y1 - y0) + t * v) % (y1 - y0))
        if ground_y is not None and y > ground_y:
            continue
        r = rnd.uniform(2.2, 4.6) * size
        x += math.sin(t * 2 + i) * 6
        ctx.rectangle(x - r, y - r, 2 * r, 2 * r)
        ctx.set_source_rgba(*col, a * rnd.uniform(0.6, 1.0))
        ctx.fill()


def ray(ctx, x, y0, y1, t, a=1.0, w=5, seed=0):
    """Пунктирный «луч» радиации, летящий вниз."""
    ctx.save()
    ctx.set_dash([18, 14], -t * 260 - seed * 7)
    line(ctx, [(x, y0), (x, y1)], YEL, w, alpha=a)
    ctx.restore()


def bunk(ctx, x, y=FLOOR_Y):
    for ly in (y - 34, y - 100):
        box(ctx, x - 50, ly - 10, 100, 12, hexc("C98F55"), 2, 2.4)
        box(ctx, x - 44, ly - 20, 88, 10, hexc("E85D75"), 4, 2)
        box(ctx, x - 44, ly - 24, 22, 10, WHITE, 4, 2)
    line(ctx, [(x - 50, y), (x - 50, y - 130)], OUT, 6)
    line(ctx, [(x - 50, y), (x - 50, y - 130)], hexc("8A5A30"), 3)
    line(ctx, [(x + 50, y), (x + 50, y - 130)], OUT, 6)
    line(ctx, [(x + 50, y), (x + 50, y - 130)], hexc("8A5A30"), 3)


def water(ctx, x, y=FLOOR_Y):
    for i in range(3):
        box(ctx, x + i * 18, y - 44, 16, 44, (*hexc("7FD3FF"), 0.9), 5, 2)
        box(ctx, x + i * 18 + 4, y - 50, 8, 8, hexc("3A86FF"), 2, 1.6)


def radio(ctx, x, y):
    box(ctx, x - 26, y - 34, 52, 34, hexc("C2593F"), 5, 2.4)
    circle(ctx, x - 9, y - 17, 9, hexc("3E3A44"), 2)
    box(ctx, x + 6, y - 26, 14, 6, hexc("FFE29A"), 1, 1.4)
    line(ctx, [(x + 18, y - 34), (x + 30, y - 60)], OUT, 2.4)


def table_domino(ctx, x, y=FLOOR_Y):
    box(ctx, x - 40, y - 46, 80, 8, hexc("C98F55"), 2, 2.4)
    line(ctx, [(x - 32, y - 38), (x - 32, y)], OUT, 4)
    line(ctx, [(x + 32, y - 38), (x + 32, y)], OUT, 4)
    for i in range(5):
        box(ctx, x - 30 + i * 13, y - 56, 10, 10, WHITE, 1.5, 1.4)
        circle(ctx, x - 25 + i * 13, y - 51, 1.4, OUT, 0)


def dosimeter(ctx, x, y, needle=0.0, s=1.0, shake=0.0):
    ctx.save()
    ctx.translate(x + shake, y)
    ctx.scale(s, s)
    box(ctx, -30, -26, 60, 52, hexc("FFC83D"), 8, 2.6)
    box(ctx, -22, -18, 44, 24, hexc("FFF6D8"), 4, 2)
    for i in range(5):
        a = math.pi * (1.15 + i * 0.175)
        line(ctx, [(math.cos(a) * 16, 6 + math.sin(a) * 16), (math.cos(a) * 19, 6 + math.sin(a) * 19)], OUT, 1.4)
    a = math.pi * (1.15 + 0.7 * clamp(needle))
    line(ctx, [(0, 6), (math.cos(a) * 18, 6 + math.sin(a) * 18)], hexc("E2463F"), 2.2)
    circle(ctx, -12, 15, 4, hexc("3E3A44"), 1.4)
    circle(ctx, 0, 15, 4, hexc("3E3A44"), 1.4)
    line(ctx, [(22, -26), (30, -46)], OUT, 3)
    ctx.restore()
