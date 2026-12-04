"""
Фоны части 4 «Сердце Лампады»:
башня Сердца снизу, винтовая лестница внутри башни, зал Сердца под куполом с окулюсом,
цепь из света к мёртвому солнцу, солнце в цепях, латунная заслонка Гасителя (макро) и клеймо мастера.
"""
from __future__ import annotations

import math

import cairo

from bg import dead_sun, sky
from core import (H, INK, TAU, W, alpha, circle, clamp, ellipse, glow, hexc, ink, lerp, linear, poly, radial, rnd,
                  rrect, saved, shade, smooth, spline, src, stroke, text_path)

BRASS = hexc("c9a04e")
BRASS_DK = hexc("7a5a28")
STONE = hexc("3a3446")
STONE_HI = hexc("5a5266")
WARM = (1.0, 0.62, 0.3)
GOLDL = (1.0, 0.8, 0.45)


# --------------------------------------------------------------------------- #
# Цепь из света
# --------------------------------------------------------------------------- #
def light_chain(fr, pts, t, k=1.0, link=38.0, width=1.0, flow=1.0, seed=0, ctx_too=False):
    """Цепь из светящихся звеньев вдоль ломаной pts (координаты текущей матрицы ectx)."""
    e = fr.ectx
    if k <= 0:
        return
    # общий световой «шнур»
    e.new_path()
    e.move_to(*pts[0])
    for p in pts[1:]:
        e.line_to(*p)
    e.set_line_width(26 * width)
    e.set_source_rgba(1.0, 0.6, 0.28, 0.08 * k)
    e.stroke_preserve()
    e.set_line_width(9 * width)
    e.set_source_rgba(1.0, 0.7, 0.35, 0.12 * k)
    e.stroke()
    dist = 0.0
    i = 0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-3:
            continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        ang = math.atan2(uy, ux)
        d = 0.0
        while d < L:
            x, y = x0 + ux * d, y0 + uy * d
            puls = 0.55 + 0.45 * math.sin((dist + d) / 90.0 - t * 5.0 * flow)
            a = k * (0.55 + 0.45 * puls)
            with saved(e):
                e.translate(x, y)
                e.rotate(ang)
                if i % 2 == 0:
                    e.new_path()
                    ellipse(e, 0, 0, link * 0.62 * width, link * 0.36 * width)
                    e.set_line_width(5.5 * width)
                    e.set_source_rgba(1.0, 0.82, 0.5, 0.85 * a)
                    e.stroke()
                else:
                    e.new_path()
                    e.move_to(-link * 0.6 * width, 0)
                    e.line_to(link * 0.6 * width, 0)
                    e.set_line_width(7 * width)
                    e.set_source_rgba(1.0, 0.75, 0.42, 0.9 * a)
                    e.stroke()
            if i % 3 == 0:
                glow(e, x, y, 40 * width, (1.0, 0.62, 0.3), a=0.22 * a)
            d += link * 0.92 * width
            i += 1
        dist += L


# --------------------------------------------------------------------------- #
# Клетка Сердца (вариант для зала): постамент-барабан, трещина, воронка, клеймо
# --------------------------------------------------------------------------- #
def cage_shape(cc, cx, cy, hw, hh):
    cc.new_path()
    cc.move_to(cx - hw, cy + hh)
    cc.curve_to(cx - hw * 1.25, cy + hh * 0.2, cx - hw * 1.1, cy - hh * 0.7, cx, cy - hh)
    cc.curve_to(cx + hw * 1.1, cy - hh * 0.7, cx + hw * 1.25, cy + hh * 0.2, cx + hw, cy + hh)
    cc.close_path()


def spark_pos(i, t, cx, cy, hw, hh, swirl=1.0, attract=None, att_k=0.0):
    r0 = rnd(i, 1)
    ang = TAU * rnd(i, 2) + t * (0.6 + 1.4 * rnd(i, 3)) * swirl * (1 if i % 2 else -0.7)
    rx = hw * (0.2 + 0.85 * r0)
    ry = hh * (0.15 + 0.75 * rnd(i, 4))
    x = cx + math.cos(ang) * rx
    y = cy + math.sin(ang * 0.5 + rnd(i, 5) * 6) * ry
    if attract is not None and att_k > 0:
        w = att_k * (0.35 + 0.65 * rnd(i, 11))
        jx = 60 * math.sin(t * 3 + i)
        jy = 60 * math.cos(t * 2.3 + i * 1.7)
        x = lerp(x, attract[0] + jx, w)
        y = lerp(y, attract[1] + jy, w)
    return x, y


def hall_cage(fr, cx, cy, s, t, swirl=1.0, n=520, crack=0.0, patch=0.0, attract=None, att_k=0.0, funnel=True,
              plinth=True, floor_y=None, light_k=1.0, glow_k=1.0):
    """Клетка на постаменте посреди зала. cx,cy — центр стекла, s — масштаб (s=1 → клетка 300×420)."""
    c, e = fr.ctx, fr.ectx
    hw, hh = 150 * s, 210 * s
    bot = cy + hh
    if plinth:
        fy = floor_y if floor_y is not None else bot + 260 * s
        # ступени
        for k in range(3):
            y0 = fy - (k + 1) * 30 * s
            w = (300 + 70 * (2 - k)) * s
            c.new_path()
            rrect(c, cx - w, y0, 2 * w, 32 * s, 6 * s)
            ink(c, shade(STONE, 0.85 + 0.12 * k), lw=1.0, seed=970 + k, wob=0.4)
            c.new_path()
            c.move_to(cx - w + 10 * s, y0 + 4 * s)
            c.line_to(cx + w - 10 * s, y0 + 4 * s)
            c.set_line_width(3 * s)
            src(c, alpha(STONE_HI, 0.6))
            c.stroke()
        # барабан
        dy0 = bot - 10 * s
        dy1 = fy - 90 * s
        c.new_path()
        c.move_to(cx - 230 * s, dy0)
        c.line_to(cx - 250 * s, dy1)
        c.curve_to(cx - 200 * s, dy1 + 30 * s, cx + 200 * s, dy1 + 30 * s, cx + 250 * s, dy1)
        c.line_to(cx + 230 * s, dy0)
        c.close_path()
        c.set_source(linear(cx - 250 * s, 0, cx + 250 * s, 0,
                            [(0, hexc("2a2534")), (0.45, hexc("4a4256")), (1, hexc("1e1a26"))]))
        ink(c, None, lw=0, wob=0.5, seed=975, keep=True)
        c.fill_preserve()
        stroke(c, lw=1.2, seed=975, wob=0)
        # латунный пояс с заклёпками
        c.new_path()
        rrect(c, cx - 245 * s, dy0 + 40 * s, 490 * s, 34 * s, 8 * s)
        ink(c, BRASS_DK, lw=1.0, seed=976, wob=0.3)
        for q in range(13):
            circle(c, cx - 225 * s + q * 37.5 * s, dy0 + 57 * s, 4.5 * s)
            src(c, BRASS)
            c.fill()
        # резьба: лучи солнца по барабану
        src(c, alpha(INK, 0.5))
        c.set_line_width(3 * s)
        for q in range(9):
            xx = cx - 200 * s + q * 50 * s
            c.move_to(xx, dy0 + 100 * s)
            c.line_to(xx + 10 * s, dy1 - 20 * s)
        c.stroke()
    # воронка для искр: латунная труба из бока клетки, вверх — раструб
    if funnel:
        fx0, fy0 = cx - hw * 1.12, cy + hh * 0.45
        px = fx0 - 120 * s
        top = fy0 - 190 * s
        c.new_path()
        c.move_to(fx0 + 10 * s, fy0 - 16 * s)
        c.line_to(px + 16 * s, fy0 - 16 * s)
        c.line_to(px + 16 * s, top)
        c.line_to(px - 16 * s, top)
        c.line_to(px - 16 * s, fy0 + 16 * s)
        c.line_to(fx0 + 10 * s, fy0 + 16 * s)
        c.close_path()
        c.set_source(linear(px - 16 * s, 0, px + 16 * s, 0, [(0, BRASS_DK), (0.4, shade(BRASS, 1.2)), (1, BRASS_DK)]))
        ink(c, None, lw=0, wob=0.3, seed=977, keep=True)
        c.fill_preserve()
        stroke(c, lw=1.0, seed=977, wob=0)
        c.new_path()
        poly(c, [(px - 16 * s, top + 4 * s), (px - 70 * s, top - 70 * s), (px + 70 * s, top - 70 * s),
                 (px + 16 * s, top + 4 * s)])
        c.set_source(linear(px - 70 * s, 0, px + 70 * s, 0, [(0, BRASS_DK), (0.4, shade(BRASS, 1.25)), (1, BRASS_DK)]))
        ink(c, None, lw=0, wob=0.3, seed=978, keep=True)
        c.fill_preserve()
        stroke(c, lw=1.0, seed=978, wob=0)
        c.new_path()
        ellipse(c, px, top - 70 * s, 70 * s, 14 * s)
        src(c, hexc("1a1008"))
        c.fill()
        ellipse(c, px, top - 70 * s, 70 * s, 14 * s)
        stroke(c, lw=0.9, seed=979, wob=0)
        for yy in (fy0 - 60 * s, top + 30 * s):
            c.new_path()
            rrect(c, px - 22 * s, yy - 8 * s, 44 * s, 16 * s, 4 * s)
            ink(c, BRASS_DK, lw=0.7, seed=int(yy), wob=0.2)
    # стекло
    cage_shape(c, cx, cy, hw, hh)
    c.set_source(radial(cx, cy, hw * 1.3, [(0, hexc("fff0c0")), (0.5, hexc("f0a850")), (1, hexc("8a4a20"))]))
    c.fill()
    fl = 0.9 + 0.1 * math.sin(t * 6) * math.sin(t * 2.7)
    glow(e, cx, cy, hw * 4.5, (1.0, 0.6, 0.28), a=0.4 * fl * light_k * glow_k, falloff=1.8)
    glow(e, cx, cy, hw * 1.6, (1.0, 0.85, 0.55), a=0.65 * fl * light_k * glow_k, falloff=1.6)
    with saved(e):
        cage_shape(e, cx, cy, hw, hh)
        e.clip()
        for i in range(n):
            x, y = spark_pos(i, t, cx, cy, hw, hh, swirl, attract, att_k)
            tw = 0.6 + 0.4 * math.sin(t * (5 + 7 * rnd(i, 6)) + i)
            circle(e, x, y, (1.4 + 2.2 * rnd(i, 7)) * s)
            e.set_source_rgba(1.0, 0.85 + 0.15 * rnd(i, 8), 0.55 + 0.3 * rnd(i, 9), 0.9 * tw)
            e.fill()
            if i % 9 == 0:
                glow(e, x, y, 16 * s, (1.0, 0.7, 0.35), a=0.35 * tw * min(1.0, glow_k * 2))
    # трещина в стекле (её чинит отец)
    if crack > 0:
        px, py = cx + hw * 0.55, cy + hh * 0.72
        pts = [(px, py)]
        for q in range(7):
            a = -2.2 + 0.35 * math.sin(q * 1.7) + rnd(q, 31) * 0.4
            L = 26 * s * crack * (1 + rnd(q, 32))
            x, y = pts[-1]
            pts.append((x + math.cos(a) * L, y + math.sin(a) * L))
        for side in (pts, [(px, py)] + [(px + (x - px) * 0.7 + 18 * s, py + (y - py) * 0.6 + 30 * s)
                                       for x, y in pts[1:5]]):
            c.new_path()
            c.move_to(*side[0])
            for p in side[1:]:
                c.line_to(*p)
            c.set_line_width(3.2 * s)
            src(c, (0.25, 0.1, 0.05, 0.9))
            c.stroke()
            e.new_path()
            e.move_to(*side[0])
            for p in side[1:]:
                e.line_to(*p)
            e.set_line_width(2.2 * s)
            e.set_source_rgba(1, 0.95, 0.8, 0.6 * crack)
            e.stroke()
        # искры просачиваются из трещины
        for q in range(10):
            u = (t * 0.6 + rnd(q, 33)) % 1.0
            x = px + 40 * s * u * (rnd(q, 34) - 0.3) * 3
            y = py - 30 * s * u + 20 * s * math.sin(u * 6 + q)
            circle(e, x, y, 2.2 * s)
            e.set_source_rgba(1, 0.8, 0.45, 0.8 * (1 - u) * crack)
            e.fill()
        if patch > 0:
            glow(e, px, py, 70 * s, (1.0, 0.75, 0.4), a=0.5 * patch)
    # латунные рёбра
    for k in range(-3, 4):
        u = k / 3.6
        c.new_path()
        c.move_to(cx + u * hw, cy + hh)
        c.curve_to(cx + u * hw * 1.25, cy + hh * 0.2, cx + u * hw * 1.1, cy - hh * 0.7, cx, cy - hh)
        c.set_line_width(9 * s)
        src(c, INK)
        c.stroke_preserve()
        c.set_line_width(5.5 * s)
        src(c, BRASS)
        c.stroke()
    for yy in (cy + hh * 0.6, cy, cy - hh * 0.55):
        kk = 1 - abs(yy - cy) / hh * 0.5
        c.new_path()
        ellipse(c, cx, yy, hw * 1.15 * kk, 12 * s)
        c.set_line_width(8 * s)
        src(c, INK)
        c.stroke_preserve()
        c.set_line_width(4.5 * s)
        src(c, hexc("b8903e"))
        c.stroke()
    cage_shape(c, cx, cy, hw, hh)
    stroke(c, lw=1.4, seed=960)
    # навершие
    c.new_path()
    poly(c, [(cx - 22 * s, cy - hh + 4 * s), (cx, cy - hh - 70 * s), (cx + 22 * s, cy - hh + 4 * s)])
    ink(c, BRASS, lw=1.0, seed=961, wob=0.3)
    circle(c, cx, cy - hh - 76 * s, 12 * s)
    ink(c, BRASS, lw=0.8, seed=962, wob=0.2)
    glow(fr.lctx, cx, cy, 1100 * s, (1.0, 0.62, 0.3), a=0.75 * light_k * min(1.0, glow_k * 1.5), falloff=1.3)
    return (cx, cy - hh - 86 * s)


# --------------------------------------------------------------------------- #
# Башня Сердца снизу (экранные координаты)
# --------------------------------------------------------------------------- #
def tower_view(fr, t, glow_k=1.0, beam=0.0, sway=0.0):
    c, e = fr.ctx, fr.ectx
    sky(fr, -100, 1600, top=hexc("05050b"), mid=hexc("16132a"), hor=hexc("3a2436"), stars=1.0, t=t, x0=-100, x1=1200,
        seed=61)
    dead_sun(fr, 800, 210, 105, t, halo_k=0.9)
    cx = 540 + sway
    top = 600
    # ствол башни: снизу шире (взгляд снизу вверх)
    def shaft(cc):
        cc.new_path()
        poly(cc, [(cx - 150, top), (cx - 250, H + 40), (cx + 250, H + 40), (cx + 150, top)])

    shaft(c)
    c.set_source(linear(cx - 250, 0, cx + 250, 0, [(0, hexc("1c1826")), (0.4, hexc("3a3346")), (1, hexc("141220"))]))
    c.fill()
    with saved(c):
        shaft(c)
        c.clip()
        src(c, alpha(INK, 0.6))
        c.set_line_width(2.5)
        for k in range(40):
            y = top + k * (34 + k * 0.6)
            u = (y - top) / (H - top)
            hw = lerp(150, 250, u)
            c.move_to(cx - hw, y)
            c.line_to(cx + hw, y)
            for q in range(8):
                x = cx - hw + (q + (0.5 if k % 2 else 0)) * (2 * hw / 7.5)
                c.move_to(x, y)
                c.line_to(x, y + 34 + k * 0.6)
        c.stroke()
        # окна-бойницы по спирали лестницы
        for k in range(9):
            y = top + 110 + k * 150
            u = (y - top) / (H - top)
            hw = lerp(150, 250, u)
            x = cx + hw * 0.75 * math.sin(k * 1.3)
            c.new_path()
            rrect(c, x - 9, y, 18, 54 + 10 * u, 8)
            src(c, hexc("1a0c06"))
            c.fill()
            a = 0.35 + 0.4 * (1 - u)
            glow(e, x, y + 27, 40, WARM, a=a * glow_k)
            e.new_path()
            rrect(e, x - 6, y + 4, 12, 46 + 10 * u, 6)
            e.set_source_rgba(1.0, 0.65, 0.3, 0.7 * a * glow_k)
            e.fill()
    # опоясывающий карниз
    for yy, hw in ((top + 8, 168), (top + 420, 190)):
        c.new_path()
        rrect(c, cx - hw, yy - 16, 2 * hw, 30, 6)
        ink(c, hexc("2c2836"), lw=1.0, seed=int(yy), wob=0.4)
    # корона-беседка: арки, сквозь которые видно клетку
    crown_top = 250
    c.new_path()
    poly(c, [(cx - 170, top), (cx - 160, crown_top), (cx + 160, crown_top), (cx + 170, top)])
    src(c, hexc("120f1a"))
    c.fill()
    cage_c = (cx, 430)
    glow(e, cage_c[0], cage_c[1], 260, (1.0, 0.6, 0.28), a=0.9 * glow_k)
    glow(e, cage_c[0], cage_c[1], 900, (1.0, 0.5, 0.22), a=0.25 * glow_k)
    hall_cage(fr, cage_c[0], cage_c[1], 0.42, t, n=160, funnel=False, plinth=False, light_k=0.4 * glow_k)
    # колонны арок поверх клетки
    for q in range(5):
        x = cx - 160 + q * 80
        c.new_path()
        rrect(c, x - 12, crown_top + 30, 24, top - crown_top - 30, 6)
        ink(c, hexc("1e1a28"), lw=0.9, seed=980 + q, wob=0.3)
    # шатёр крыши со шпилем
    c.new_path()
    poly(c, [(cx - 200, crown_top + 30), (cx, crown_top - 170), (cx + 200, crown_top + 30)])
    ink(c, hexc("1a1622"), lw=1.1, seed=985, wob=0.4)
    c.new_path()
    poly(c, [(cx - 5, crown_top - 165), (cx, crown_top - 260), (cx + 5, crown_top - 165)])
    src(c, hexc("1a1622"))
    c.fill()
    # снег на карнизах
    c.new_path()
    rrect(c, cx - 205, crown_top + 22, 410, 14, 7)
    src(c, hexc("c8cede"))
    c.fill()
    fr.add_light(cage_c[0], cage_c[1], 1300, (1.0, 0.58, 0.28), k=0.6 * glow_k)
    if beam > 0:
        light_chain(fr, [(cx, crown_top - 270), (cx + 120, -100)], t, k=beam, link=18, width=0.6)
    return cage_c


def rooftops(fr, t, y0=1560, seed=5, lit=0.3):
    """Силуэты крыш на переднем плане (экранные координаты)."""
    c, e = fr.ctx, fr.ectx
    x = -60
    i = 0
    while x < W + 60:
        w = 180 + 160 * rnd(i, seed)
        h = 120 + 260 * rnd(i, seed + 1)
        if 330 < x + w / 2 < 750:
            h *= 0.45
        yb = y0 + 140 * rnd(i, seed + 2)
        c.new_path()
        poly(c, [(x, H + 20), (x, yb - h * 0.3), (x + w / 2, yb - h), (x + w, yb - h * 0.3), (x + w, H + 20)])
        ink(c, hexc("100e16"), lw=1.0, seed=i + seed * 10, wob=0.5)
        c.new_path()
        poly(c, [(x - 6, yb - h * 0.3 + 4), (x + w / 2, yb - h - 6), (x + w + 6, yb - h * 0.3 + 4),
                 (x + w / 2, yb - h + 14)])
        src(c, hexc("b8bed0"))
        c.fill()
        for q in range(2):
            wx = x + w * (0.3 + 0.4 * q)
            wy = yb + 30 + 40 * q
            on = rnd(i * 3 + q, seed + 7) < lit
            c.new_path()
            rrect(c, wx - 18, wy, 36, 48, 4)
            src(c, hexc("070609") if not on else hexc("ffb060"))
            c.fill()
            if on:
                glow(e, wx, wy + 24, 70, WARM, a=0.4)
        x += w + 10
        i += 1


# --------------------------------------------------------------------------- #
# Винтовая лестница (мир: ступени идут вправо-вверх, наклон SLOPE)
# --------------------------------------------------------------------------- #
STEP_RUN, STEP_RISE = 62.0, 38.0
SLOPE = STEP_RISE / STEP_RUN


def stair_y(x):
    return -x * SLOPE


def stairs(fr, cam, t, warm=0.0):
    cam.apply(fr)
    c, e = fr.ctx, fr.ectx
    z = cam.zoom
    x0 = cam.cx - W / 2 / z - 300
    x1 = cam.cx + W / 2 / z + 300
    y0 = cam.cy - H / 2 / z - 300
    y1 = cam.cy + H / 2 / z + 300
    cold = hexc("4a4c68")
    hot = hexc("8a5a46")
    col = tuple(lerp(a, b, warm) for a, b in zip(cold, hot))
    c.rectangle(x0, y0, x1 - x0, y1 - y0)
    c.set_source(linear(0, y1, 0, y0, [(0, shade(col, 0.6)), (1, col)]))
    c.fill()
    # кирпичная кладка изогнутой стены (ряды слегка выгнуты — круглая башня)
    src(c, alpha(INK, 0.45))
    c.set_line_width(3)
    rh = 56
    ky0 = int(math.floor(y0 / rh))
    for k in range(ky0, ky0 + int((y1 - y0) / rh) + 2):
        y = k * rh
        c.move_to(x0, y)
        xx = x0
        while xx < x1:
            c.line_to(xx, y + 10 * math.sin((xx - cam.cx) / 900))
            xx += 60
        bw = 140
        q0 = int(math.floor(x0 / bw))
        for q in range(q0, q0 + int((x1 - x0) / bw) + 2):
            x = q * bw + (70 if k % 2 else 0)
            c.move_to(x, y + 10 * math.sin((x - cam.cx) / 900))
            c.line_to(x, y + rh + 10 * math.sin((x - cam.cx) / 900))
    c.stroke()
    # бойницы с холодным светом
    for q in range(-4, 12):
        bx = q * 520 + 180
        by = stair_y(bx) - 520
        if not (x0 - 100 < bx < x1 + 100):
            continue
        c.new_path()
        rrect(c, bx - 22, by - 110, 44, 220, 22)
        src(c, hexc("0c1020"))
        c.fill()
        e.new_path()
        rrect(e, bx - 14, by - 100, 28, 200, 14)
        e.set_source_rgba(0.45, 0.6, 0.95, 0.25 * (1 - warm))
        e.fill()
        fr.add_light(bx + 80, by + 160, 420, (0.45, 0.55, 0.9), k=0.25 * (1 - warm * 0.7))
        # снежинки залетают в бойницу
        for k in range(5):
            u = (t * 0.4 + rnd(k + q * 7, 51)) % 1.0
            circle(e, bx + 10 + 160 * u, by - 60 + 120 * rnd(k + q, 52) + 60 * u, 2.2)
            e.set_source_rgba(0.8, 0.85, 1.0, 0.5 * (1 - u))
            e.fill()
    # тёплый свет сверху (Сердце)
    glow(e, cam.cx + 300, cam.cy - 1400, 1600, WARM, a=0.25 * warm)
    fr.add_light(cam.cx + 300, cam.cy - 1200, 1700, WARM, k=0.55 * warm)
    # ступени: пилообразный профиль, под ним сплошной камень
    sx0 = math.floor(x0 / STEP_RUN) * STEP_RUN
    pts = []
    x = sx0
    while x < x1 + STEP_RUN:
        y = stair_y(x)
        pts += [(x, y), (x, y - STEP_RISE)]
        x += STEP_RUN
        pts[-1] = (x - STEP_RUN, stair_y(x))
    # нормализуем: ступенька — горизонталь, затем подъём
    prof = []
    x = sx0
    while x < x1 + STEP_RUN:
        y = stair_y(x)
        prof += [(x, y), (x + STEP_RUN, y)]
        x += STEP_RUN
    c.new_path()
    c.move_to(prof[0][0], y1 + 400)
    for p in prof:
        c.line_to(*p)
    c.line_to(prof[-1][0], y1 + 400)
    c.close_path()
    c.set_source(linear(0, y0, 0, y1, [(0, shade(col, 0.95)), (1, shade(col, 0.55))]))
    ink(c, None, lw=0, wob=0.4, seed=990, keep=True)
    c.fill_preserve()
    stroke(c, lw=1.0, seed=990, wob=0)
    # кромки ступеней (протёртый камень) + снежная пыль
    for k in range(0, len(prof), 2):
        (xa, ya), (xb, yb) = prof[k], prof[k + 1]
        c.new_path()
        c.move_to(xa + 4, ya + 4)
        c.line_to(xb - 4, yb + 4)
        c.set_line_width(7)
        src(c, alpha(tuple(lerp(a, b, warm) for a, b in zip(hexc("9aa0c0"), hexc("e0a070"))), 0.85))
        c.stroke()
        c.new_path()
        c.move_to(xb, yb)
        c.line_to(xb, yb - STEP_RISE)
        c.set_line_width(3)
        src(c, alpha(INK, 0.7))
        c.stroke()


def stair_core(fr, cam, t, par=1.45):
    """Тёмный центральный столб винтовой лестницы, проплывающий на переднем плане."""
    cam.apply(fr, par=par)
    c = fr.ctx
    z = cam.zoom ** par
    x0 = cam.cx * par - W / 2 / z - 400
    x1 = cam.cx * par + W / 2 / z + 400
    for q in range(-3, 10):
        x = q * 1700 + 400
        if not (x0 < x < x1):
            continue
        yc = cam.cy * par
        c.new_path()
        c.move_to(x - 90, yc - 2000)
        c.curve_to(x - 140, yc - 600, x - 140, yc + 600, x - 90, yc + 2000)
        c.line_to(x + 90, yc + 2000)
        c.curve_to(x + 140, yc + 600, x + 140, yc - 600, x + 90, yc - 2000)
        c.close_path()
        c.set_source(linear(x - 140, 0, x + 140, 0, [(0, hexc("0c0a10")), (0.7, hexc("2a2432")), (1, hexc("100c14"))]))
        c.fill()


# --------------------------------------------------------------------------- #
# Зал Сердца (мир: пол y=0, клетка в x=0)
# --------------------------------------------------------------------------- #
HALL_CAGE = (0.0, -1020.0)
HALL_S = 2.0
OCULUS_Y = -2650


def hall(fr, cam, t, crack=0.0, patch=0.0, beam=1.0, swirl=1.0, attract=None, att_k=0.0, n=520, sky_k=1.0):
    cam.apply(fr)
    c, e = fr.ctx, fr.ectx
    z = cam.zoom
    x0 = cam.cx - W / 2 / z - 300
    x1 = cam.cx + W / 2 / z + 300
    y0 = cam.cy - H / 2 / z - 300
    y1 = cam.cy + H / 2 / z + 300
    c.rectangle(x0, y0, x1 - x0, y1 - y0)
    src(c, hexc("1a1520"))
    c.fill()
    # небо в окулюсе
    if y0 < OCULUS_Y + 200:
        with saved(c), saved(e):
            c.new_path()
            ellipse(c, 0, OCULUS_Y, 300, 90)
            c.clip()
            e.new_path()
            ellipse(e, 0, OCULUS_Y, 300, 90)
            e.clip()
            c.rectangle(-400, OCULUS_Y - 200, 800, 400)
            src(c, hexc("0a0a16"))
            c.fill()
            for q in range(14):
                circle(e, -280 + 560 * rnd(q, 3), OCULUS_Y - 80 + 160 * rnd(q, 4), 2)
                e.set_source_rgba(0.9, 0.9, 1, 0.6 * sky_k)
                e.fill()
    # задняя стена: кладка + арки с колоннами
    wall_top = OCULUS_Y + 700
    c.new_path()
    c.rectangle(x0, wall_top, x1 - x0, -wall_top)
    c.set_source(linear(0, wall_top, 0, 0, [(0, hexc("241e2c")), (1, hexc("3a3040"))]))
    c.fill()
    with clipped_rect(c, x0, wall_top, x1 - x0, -wall_top):
        src(c, alpha(INK, 0.4))
        c.set_line_width(3)
        for k in range(int(-wall_top / 60) + 1):
            y = -k * 60
            c.move_to(x0, y)
            c.line_to(x1, y)
            for q in range(int(x0 / 130) - 1, int(x1 / 130) + 2):
                x = q * 130 + (65 if k % 2 else 0)
                c.move_to(x, y)
                c.line_to(x, y - 60)
        c.stroke()
    # арки: тёмные проёмы с ночным небом
    for q in (-3, -2, -1, 1, 2, 3):
        ax = q * 560
        if not (x0 - 400 < ax < x1 + 400):
            continue
        aw, ah = 200, 760
        c.new_path()
        c.move_to(ax - aw, -120)
        c.line_to(ax - aw, -ah + aw)
        c.arc(ax, -ah + aw, aw, math.pi, 0)
        c.line_to(ax + aw, -120)
        c.close_path()
        c.set_source(linear(0, -ah, 0, -120, [(0, hexc("0c0c1a")), (1, hexc("1a1a2e"))]))
        c.fill()
        for k in range(6):
            circle(e, ax - aw * 0.8 + aw * 1.6 * rnd(k + q * 9, 7), -ah + aw * 0.4 + 400 * rnd(k + q * 9, 8), 1.6)
            e.set_source_rgba(0.85, 0.9, 1, 0.5)
            e.fill()
        # снег, залетающий в арку
        for k in range(8):
            u = (t * 0.35 + rnd(k + q * 13, 9)) % 1.0
            circle(e, ax - aw + 2 * aw * rnd(k + q, 10) + 60 * u * (1 if q < 0 else -1), -ah + 200 + 560 * u, 2.4)
            e.set_source_rgba(0.85, 0.9, 1.0, 0.4)
            e.fill()
        c.new_path()
        c.arc(ax, -ah + aw, aw + 24, math.pi, 0)
        c.set_line_width(40)
        src(c, hexc("2e2838"))
        c.stroke()
    # колонны между арками
    for q in (-3.5, -2.5, -1.5, -0.62, 0.62, 1.5, 2.5, 3.5):
        x = q * 560
        if not (x0 - 200 < x < x1 + 200):
            continue
        c.new_path()
        rrect(c, x - 70, wall_top + 300, 140, -wall_top - 300, 10)
        c.set_source(linear(x - 70, 0, x + 70, 0, [(0, hexc("2a2434")), (0.4, hexc("4a4254")), (1, hexc("1e1a26"))]))
        ink(c, None, lw=0, wob=0.4, seed=int(q * 10) + 1000, keep=True)
        c.fill_preserve()
        stroke(c, lw=1.0, seed=int(q * 10) + 1000, wob=0)
        for yy in (wall_top + 300, -60):
            c.new_path()
            rrect(c, x - 95, yy - 30, 190, 60, 8)
            ink(c, hexc("3a3246"), lw=1.0, seed=int(q * 10) + 1010, wob=0.3)
    # купол: тёмный свод с кольцом окулюса
    c.new_path()
    c.move_to(x0, wall_top + 320)
    c.curve_to(x0 + 400, OCULUS_Y + 60, -900, OCULUS_Y + 40, -300, OCULUS_Y)
    c.curve_to(-200, OCULUS_Y + 70, 200, OCULUS_Y + 70, 300, OCULUS_Y)
    c.curve_to(900, OCULUS_Y + 40, x1 - 400, OCULUS_Y + 60, x1, wall_top + 320)
    c.line_to(x1, y0 - 10)
    c.line_to(x0, y0 - 10)
    c.close_path()
    c.set_source(linear(0, OCULUS_Y - 200, 0, wall_top + 320, [(0, hexc("0e0b14")), (1, hexc("2a2232"))]))
    c.fill()
    c.new_path()
    ellipse(c, 0, OCULUS_Y, 310, 96)
    c.set_line_width(26)
    src(c, BRASS_DK)
    c.stroke()
    # нервюры купола
    src(c, alpha(INK, 0.6))
    c.set_line_width(14)
    for q in range(-4, 5):
        if q == 0:
            continue
        c.move_to(q * 300 * 0.3, OCULUS_Y + 80)
        c.curve_to(q * 250, OCULUS_Y + 300, q * 480, wall_top, q * 560, wall_top + 320)
    c.stroke()
    # пол: каменные плиты в перспективе
    c.new_path()
    c.rectangle(x0, 0, x1 - x0, y1)
    c.set_source(linear(0, 0, 0, 900, [(0, hexc("3a3040")), (1, hexc("2a2230"))]))
    c.fill()
    src(c, alpha(INK, 0.5))
    c.set_line_width(3)
    for k in range(1, 12):
        y = 40 * k * k * 0.5 + 20 * k
        c.move_to(x0, y)
        c.line_to(x1, y)
    for q in range(-30, 31):
        c.move_to(q * 120, 0)
        c.line_to(q * 120 * 3.2, 1400)
    c.stroke()
    # отблеск Сердца на полу
    glow(e, 0, 60, 1400, WARM, a=0.12)
    # цепь из света — от навершия клетки вверх, сквозь окулюс
    cx, cy = HALL_CAGE
    top = hall_cage(fr, cx, cy, HALL_S, t, swirl=swirl, crack=crack, patch=patch, attract=attract, att_k=att_k, n=n,
                    floor_y=0)
    if beam > 0:
        light_chain(fr, [top, (0, OCULUS_Y + 40), (0, OCULUS_Y - 3000)], t, k=beam, link=40)
    # цепи-растяжки клетки к полу
    for sx in (-1, 1):
        x = cx + sx * 330
        for q in range(14):
            yy = cy + 120 + q * 34
            xx = x + sx * q * 18
            c.new_path()
            ellipse(c, xx, yy, 10, 15, 0.6 * sx)
            c.set_line_width(5)
            src(c, hexc("6a5232"))
            c.stroke()
    return top


class clipped_rect:
    def __init__(self, c, x, y, w, h):
        self.c, self.r = c, (x, y, w, h)

    def __enter__(self):
        self.c.save()
        self.c.new_path()
        self.c.rectangle(*self.r)
        self.c.clip()

    def __exit__(self, *a):
        self.c.restore()


# --------------------------------------------------------------------------- #
# Мёртвое солнце в цепях (экранные координаты)
# --------------------------------------------------------------------------- #
def sun_bound(fr, t, x, y, r, wake=0.0, tight=0.0, chain_k=1.0, from_pt=None):
    blink = 0.35 * wake
    dead_sun(fr, x, y, r, t, blink=blink, crack_k=1.0 + 2.2 * wake, halo_k=1.0 + 0.6 * wake)
    e = fr.ectx
    sq = 1.0 - 0.06 * tight
    coils = ((0.35, 0.0), (-0.55, 1.1), (1.25, 2.3))
    for ci, (rot, ph) in enumerate(coils):
        R = r * (1.1 - 0.05 * tight)
        pts_front = []
        n = 64
        for i in range(n + 1):
            a = TAU * i / n
            px, py, pz = math.cos(a) * R, math.sin(a) * R * 0.32 * sq, math.sin(a)
            qx = px * math.cos(rot) - py * math.sin(rot)
            qy = px * math.sin(rot) + py * math.cos(rot)
            pts_front.append((x + qx, y + qy, pz))
        seg, segs = [], []
        for (px, py, pz) in pts_front:
            inside = math.hypot(px - x, py - y) < r * 0.98
            if pz < 0 and inside:
                if len(seg) > 1:
                    segs.append(seg)
                seg = []
            else:
                seg.append((px, py))
        if len(seg) > 1:
            segs.append(seg)
        for sgm in segs:
            light_chain(fr, sgm, t + ci, k=chain_k * (0.45 + 0.35 * tight), link=20 * r / 200, width=0.55 * r / 220, flow=0.6)
    if from_pt is not None:
        light_chain(fr, [from_pt, (x, y + r * 0.9)], t, k=0.8 * chain_k, link=26 * r / 200, width=0.7 * r / 200)
    if tight > 0:
        glow(e, x, y, r * 1.6, (1.0, 0.7, 0.35), a=0.25 * tight)


# --------------------------------------------------------------------------- #
# Макро: латунная заслонка на груди Гасителя
# --------------------------------------------------------------------------- #
def wool(fr, col=hexc("5a5862"), seed=3, t=0.0):
    c = fr.ctx
    c.rectangle(0, 0, W, H)
    c.set_source(linear(0, 0, W, H, [(0, shade(col, 1.1)), (1, shade(col, 0.7))]))
    c.fill()
    src(c, alpha(INK, 0.18))
    c.set_line_width(2)
    for q in range(140):
        x = rnd(q, seed) * W
        y = rnd(q, seed + 1) * H
        c.move_to(x, y)
        c.line_to(x + 30, y + 60)
    c.stroke()
    # складки
    for q in range(5):
        x = 80 + q * 230
        c.new_path()
        c.move_to(x, -50)
        c.curve_to(x + 60, 600, x - 40, 1300, x + 30, H + 50)
        c.set_line_width(60)
        src(c, alpha(INK, 0.12))
        c.stroke()


def shutter_macro(fr, t, open_k=0.0, key_k=0.0, key_turn=0.0, thread_k=0.0, cx=540, cy=900, R=290):
    c, e = fr.ctx, fr.ectx
    wool(fr)
    # ряд пуговиц слева
    for q in range(5):
        circle(c, 120, 150 + q * 400, 34)
        c.set_source(radial(110, 140 + q * 400, 40, [(0, shade(BRASS, 1.2)), (1, BRASS_DK)]))
        ink(c, None, lw=0, wob=0.2, seed=1100 + q, keep=True)
        c.fill_preserve()
        stroke(c, lw=0.9, wob=0, seed=1100 + q)
    # пустота за заслонкой
    if open_k > 0:
        with saved(c):
            circle(c, cx, cy, R)
            c.clip()
            c.set_source(radial(cx, cy, R, [(0, hexc("000000")), (0.7, hexc("04050a")), (1, hexc("1a2030"))]))
            c.paint()
        # иней по кромке
        for q in range(90):
            a = TAU * rnd(q, 61)
            rr = R * (0.8 + 0.2 * rnd(q, 62))
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            L = 10 + 26 * rnd(q, 63)
            e.new_path()
            for k in range(3):
                b = a + math.pi + (k - 1) * 0.6
                e.move_to(x, y)
                e.line_to(x + math.cos(b) * L, y + math.sin(b) * L)
            e.set_line_width(2)
            e.set_source_rgba(0.75, 0.88, 1.0, 0.45 * open_k)
            e.stroke()
        # холодный пар выползает
        for q in range(14):
            u = (t * 0.25 + rnd(q, 64)) % 1.0
            x = cx + (rnd(q, 65) - 0.5) * R * 1.4 + 80 * u
            y = cy + (rnd(q, 66) - 0.5) * R * 1.2 - 220 * u
            glow(e, x, y, 60 + 80 * u, (0.6, 0.7, 0.9), a=0.08 * open_k * math.sin(math.pi * u))
    # латунная оправа
    c.new_path()
    circle(c, cx, cy, R + 70)
    circle(c, cx, cy, R)
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.set_source(radial(cx - 60, cy - 60, R + 90, [(0, shade(BRASS, 1.25)), (0.7, BRASS), (1, BRASS_DK)]))
    c.fill()
    c.set_fill_rule(cairo.FILL_RULE_WINDING)
    for rr in (R + 70, R):
        c.new_path()
        circle(c, cx, cy, rr)
        stroke(c, lw=1.2, seed=int(rr), wob=0.3)
    for q in range(12):
        a = TAU * q / 12 + 0.13
        x, y = cx + math.cos(a) * (R + 35), cy + math.sin(a) * (R + 35)
        circle(c, x, y, 11)
        c.set_source(radial(x - 3, y - 3, 12, [(0, shade(BRASS, 1.4)), (1, BRASS_DK)]))
        c.fill()
        circle(c, x, y, 11)
        stroke(c, lw=0.6, seed=q + 1200, wob=0)
    # копоть/потёки
    for q in range(6):
        x = cx - R + 2 * R * rnd(q, 70)
        c.new_path()
        c.move_to(x, cy + R + 40)
        c.curve_to(x + 6, cy + R + 140, x - 4, cy + R + 200, x + 2, cy + R + 260 + 60 * rnd(q, 71))
        c.set_line_width(8 + 10 * rnd(q, 72))
        src(c, alpha(hexc("1a1410"), 0.4))
        c.stroke()
    # сама заслонка: поворачивается на петле слева
    ang = open_k * 1.45
    sx = math.cos(ang)
    hx = cx - R
    if sx > 0.02:
        with saved(c):
            c.translate(hx, cy)
            c.scale(sx, 1)
            c.translate(R, 0)
            c.new_path()
            circle(c, 0, 0, R - 6)
            inner = open_k > 0.55
            if inner:
                c.set_source(radial(0, 0, R, [(0, hexc("5a4220")), (1, hexc("2a1c0c"))]))
            else:
                c.set_source(radial(-70, -70, R * 1.1, [(0, shade(BRASS, 1.3)), (0.6, BRASS), (1, BRASS_DK)]))
            c.fill()
            circle(c, 0, 0, R - 6)
            stroke(c, lw=1.3, seed=1300, wob=0.2)
            if not inner:
                # перечёркнутый знак пламени
                c.new_path()
                c.move_to(0, -150)
                c.curve_to(70, -70, 60, 20, 0, 50)
                c.curve_to(-60, 20, -70, -70, 0, -150)
                c.set_line_width(10)
                src(c, alpha(BRASS_DK, 0.9))
                c.stroke()
                c.move_to(-110, -150)
                c.line_to(110, 60)
                c.stroke()
                # замочная скважина
                circle(c, 0, 100, 26)
                src(c, INK)
                c.fill()
                c.move_to(-14, 108)
                c.line_to(14, 108)
                c.line_to(10, 180)
                c.line_to(-10, 180)
                c.close_path()
                c.fill()
            else:
                for q in range(3):
                    c.new_path()
                    c.move_to(-R * 0.6, -80 + q * 80)
                    c.line_to(R * 0.6, -80 + q * 80)
                    c.set_line_width(6)
                    src(c, alpha(INK, 0.4))
                    c.stroke()
        # петля
        for yy in (cy - 120, cy + 120):
            c.new_path()
            rrect(c, hx - 30, yy - 34, 60, 68, 12)
            ink(c, BRASS_DK, lw=1.0, seed=int(yy), wob=0.2)
    # ключ в чёрной перчатке: головка ключа у скважины, поворачивается в плоскости кадра
    if key_k > 0:
        kx, ky = cx, cy + 100
        slide = (1 - key_k)
        ox, oy = kx + 520 * slide, ky + 700 * slide
        ang = key_turn * math.pi / 2
        # предплечье в рукаве шинели
        c.new_path()
        c.move_to(ox + 700, oy + 1300)
        c.curve_to(ox + 520, oy + 700, ox + 330, oy + 380, ox + 150, oy + 220)
        c.line_to(ox + 20, oy + 330)
        c.curve_to(ox + 220, oy + 560, ox + 330, oy + 900, ox + 420, oy + 1400)
        c.close_path()
        c.set_source(linear(ox, oy, ox + 600, oy + 1200, [(0, hexc("3a3842")), (1, hexc("1a181e"))]))
        ink(c, None, lw=0, wob=0.6, seed=1405, keep=True)
        c.fill_preserve()
        stroke(c, lw=1.1, wob=0, seed=1405)
        # головка ключа (плоская, с отверстием) — поворачивается
        with saved(c):
            c.translate(ox, oy)
            c.rotate(ang)
            c.new_path()
            rrect(c, -14, -14, 28, 60, 8)
            c.set_source(linear(-14, 0, 14, 0, [(0, shade(BRASS, 1.3)), (1, BRASS_DK)]))
            c.fill()
            c.new_path()
            ellipse(c, 0, 90, 70, 48)
            ellipse(c, 0, 92, 26, 16)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            c.set_source(radial(-15, 75, 80, [(0, shade(BRASS, 1.4)), (1, BRASS_DK)]))
            c.fill()
            c.set_fill_rule(cairo.FILL_RULE_WINDING)
            c.new_path()
            ellipse(c, 0, 90, 70, 48)
            stroke(c, lw=0.9, wob=0, seed=1406)
        # кулак в перчатке: большой палец сверху на головке, указательный снизу
        with saved(c):
            c.translate(ox, oy)
            c.rotate(ang * 0.8)
            c.scale(1.5, 1.5)
            c.new_path()
            ellipse(c, 120, 150, 120, 98, -0.6)
            c.set_source(linear(20, 60, 220, 240, [(0, hexc("2e2a2c")), (1, hexc("0e0c0e"))]))
            ink(c, None, lw=0, wob=0.5, seed=1407, keep=True)
            c.fill_preserve()
            stroke(c, lw=1.1, wob=0, seed=1407)
            # большой палец
            c.new_path()
            spline(c, [(70, 70), (20, 60), (-20, 70), (-28, 100), (10, 112), (70, 112)], closed=True, n=6)
            ink(c, hexc("242022"), lw=1.0, seed=1408, wob=0.4)
            # костяшки
            for q in range(4):
                c.new_path()
                c.move_to(90 + q * 34, 70 + q * 26)
                c.curve_to(120 + q * 34, 80 + q * 26, 130 + q * 34, 100 + q * 26, 128 + q * 34, 120 + q * 26)
                c.set_line_width(3)
                src(c, alpha(hexc("4a4448"), 0.9))
                c.stroke()
            # шов перчатки
            c.new_path()
            c.move_to(200, 70)
            c.curve_to(240, 150, 230, 220, 180, 250)
            c.set_line_width(3)
            src(c, alpha(hexc("4a4448"), 0.7))
            c.stroke()
    # нить к Сердцу
    if thread_k > 0:
        L = thread_k
        pts = []
        for i in range(30):
            u = i / 29 * L
            x = cx + u * 900
            y = cy - u * 1300 + 18 * math.sin(u * 9 + t * 4) * u
            pts.append((x, y))
        for wdt, a in ((16, 0.12), (6, 0.35), (2.5, 0.95)):
            e.new_path()
            e.move_to(*pts[0])
            for p in pts[1:]:
                e.line_to(*p)
            e.set_line_width(wdt)
            e.set_source_rgba(1.0, 0.75, 0.38, a)
            e.stroke()
        glow(e, cx, cy, 50, (1.0, 0.75, 0.4), a=0.7 * thread_k)
        fr.add_light(cx, cy, 500, WARM, k=0.25 * thread_k)


# --------------------------------------------------------------------------- #
# Клеймо мастера на латунном поясе клетки (макро)
# --------------------------------------------------------------------------- #
def maker_plate(fr, t, glint=0.5, reveal=1.0):
    c, e = fr.ctx, fr.ectx
    c.rectangle(0, 0, W, H)
    c.set_source(linear(0, 0, 0, H, [(0, hexc("2a2232")), (1, hexc("15111a"))]))
    c.fill()
    # латунная полоса во весь кадр
    y0, y1 = 560, 1360
    c.new_path()
    c.rectangle(-20, y0, W + 40, y1 - y0)
    c.set_source(linear(0, y0, 0, y1, [(0, shade(BRASS, 1.25)), (0.3, BRASS), (0.85, shade(BRASS, 0.75)),
                                         (1, BRASS_DK)]))
    c.fill()
    for yy in (y0, y1):
        c.new_path()
        c.move_to(-20, yy)
        c.line_to(W + 20, yy)
        stroke(c, lw=1.3, seed=yy, wob=0.2)
    for q in range(6):
        for yy in (y0 + 50, y1 - 50):
            x = 70 + q * 188
            circle(c, x, yy, 18)
            c.set_source(radial(x - 5, yy - 5, 20, [(0, shade(BRASS, 1.45)), (1, BRASS_DK)]))
            c.fill()
            circle(c, x, yy, 18)
            stroke(c, lw=0.6, seed=q + yy, wob=0)
    # гравировка: завиток (как в стеклянном глазу отца) и надпись
    sx, sy = 540, 820
    c.new_path()
    for i in range(160):
        a = i / 159 * TAU * 2.6
        rr = 8 + 26 * a
        x, y = sx + math.cos(a) * rr * 0.55, sy + math.sin(a) * rr * 0.55
        (c.move_to if i == 0 else c.line_to)(x, y)
    c.set_line_width(9)
    src(c, alpha(hexc("3a2408"), 0.9 * reveal))
    c.stroke()
    circle(c, sx, sy, 150)
    c.set_line_width(8)
    c.stroke()
    for txt, y, size in (("МАСТЕР-СТЕКЛОДУВ", 1080, 62), ("ГОРДЕЙ", 1200, 96)):
        c.new_path()
        text_path(c, txt, W / 2, y, size, font="Liberation Serif", spacing=8)
        src(c, alpha(hexc("3a2408"), 0.9 * reveal))
        c.fill()
        with saved(c):
            c.translate(-2, -3)
            c.new_path()
            text_path(c, txt, W / 2, y, size, font="Liberation Serif", spacing=8)
            src(c, alpha(shade(BRASS, 1.5), 0.35 * reveal))
            c.fill()
    # блик, скользящий по латуни
    gx = lerp(-300, W + 300, glint)
    g = cairo.LinearGradient(gx - 160, 0, gx + 160, 0)
    g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0)
    g.add_color_stop_rgba(0.5, 1, 0.9, 0.6, 0.35)
    g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
    e.rectangle(0, y0, W, y1 - y0)
    e.set_source(g)
    e.fill()
    # стекло клетки сверху: свет искр
    c.new_path()
    c.rectangle(0, 0, W, y0)
    c.set_source(linear(0, 0, 0, y0, [(0, hexc("f0a850")), (1, hexc("8a4a20"))]))
    c.fill()
    for i in range(60):
        x = (rnd(i, 81) * W + t * 120 * (rnd(i, 82) - 0.5)) % W
        y = (rnd(i, 83) * y0 * 0.95 + 40 * math.sin(t * 2 + i)) % y0
        circle(e, x, y, 3 + 4 * rnd(i, 84))
        e.set_source_rgba(1, 0.9, 0.6, 0.8)
        e.fill()
        if i % 5 == 0:
            glow(e, x, y, 40, WARM, a=0.3)
    glow(e, 540, 200, 900, WARM, a=0.35)
    fr.add_light(540, 300, 1600, WARM, k=0.75)
