"""
Фоны части 2: дверь мастерской (ночь, метель), подпол (вид сквозь щель в досках), старый ледяной водосток,
Стена снаружи, равнина Погасших на уровне земли.
"""
from __future__ import annotations

import math

import cairo

from core import (INK, TAU, H, W, alpha, circle, clamp, clipped, ellipse, fbm1, glow, hexc, ink, lerp, linear, mix,
                  noise1, occlude, poly, radial, rnd, rrect, saved, shade, smooth, spline, src, stroke, tube)
from bg import SNOW, WIN_WARM, Cam, dead_sun, ident, sky

FIRE = (1.0, 0.55, 0.22)


# --------------------------------------------------------------------------- #
# Дверь мастерской изнутри
# --------------------------------------------------------------------------- #
DOOR = dict(x0=300, x1=780, top=430, bot=1720)


def plank_wall(c, x0, y0, x1, y1, col=hexc("4a3428"), seed=0):
    c.set_source(linear(0, y0, 0, y1, [(0, shade(col, 0.8)), (1, col)]))
    c.rectangle(x0, y0, x1 - x0, y1 - y0)
    c.fill()
    src(c, alpha(INK, 0.55))
    c.set_line_width(3)
    k = 0
    x = x0
    while x < x1:
        c.move_to(x, y0)
        c.line_to(x + 3, y1)
        x += 90 + 20 * rnd(k, seed)
        k += 1
    c.stroke()
    src(c, alpha(hexc("1a100c"), 0.35))
    for q in range(int((x1 - x0) * (y1 - y0) / 12000)):
        ellipse(c, x0 + (x1 - x0) * rnd(q, seed + 1), y0 + (y1 - y0) * rnd(q, seed + 2), 7, 3)
        c.fill()


def door_outside(fr, t, snow_k=1.0):
    """Ночная улица за дверным проёмом (рисуется под створкой)."""
    c, e = fr.ctx, fr.ectx
    d = DOOR
    c.set_source(linear(0, d["top"], 0, d["bot"], [(0, hexc("161a30")), (0.55, hexc("2a3250")), (1, hexc("8a92b0"))]))
    c.rectangle(d["x0"], d["top"], d["x1"] - d["x0"], d["bot"] - d["top"])
    c.fill()
    # дома напротив
    for k in range(3):
        x = d["x0"] - 60 + k * 230
        h = 520 + 160 * rnd(k, 3)
        c.new_path()
        poly(c, [(x, d["bot"] - 260), (x, d["bot"] - 260 - h), (x + 105, d["bot"] - 330 - h), (x + 210, d["bot"] - 260 - h),
                 (x + 210, d["bot"] - 260)])
        src(c, hexc("232338"))
        c.fill()
        if k != 1:
            c.rectangle(x + 70, d["bot"] - 220 - h * 0.6, 50, 70)
            src(c, hexc("d89048"))
            c.fill()
            glow(e, x + 95, d["bot"] - 185 - h * 0.6, 90, WIN_WARM, a=0.45)
    c.rectangle(d["x0"], d["bot"] - 260, d["x1"] - d["x0"], 260)
    c.set_source(linear(0, d["bot"] - 260, 0, d["bot"], [(0, hexc("7a82a0")), (1, hexc("b8c0d6"))]))
    c.fill()
    # метель в проёме
    for i in range(int(140 * snow_k)):
        px = d["x0"] + ((rnd(i, 11) * 600 + t * (260 + 140 * rnd(i, 12))) % 600) - 60
        py = d["top"] + ((rnd(i, 13) * 1400 + t * (120 + 80 * rnd(i, 14))) % 1400)
        circle(c, px, py, 2 + 3 * rnd(i, 15))
        src(c, (0.88, 0.9, 0.95, 0.85))
        c.fill()


def door_frame(fr, t, open_k):
    """Створка (на петлях слева) и косяк. open_k 0 — закрыта, 1 — распахнута к зрителю."""
    c = fr.ctx
    d = DOOR
    dw = d["x1"] - d["x0"]
    a = open_k * 1.25
    w = dw * math.cos(a)
    grow = math.sin(a) * 90
    if open_k > 0.01:
        leaf = [(d["x0"], d["top"]), (d["x0"] - w * 0.04 + w * (1 if a < 1.5 else -1), d["top"] - grow),
                (d["x0"] + w, d["bot"] + grow), (d["x0"], d["bot"])]
        leaf[1] = (d["x0"] + w, d["top"] - grow)
    else:
        leaf = [(d["x0"], d["top"]), (d["x1"], d["top"]), (d["x1"], d["bot"]), (d["x0"], d["bot"])]

    def lpath(cc):
        poly(cc, leaf)

    c.new_path()
    lpath(c)
    src(c, hexc("5a3a24"))
    c.fill()
    with clipped(c, lpath):
        src(c, alpha(INK, 0.6))
        c.set_line_width(4)
        for k in range(1, 5):
            u = k / 5
            c.move_to(lerp(leaf[0][0], leaf[1][0], u), lerp(leaf[0][1], leaf[1][1], u))
            c.line_to(lerp(leaf[3][0], leaf[2][0], u), lerp(leaf[3][1], leaf[2][1], u))
        c.stroke()
        # железные полосы
        for v in (0.18, 0.5, 0.82):
            c.new_path()
            c.move_to(lerp(leaf[0][0], leaf[3][0], v), lerp(leaf[0][1], leaf[3][1], v) - 18)
            c.line_to(lerp(leaf[1][0], leaf[2][0], v), lerp(leaf[1][1], leaf[2][1], v) - 18)
            c.line_to(lerp(leaf[1][0], leaf[2][0], v), lerp(leaf[1][1], leaf[2][1], v) + 18)
            c.line_to(lerp(leaf[0][0], leaf[3][0], v), lerp(leaf[0][1], leaf[3][1], v) + 18)
            c.close_path()
            src(c, hexc("3a3a40"))
            c.fill()
            for k in range(4):
                u = 0.1 + 0.27 * k
                circle(c, lerp(lerp(leaf[0][0], leaf[3][0], v), lerp(leaf[1][0], leaf[2][0], v), u),
                       lerp(lerp(leaf[0][1], leaf[3][1], v), lerp(leaf[1][1], leaf[2][1], v), u), 7)
                src(c, hexc("6a6a72"))
                c.fill()
    c.new_path()
    lpath(c)
    stroke(c, lw=1.2, seed=5)
    # кольцо-ручка
    hx = lerp(leaf[0][0], leaf[1][0], 0.85)
    hy = lerp(lerp(leaf[0][1], leaf[3][1], 0.55), lerp(leaf[1][1], leaf[2][1], 0.55), 0.85)
    c.new_path()
    c.arc(hx, hy + 20, 22, 0, TAU)
    src(c, hexc("8a8a92"))
    c.set_line_width(7)
    c.stroke()
    # косяк
    for (x, y, ww, hh) in ((d["x0"] - 60, d["top"] - 70, 60, d["bot"] - d["top"] + 70),
                           (d["x1"], d["top"] - 70, 60, d["bot"] - d["top"] + 70),
                           (d["x0"] - 80, d["top"] - 110, dw + 160, 70)):
        c.new_path()
        rrect(c, x, y, ww, hh, 6)
        ink(c, hexc("3a2418"), lw=1.1, seed=int(x))
    # порог
    c.new_path()
    rrect(c, d["x0"] - 70, d["bot"] - 6, dw + 140, 34, 6)
    ink(c, hexc("2a1a12"), lw=1.0, seed=9)


def workshop_door_bg(fr, t):
    """Стена мастерской с дверью: доски, полка, крюки, тёплый свет печи слева."""
    c = fr.ctx
    plank_wall(c, -400, -200, 1500, 1730, seed=3)
    # пол
    c.set_source(linear(0, 1720, 0, 2300, [(0, hexc("4a3428")), (1, hexc("24180f"))]))
    c.rectangle(-400, 1720, 1900, 800)
    c.fill()
    src(c, alpha(INK, 0.5))
    c.set_line_width(2.5)
    for k in range(8):
        y = 1730 + k * k * 9
        c.move_to(-400, y)
        c.line_to(1500, y)
    c.stroke()
    # полка с бутылями у двери
    c.new_path()
    rrect(c, 820, 700, 300, 22, 4)
    ink(c, hexc("6a4a32"), lw=1.0, seed=31)
    for q in range(4):
        x = 840 + q * 68
        col = [hexc("4aa088"), hexc("c88a30"), hexc("4a6ab0"), hexc("8a4a9a")][q]
        c.new_path()
        rrect(c, x, 600 - 30 * (q % 2), 44, 100 + 30 * (q % 2), 10)
        c.set_source(linear(x, 0, x + 44, 0, [(0, alpha(shade(col, 0.6), 0.9)), (0.4, alpha(shade(col, 1.3), 0.8)),
                                              (1, alpha(shade(col, 0.5), 0.9))]))
        ink(c, None, lw=0, wob=0.3, seed=40 + q, keep=True)
        c.fill_preserve()
        stroke(c, lw=0.8, wob=0, seed=40 + q)
    # тулуп на крюке
    c.new_path()
    spline(c, [(-60, 560), (40, 520), (110, 620), (130, 1120), (-80, 1140), (-120, 700)], closed=True, n=4)
    ink(c, hexc("6a4a3a"), lw=1.0, seed=50)


def floorboards(fr, gaps, t, light_k=1.0):
    """Подпол: доски пола сверху, свет пробивается сквозь щели. gaps — список (y, h)."""
    c, e = fr.ctx, fr.ectx
    c.save()
    c.identity_matrix()
    c.new_path()
    c.rectangle(-10, -10, W + 20, H + 20)
    for (y, h) in gaps:
        c.rectangle(-10, y, W + 20, h)
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.set_source(linear(0, 0, 0, H, [(0, hexc("1a110c")), (1, hexc("0c0806"))]))
    c.fill()
    c.set_fill_rule(cairo.FILL_RULE_WINDING)
    # волокна дерева
    src(c, alpha(hexc("2a1c14"), 0.8))
    c.set_line_width(2)
    for q in range(60):
        y = H * rnd(q, 5)
        if any(gy - 4 < y < gy + gh + 4 for gy, gh in gaps):
            continue
        c.move_to(-10, y)
        c.curve_to(W * 0.3, y + 6 * math.sin(q), W * 0.7, y - 6 * math.sin(q * 1.3), W + 10, y + 3)
    c.stroke()
    # торцы досок
    for (y, h) in gaps:
        c.rectangle(-10, y - 6, W + 20, 6)
        c.rectangle(-10, y + h, W + 20, 6)
    src(c, hexc("3a281c"))
    c.fill()
    c.restore()
    e.save()
    e.identity_matrix()
    occlude(e, lambda cc: (cc.rectangle(-10, -10, W + 20, H + 20),) + tuple(cc.rectangle(-10, y, W + 20, h) for y, h in gaps),
            even_odd=True)
    # пылинки в лучах
    for (y, h) in gaps:
        for q in range(14):
            px = (rnd(q, int(y)) * W + t * 20 * (rnd(q, 7) - 0.5)) % W
            py = y + h * 0.5 + 90 * (rnd(q, 8) - 0.2) + 25 * math.sin(t + q)
            circle(e, px, py, 1.6)
            e.set_source_rgba(1, 0.8, 0.5, 0.45 * light_k)
            e.fill()
        g = cairo.LinearGradient(0, y, 0, y + 260)
        g.add_color_stop_rgba(0, 1, 0.65, 0.3, 0.22 * light_k)
        g.add_color_stop_rgba(1, 1, 0.65, 0.3, 0)
        e.set_source(g)
        e.rectangle(0, y + h, W, 260)
        e.fill()
    e.restore()


# --------------------------------------------------------------------------- #
# Старый водосток (вид сбоку): низкая каменная труба, лёд, сосульки, решётка в конце
# --------------------------------------------------------------------------- #
TUNNEL_END = 2300


def tunnel(fr, cam, t, grate_open=0.0):
    cam.apply(fr)
    c, e = fr.ctx, fr.ectx
    z = cam.zoom
    xmin = cam.cx - W / 2 / z - 200
    xmax = cam.cx + W / 2 / z + 200
    top, floor = -640, 40
    # чернота за пределами трубы
    c.set_source_rgb(0.02, 0.02, 0.03)
    c.rectangle(xmin, -3000, xmax - xmin, 6000)
    c.fill()
    # задняя стенка трубы: изогнутые ряды камней
    c.new_path()
    c.rectangle(xmin, top, min(xmax, TUNNEL_END) - xmin, floor - top)
    c.set_source(linear(0, top, 0, floor, [(0, hexc("2a2c34")), (0.5, hexc("3e3e48")), (1, hexc("2a2a30"))]))
    c.fill()
    with clipped(c, lambda cc: cc.rectangle(xmin, top, min(xmax, TUNNEL_END) - xmin, floor - top)):
        src(c, alpha(INK, 0.7))
        c.set_line_width(3)
        for k in range(9):
            y = top + k * 85
            c.move_to(xmin, y)
            c.line_to(xmax, y + 4)
            for q in range(int((xmax - xmin) / 130) + 2):
                x = math.floor(xmin / 130) * 130 + q * 130 + (65 if k % 2 else 0)
                c.move_to(x, y)
                c.line_to(x, y + 85)
        c.stroke()
        # мох и иней
        for q in range(int((xmax - xmin) / 40)):
            x = math.floor(xmin / 40) * 40 + q * 40
            if rnd(int(x), 3) < 0.5:
                c.set_source(radial(x, top + 40 + 600 * rnd(int(x), 4), 70, [(0, (0.75, 0.85, 0.95, 0.25)), (1, (0.75, 0.85, 0.95, 0))]))
                c.paint()
        # потёки воды
        src(c, alpha(hexc("6a7a8a"), 0.5))
        c.set_line_width(4)
        for q in range(int((xmax - xmin) / 220) + 2):
            x = math.floor(xmin / 220) * 220 + q * 220 + 40
            c.move_to(x, top)
            c.curve_to(x + 8, top + 200, x - 6, top + 400, x + 4, floor - 40)
        c.stroke()
    # объём трубы: темнее у свода и у пола
    c.set_source(linear(0, top, 0, floor, [(0, (0, 0, 0, 0.7)), (0.25, (0, 0, 0, 0.15)), (0.6, (0, 0, 0, 0.0)),
                                           (1, (0, 0, 0, 0.55))]))
    c.rectangle(xmin, top, min(xmax, TUNNEL_END) - xmin, floor - top)
    c.fill()
    # свод (потолок) — тёмная арка с сосульками
    c.new_path()
    c.rectangle(xmin, top - 600, xmax - xmin, 600)
    src(c, hexc("16161c"))
    c.fill()
    for q in range(int((xmax - xmin) / 46) + 2):
        x = math.floor(xmin / 46) * 46 + q * 46
        L = 30 + 110 * rnd(int(x), 9) ** 2
        if x > TUNNEL_END:
            continue
        c.new_path()
        c.move_to(x - 9, top - 2)
        c.line_to(x + 9, top - 2)
        c.line_to(x + 1, top + L)
        c.close_path()
        ink(c, hexc("b8cce0"), lw=0.6, seed=int(x), wob=0.3)
        # капля
        ph = (t * (0.4 + 0.5 * rnd(int(x), 10)) + rnd(int(x), 11)) % 1.0
        if rnd(int(x), 12) < 0.35:
            dy = top + L + ph * ph * (floor - top - L)
            circle(c, x + 1, dy, 4)
            src(c, (0.8, 0.9, 1, 0.8))
            c.fill()
    # ледяное дно трубы (узкая полоса), под ним — тёмный камень
    c.new_path()
    c.rectangle(xmin, floor, xmax - xmin, 900)
    c.set_source(linear(0, floor, 0, floor + 160, [(0, hexc("7a90a8")), (0.35, hexc("3a4658")), (1, hexc("0c0c10"))]))
    c.fill()
    src(c, alpha((1, 1, 1), 0.25))
    c.set_line_width(2)
    for q in range(int((xmax - xmin) / 160) + 2):
        x = math.floor(xmin / 160) * 160 + q * 160
        c.move_to(x, floor + 20)
        c.line_to(x + 90, floor + 70)
    c.stroke()
    # конец трубы: решётка и бледный туман снаружи
    if xmax > TUNNEL_END - 100:
        c.new_path()
        c.rectangle(TUNNEL_END, top, 1200, floor - top + 400)
        c.set_source(linear(TUNNEL_END, 0, TUNNEL_END + 900, 0, [(0, hexc("8a96b0")), (1, hexc("c8d0e0"))]))
        c.fill()
        glow(e, TUNNEL_END + 200, (top + floor) / 2, 900, (0.6, 0.7, 0.9), a=0.35)
        glow(fr.lctx, TUNNEL_END + 100, (top + floor) / 2, 1400, (0.55, 0.65, 0.85), a=0.6)
        # решётка, распахивается наружу
        with saved(c):
            c.translate(TUNNEL_END, top)
            c.scale(1 - 0.85 * grate_open, 1)
            for k in range(7):
                c.rectangle(6, k * 110, 14, 30)
            c.rectangle(0, 0, 26, floor - top)
            src(c, hexc("2a2a30"))
            c.fill()
            for k in range(6):
                c.rectangle(0, 40 + k * 120, 120, 12)
            for k in range(3):
                c.rectangle(k * 50, 0, 12, floor - top)
            src(c, hexc("3a3a44"))
            c.fill()
        # обод трубы
        c.new_path()
        c.rectangle(TUNNEL_END - 40, top - 600, 60, floor - top + 1000)
        src(c, hexc("1e1e24"))
        c.fill()


# --------------------------------------------------------------------------- #
# Стена снаружи
# --------------------------------------------------------------------------- #
def wall_outside(fr, cam, t, sun=True):
    cam.apply(fr)
    c, e = fr.ctx, fr.ectx
    sky(fr, -2800, -1300, top=hexc("06070f"), mid=hexc("141428"), hor=hexc("2e2236"), stars=0.9, t=t, x0=-1500,
        x1=2600, seed=31)
    if sun:
        dead_sun(fr, 780, -2350, 210, t, halo_k=1.1)
    top = -1500
    # стена
    c.new_path()
    c.rectangle(-1500, top, 4100, 1500 + 40)
    c.set_source(linear(0, top, 0, 0, [(0, hexc("3a3846")), (1, hexc("26242e"))]))
    c.fill()
    with clipped(c, lambda cc: cc.rectangle(-1500, top, 4100, 1540)):
        src(c, alpha(INK, 0.55))
        c.set_line_width(3)
        for k in range(26):
            y = top + k * 60
            c.move_to(-1500, y)
            c.line_to(2600, y)
            for q in range(34):
                x = -1500 + q * 125 + (62 if k % 2 else 0)
                c.move_to(x, y)
                c.line_to(x, y + 60)
        c.stroke()
        # потёки льда и иней
        for q in range(12):
            x = -1200 + q * 330 + 80 * rnd(q, 3)
            c.set_source(linear(0, top, 0, 0, [(0, (0.75, 0.85, 0.95, 0.0)), (0.5, (0.75, 0.85, 0.95, 0.18)), (1, (0.75, 0.85, 0.95, 0.05))]))
            c.rectangle(x, top, 30 + 40 * rnd(q, 4), 1500)
            c.fill()
        c.set_source(linear(0, -260, 0, 0, [(0, (0.6, 0.65, 0.8, 0)), (1, (0.6, 0.65, 0.8, 0.35))]))
        c.paint()
    # зубцы и башни
    for q in range(-6, 15):
        x = q * 240
        c.new_path()
        poly(c, [(x, top + 4), (x, top - 120), (x + 140, top - 120), (x + 140, top + 4)])
        ink(c, hexc("34303e"), lw=1.0, seed=q)
        c.new_path()
        rrect(c, x - 6, top - 134, 152, 20, 8)
        src(c, SNOW)
        c.fill()
    for k, xx in enumerate((-200, 1300)):
        c.new_path()
        poly(c, [(xx - 90, top + 10), (xx - 80, top - 420), (xx + 80, top - 420), (xx + 90, top + 10)])
        ink(c, hexc("302c3a"), lw=1.1, seed=70 + k)
        c.new_path()
        poly(c, [(xx - 110, top - 410), (xx, top - 600), (xx + 110, top - 410)])
        ink(c, hexc("24202c"), lw=1.1, seed=72 + k)
        c.new_path()
        rrect(c, xx - 40, top - 380, 80, 110, 36)
        src(c, hexc("0c0a12"))
        c.fill()
        glow(e, xx, top - 300, 160, WIN_WARM, a=0.55)
        # дозорный на башне
        circle(e, xx + 30, top - 440, 5)
        e.set_source_rgba(1, 0.8, 0.5, 0.9)
        e.fill()
        glow(e, xx + 30, top - 440, 60, WIN_WARM, a=0.4)
    # арка водостока у подножия
    ax, aw, ah = 540, 260, 300
    c.new_path()
    c.move_to(ax - aw / 2, 0)
    c.line_to(ax - aw / 2, -ah + aw / 2)
    c.arc(ax, -ah + aw / 2, aw / 2, math.pi, 0)
    c.line_to(ax + aw / 2, 0)
    c.close_path()
    src(c, hexc("08080c"))
    c.fill()
    c.new_path()
    c.arc(ax, -ah + aw / 2, aw / 2 + 30, math.pi, 0)
    c.set_line_width(50)
    src(c, hexc("3e3a48"))
    c.stroke()
    # сорванная решётка
    with saved(c):
        c.translate(ax + aw / 2 + 30, -10)
        c.rotate(1.25)
        for k in range(5):
            c.rectangle(k * 46, -4, 12, 230)
        c.rectangle(0, 40, 200, 12)
        c.rectangle(0, 160, 200, 12)
        src(c, hexc("2a2a32"))
        c.fill()
    # ледяной язык из трубы
    c.new_path()
    c.move_to(ax - aw / 2 + 20, -10)
    c.curve_to(ax - 160, 120, ax + 160, 140, ax + aw / 2 - 20, -10)
    src(c, (0.7, 0.82, 0.95, 0.8))
    c.fill()
    # равнина снега
    c.new_path()
    c.rectangle(-1500, 0, 4100, 2600)
    c.set_source(linear(0, 0, 0, 1400, [(0, hexc("6a7090")), (0.4, hexc("9aa2be")), (1, hexc("c6cde0"))]))
    c.fill()
    # сухая трава из-под снега
    src(c, alpha(hexc("3a3428"), 0.8))
    c.set_line_width(3)
    for q in range(80):
        x = -900 + 2900 * rnd(q, 81)
        y = 60 + 1300 * rnd(q, 82)
        hh = 20 + 50 * rnd(q, 83) * (y / 1300 + 0.4)
        for k in range(3):
            c.move_to(x + k * 6, y)
            c.line_to(x + k * 6 + (k - 1) * hh * 0.3, y - hh)
    c.stroke()


# --------------------------------------------------------------------------- #
# Равнина Погасших на уровне земли
# --------------------------------------------------------------------------- #
HZ = 820          # горизонт в экранных координатах (кадр без камеры)


def plain_ground(fr, t, sun_x=760, sun_y=300, sun_r=140, wall_left=False, cam_x=0.0):
    """Экранные координаты: небо, горы, равнина. cam_x — параллакс для съёмки с ведением."""
    ident(fr)
    c, e = fr.ctx, fr.ectx
    sky(fr, 0, HZ, top=hexc("05060d"), mid=hexc("131325"), hor=hexc("30233a"), stars=1.0, t=t, x0=-200, x1=W + 200,
        seed=41)
    dead_sun(fr, sun_x - cam_x * 0.02, sun_y, sun_r, t, halo_k=1.0)
    for layer, (col, amp, par) in enumerate(((hexc("1c1a2a"), 160, 0.08), (hexc("15141f"), 100, 0.15))):
        pts = [(-100, HZ + 40)]
        for i in range(30):
            x = -100 + i * 45
            gx = x + cam_x * par
            y = HZ - 15 - amp * (0.5 + 0.5 * fbm1(gx * 0.004, 50 + layer)) - 40 * abs(math.sin(gx * 0.02 + layer))
            pts.append((x, y))
        pts.append((W + 100, HZ + 40))
        c.new_path()
        poly(c, pts)
        src(c, col)
        c.fill()
    if wall_left:
        # Стена Лампады вдали слева, огоньки дозорных
        x1 = 360 - cam_x * 0.12
        c.new_path()
        poly(c, [(-200, HZ + 10), (-200, HZ - 230), (x1, HZ - 210), (x1 + 40, HZ + 10)])
        src(c, hexc("1e1c28"))
        c.fill()
        for k in range(6):
            xx = -150 + k * 90 - cam_x * 0.12
            if xx < x1:
                circle(e, xx, HZ - 235 + 4 * k, 3)
                e.set_source_rgba(1, 0.75, 0.4, 0.9)
                e.fill()
                glow(e, xx, HZ - 235 + 4 * k, 30, WIN_WARM, a=0.35)
    c.new_path()
    c.rectangle(-100, HZ, W + 200, H - HZ + 100)
    c.set_source(linear(0, HZ, 0, H, [(0, hexc("2a2e44")), (0.45, hexc("4e5674")), (1, hexc("8a92ae"))]))
    c.fill()
    # волны сугробов
    for q in range(26):
        z = rnd(q, 60)
        y = HZ + (H - HZ) * z ** 1.6
        x = ((rnd(q, 61) * (W + 600) - cam_x * (0.2 + 0.9 * z)) % (W + 600)) - 300
        s = 0.2 + z
        c.new_path()
        ellipse(c, x, y, 380 * s, 34 * s)
        src(c, alpha(hexc("9aa2bc"), 0.35))
        c.fill()


def ground_scale(y):
    """Масштаб персонажа на равнине по высоте ступней (перспектива)."""
    return clamp((y - HZ) / (H - HZ), 0.02, 1.4) * 1.05
