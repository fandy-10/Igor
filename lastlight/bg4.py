"""
Фоны части 3 «Мама»: руины города, который был задолго до Лампады; стена с рельефом разбитого солнца
и высеченной надписью; панно с древними людьми, несущими осколки; Стена Лампады на горизонте;
Сердце Лампады вблизи — стеклянная клетка с тысячами вынутых искр.
"""
from __future__ import annotations

import math

import cairo

import fx
from bg import Cam, dead_sun, ident, sky
from core import (H, INK, TAU, W, alpha, circle, clamp, clipped, ellipse, fbm1, glow, hexc, ink, lerp, linear, poly,
                  radial, rnd, rrect, saved, shade, smooth, src, stroke, text_path)

STONE = hexc("565a6e")
STONE_HI = hexc("8a90a6")
STONE_SH = hexc("2c2e3c")
SNOW_C = hexc("c8ccdc")
GOLDEN = (1.0, 0.78, 0.4)

HZR = 1000                      # горизонт руин (мировые координаты)
SUN_C = (540, 560)              # центр рельефа солнца
SUN_R = 230
INSCRIPTION = ["МЫ РАЗОБРАЛИ СОЛНЦЕ", "НА ИСКРЫ, ЧТОБЫ ЕГО", "НЕ ЗАБРАЛА ТЬМА"]
INS_Y = (868, 930, 992)
INS_SIZE = 46


# --------------------------------------------------------------------------- #
# Осколки солнца (кольца × секторы, с зазорами и выпавшими кусками)
# --------------------------------------------------------------------------- #
def _shards(seed=3):
    out = []
    rings = [0.0, 0.22, 0.42, 0.6, 0.78, 1.0]
    secs = [1, 7, 12, 17, 22]
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        n = secs[ri]
        off = rnd(ri, seed) * TAU
        for k in range(n):
            a0 = off + TAU * k / n + (0.12 * (rnd(k, seed + ri * 7) - 0.5) if n > 1 else 0)
            a1 = off + TAU * (k + 1) / n + (0.12 * (rnd(k + 1, seed + ri * 7) - 0.5) if n > 1 else 0)
            missing = n > 1 and rnd(k, seed + 50 + ri) < 0.07
            out.append((r0, r1, a0, a1, missing, ri * 100 + k))
    return out


SHARDS = _shards()


def shard_path(ctx, cx, cy, R, sh, gap=3.0, explode=0.0):
    r0, r1, a0, a1, _, sid = sh
    am = (a0 + a1) / 2
    rm = (r0 + r1) / 2 * R
    ex, ey = math.cos(am) * explode * rm * 0.08, math.sin(am) * explode * rm * 0.08
    ctx.new_path()
    if r0 == 0:
        # центральный диск — неровный многоугольник
        pts = []
        for q in range(9):
            a = TAU * q / 9
            rr = r1 * R - gap - 4 * rnd(q, sid)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        poly(ctx, pts)
        return
    da = gap / max(r0 * R, 10)
    ins, outs = [], []
    for q in range(5):
        a = lerp(a0 + da, a1 - da, q / 4)
        jo = 3 * (rnd(q, sid + 3) - 0.5)
        ins.append((cx + ex + math.cos(a) * (r0 * R + gap + jo), cy + ey + math.sin(a) * (r0 * R + gap + jo)))
        outs.append((cx + ex + math.cos(a) * (r1 * R - gap + jo), cy + ey + math.sin(a) * (r1 * R - gap + jo)))
    poly(ctx, ins + outs[::-1])


def sun_relief(fr, t, cx=SUN_C[0], cy=SUN_C[1], R=SUN_R, glint=None, glow_k=0.0, explode=0.0, detail=1.0):
    """Резной солнечный диск, разбитый на осколки. glint=(x,y,r) — где лежит тёплый свет (кромки бликуют)."""
    c, e = fr.ctx, fr.ectx
    # углубление-ниша
    c.new_path()
    circle(c, cx, cy, R * 1.12)
    c.set_source(radial(cx - 0.3 * R, cy - 0.3 * R, R * 1.4, [(0, shade(STONE, 0.7)), (1, shade(STONE, 0.45))]))
    c.fill()
    # высеченные лучи
    for k in range(16):
        a = TAU * k / 16 + 0.1
        L = R * (1.32 if k % 2 else 1.5)
        c.new_path()
        poly(c, [(cx + math.cos(a - 0.06) * R * 1.12, cy + math.sin(a - 0.06) * R * 1.12),
                 (cx + math.cos(a) * L, cy + math.sin(a) * L),
                 (cx + math.cos(a + 0.06) * R * 1.12, cy + math.sin(a + 0.06) * R * 1.12)])
        ink(c, shade(STONE, 0.62), lw=0.6, seed=700 + k, wob=0.5)
        c.new_path()
        c.move_to(cx + math.cos(a - 0.05) * R * 1.14, cy + math.sin(a - 0.05) * R * 1.14)
        c.line_to(cx + math.cos(a) * L * 0.98, cy + math.sin(a) * L * 0.98)
        src(c, alpha(STONE_HI, 0.5))
        c.set_line_width(2)
        c.stroke()
    for sh in SHARDS:
        if sh[4]:
            # выпавший осколок — тёмная дыра
            shard_path(c, cx, cy, R, sh, gap=4)
            src(c, hexc("15161e"))
            c.fill()
            continue
        sid = sh[5]
        tone = 0.82 + 0.3 * rnd(sid, 9)
        shard_path(c, cx, cy, R, sh, gap=3.5, explode=explode)
        ink(c, shade(STONE, tone), lw=0.55 * detail, seed=720 + sid, wob=0.35)
        # фаска: светлая кромка сверху-слева
        am = (sh[2] + sh[3]) / 2
        if math.cos(am - 3.9) > 0.1:
            shard_path(c, cx - 2, cy - 2, R, sh, gap=5, explode=explode)
            src(c, alpha(STONE_HI, 0.25 * math.cos(am - 3.9)))
            c.set_line_width(2.2)
            c.stroke()
        # царапины
        if detail > 0.5 and rnd(sid, 11) > 0.55:
            rm = (sh[0] + sh[1]) / 2 * R
            x0 = cx + math.cos(am) * rm
            y0 = cy + math.sin(am) * rm
            c.new_path()
            c.move_to(x0 - 6, y0 - 3)
            c.line_to(x0 + 7, y0 + 4)
            src(c, alpha(STONE_SH, 0.6))
            c.set_line_width(1.2)
            c.stroke()
        if glow_k > 0:
            # золото в трещинах — светится, как искры
            ph = 0.6 + 0.4 * math.sin(t * 2 + sid)
            shard_path(e, cx, cy, R, sh, gap=1.0, explode=explode)
            e.set_source_rgba(1.0, 0.7, 0.32, 0.14 * glow_k * ph)
            e.set_line_width(3)
            e.stroke()
    # снег в нижних зазорах
    for k in range(14):
        a = math.pi * (0.15 + 0.7 * rnd(k, 31))
        rr = R * (0.3 + 0.65 * rnd(k, 32))
        c.new_path()
        ellipse(c, cx + math.cos(a) * rr, cy + math.sin(a) * rr - 6, 10 + 8 * rnd(k, 33), 3.5)
        src(c, alpha(SNOW_C, 0.8))
        c.fill()
    if glint is not None:
        gx, gy, gr, gk = glint
        with saved(e):
            e.new_path()
            circle(e, gx, gy, gr)
            e.clip()
            for sh in SHARDS:
                if sh[4]:
                    continue
                am = (sh[2] + sh[3]) / 2
                rm = (sh[0] + sh[1]) / 2 * R
                d = math.hypot(cx + math.cos(am) * rm - gx, cy + math.sin(am) * rm - gy) / gr
                if d > 1:
                    continue
                shard_path(e, cx - 1.5, cy - 1.5, R, sh, gap=4.5)
                e.set_source_rgba(1.0, 0.72, 0.4, 0.4 * gk * (1 - d))
                e.set_line_width(2)
                e.stroke()


def carved_text(fr, txt, x, y, size, reveal=0.0, t=0.0, spacing=6.0):
    """Высеченные буквы: тень-впадина + светлая нижняя кромка. reveal 0..1 — буквы наливаются золотом слева направо."""
    c, e = fr.ctx, fr.ectx
    for dx, dy, col in ((1.6, 2.0, alpha(STONE_HI, 0.55)), (0, 0, hexc("1c1d27"))):
        c.new_path()
        text_path(c, txt, x + dx, y + dy, size, font="Liberation Serif", spacing=spacing)
        src(c, col)
        c.fill()
    if reveal > 0:
        c.new_path()
        w = text_path(c, txt, x, y, size, font="Liberation Serif", spacing=spacing)
        c.new_path()
        x0 = x - w / 2
        with saved(e):
            e.new_path()
            e.rectangle(x0 - 20, y - size * 1.2, (w + 40) * reveal, size * 1.6)
            e.clip()
            for k, a in ((5, 0.12), (2.5, 0.25), (0, 0.7)):
                e.new_path()
                text_path(e, txt, x, y, size, font="Liberation Serif", spacing=spacing)
                fl = 0.85 + 0.15 * math.sin(t * 7 + x * 0.01)
                e.set_source_rgba(1.0, 0.72, 0.34, a * fl)
                if k:
                    e.set_line_width(k * 2)
                    e.stroke()
                else:
                    e.fill()
        return w
    return 0


def relief_wall(fr, t, glint=None, reveal=(0, 0, 0), sun_glow=0.0):
    """Плита со солнцем и надписью (мировые координаты)."""
    c = fr.ctx
    top = [(150, 1080), (150, 330), (190, 300), (230, 318), (262, 270), (330, 250), (380, 262), (420, 230),
           (470, 236), (520, 200), (600, 214), (650, 196), (700, 232), (760, 220), (810, 262), (850, 252),
           (900, 300), (930, 290), (930, 1080)]
    c.new_path()
    poly(c, top)
    c.set_source(linear(0, 200, 0, 1080, [(0, shade(STONE, 1.05)), (1, shade(STONE, 0.75))]))
    ink(c, None, lw=0, wob=0.6, seed=760, keep=True)
    c.fill_preserve()
    stroke(c, lw=1.2, seed=760, wob=0)
    with clipped(c, lambda cc: poly(cc, top)):
        # кладка
        src(c, alpha(STONE_SH, 0.45))
        c.set_line_width(2)
        for k in range(14):
            y = 240 + k * 62
            c.move_to(140, y)
            c.line_to(940, y + 4 * math.sin(k))
            for q in range(7):
                x = 150 + q * 130 + (65 if k % 2 else 0) + 8 * rnd(k * 7 + q, 61)
                c.move_to(x, y)
                c.line_to(x, y + 62)
        c.stroke()
        # пятна, лишайник, иней по краю
        for k in range(26):
            x = 160 + 760 * rnd(k, 62)
            y = 260 + 800 * rnd(k, 63)
            c.new_path()
            ellipse(c, x, y, 20 + 40 * rnd(k, 64), 10 + 18 * rnd(k, 65))
            src(c, alpha(hexc("3e4254") if k % 3 else hexc("5a6a5e"), 0.25))
            c.fill()
        # большая трещина через всю плиту
        c.new_path()
        pts = [(560, 196), (548, 300), (566, 330), (530, 420), (552, 470)]
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.move_to(520, 760)
        c.line_to(500, 840)
        c.line_to(522, 900)
        c.line_to(490, 1080)
        src(c, hexc("16171f"))
        c.set_line_width(4)
        c.stroke()
        # рамка панели надписи
        c.new_path()
        rrect(c, 210, 812, 660, 214, 10)
        src(c, alpha(STONE_SH, 0.35))
        c.fill()
        c.new_path()
        rrect(c, 216, 818, 648, 202, 8)
        src(c, alpha(STONE_HI, 0.35))
        c.set_line_width(2)
        c.stroke()
    sun_relief(fr, t, glint=glint, glow_k=sun_glow)
    for i, (txt, y) in enumerate(zip(INSCRIPTION, INS_Y)):
        carved_text(fr, txt, 540, y, INS_SIZE, reveal=reveal[i], t=t)
    # снежные шапки на изломах верха
    for k in range(len(top) - 3):
        (x0, y0), (x1, y1) = top[k + 1], top[k + 2]
        if x1 - x0 < 20:
            continue
        c.new_path()
        c.move_to(x0, y0 - 2)
        c.curve_to(x0 + (x1 - x0) * 0.3, y0 - 14, x0 + (x1 - x0) * 0.7, y1 - 14, x1, y1 - 2)
        c.line_to(x1, y1 + 8)
        c.curve_to(x0 + (x1 - x0) * 0.6, y1 + 4, x0 + (x1 - x0) * 0.3, y0 + 6, x0, y0 + 8)
        c.close_path()
        ink(c, SNOW_C, lw=0.6, seed=780 + k, wob=0.5)
    # сосульки
    for k in range(10):
        x = 200 + k * 72 + 20 * rnd(k, 66)
        L = 14 + 30 * rnd(k, 67)
        c.new_path()
        poly(c, [(x - 5, 1036), (x, 1036 + L), (x + 5, 1036)])
        src(c, alpha(hexc("d8e4f0"), 0.8))
        c.fill()


def column(c, x, base, h, w=70, broken=True, seed=0):
    pts = [(x - w / 2, base), (x - w / 2 + 4, base - h)]
    if broken:
        for q in range(5):
            pts.append((x - w / 2 + 4 + (w - 8) * (q + 1) / 6, base - h - 30 * rnd(q, seed) + 10))
    pts += [(x + w / 2 - 4, base - h), (x + w / 2, base)]
    c.new_path()
    poly(c, pts)
    c.set_source(linear(x - w / 2, 0, x + w / 2, 0, [(0, shade(STONE, 1.1)), (0.6, STONE), (1, shade(STONE, 0.55))]))
    ink(c, None, lw=0, wob=0.6, seed=800 + seed, keep=True)
    c.fill_preserve()
    stroke(c, lw=1.0, seed=800 + seed, wob=0)
    # каннелюры
    src(c, alpha(STONE_SH, 0.5))
    c.set_line_width(2)
    for q in range(3):
        xx = x - w / 4 + q * w / 4
        c.move_to(xx, base - 20)
        c.line_to(xx, base - h + 30)
    c.stroke()
    # капитель/база
    c.new_path()
    rrect(c, x - w / 2 - 10, base - 26, w + 20, 26, 4)
    ink(c, shade(STONE, 0.9), lw=0.8, seed=820 + seed, wob=0.5)
    c.new_path()
    ellipse(c, x, base - h - 4, w * 0.42, 9)
    src(c, alpha(SNOW_C, 0.9))
    c.fill()


def broken_arch(c, x0, x1, base, h, seed=0, keep=0.65):
    w = 80
    for x in (x0, x1):
        column(c, x, base, h, w=w, broken=False, seed=seed + int(x))
    cx = (x0 + x1) / 2
    r_out = (x1 - x0) / 2 + w / 2
    r_in = (x1 - x0) / 2 - w / 2
    a_end = math.pi + math.pi * keep
    c.new_path()
    c.arc(cx, base - h, r_out, math.pi, a_end)
    c.arc_negative(cx, base - h, r_in, a_end, math.pi)
    c.close_path()
    ink(c, shade(STONE, 0.95), lw=1.0, seed=840 + seed, wob=0.6)
    # обломанный край
    ex, ey = cx + math.cos(a_end) * (r_in + r_out) / 2, base - h + math.sin(a_end) * (r_in + r_out) / 2
    c.new_path()
    ellipse(c, ex, ey - 8, 34, 10)
    src(c, alpha(SNOW_C, 0.9))
    c.fill()
    # клинчатые камни
    src(c, alpha(STONE_SH, 0.6))
    c.set_line_width(2)
    for q in range(7):
        a = math.pi + (a_end - math.pi) * (q + 0.5) / 7
        c.move_to(cx + math.cos(a) * r_in, base - h + math.sin(a) * r_in)
        c.line_to(cx + math.cos(a) * r_out, base - h + math.sin(a) * r_out)
    c.stroke()


def ruins(fr, cam: Cam, t, sun=True, glint=None, reveal=(0, 0, 0), sun_glow=0.0, fog=True):
    """Руины древнего города: небо, мёртвое солнце, колоннада, арка, плита с рельефом, снег."""
    cam.apply(fr)
    c, e = fr.ctx, fr.ectx
    sky(fr, -1400, HZR + 30, top=hexc("05060d"), mid=hexc("141428"), hor=hexc("34233c"), stars=1.0, t=t, x0=-1400,
        x1=2500, seed=51)
    if sun:
        dead_sun(fr, 880, -60, 120, t, halo_k=0.9)
    # дальние холмы
    for layer, (col, amp) in enumerate(((hexc("1c1a2a"), 120), (hexc("161520"), 70))):
        pts = [(-1400, HZR + 40)]
        for i in range(46):
            x = -1400 + i * 85
            pts.append((x, HZR - 10 - amp * (0.5 + 0.5 * fbm1(x * 0.004, 70 + layer))))
        pts.append((2500, HZR + 40))
        c.new_path()
        poly(c, pts)
        src(c, col)
        c.fill()
    # дальние руины-силуэты
    for k in range(9):
        x = -900 + k * 380 + 80 * rnd(k, 90)
        if 100 < x < 980:
            continue
        h = 120 + 160 * rnd(k, 91)
        c.new_path()
        poly(c, [(x, HZR), (x + 6, HZR - h), (x + 30, HZR - h - 20 * rnd(k, 92)), (x + 50, HZR - h + 10), (x + 56, HZR)])
        src(c, hexc("24232f"))
        c.fill()
    # земля
    c.new_path()
    c.rectangle(-1400, HZR, 3900, 3000)
    c.set_source(linear(0, HZR, 0, HZR + 1400, [(0, hexc("2a2e44")), (0.4, hexc("4a5270")), (1, hexc("7e86a2"))]))
    c.fill()
    if fog:
        fx.fog_band(c, t, HZR - 80, HZR + 120, speed=6, col=(0.4, 0.44, 0.6), alpha_k=0.35, cam_x=0)
    # колонны справа и арка слева
    column(c, 1040, HZR + 110, 520, w=78, seed=1)
    column(c, 1200, HZR + 140, 300, w=82, seed=2)
    column(c, 1380, HZR + 170, 640, w=86, seed=3)
    broken_arch(c, -260, 60, HZR + 120, 420, seed=4, keep=0.62)
    relief_wall(fr, t, glint=glint, reveal=reveal, sun_glow=sun_glow)
    # упавшая колонна на переднем плане
    c.new_path()
    rrect(c, 640, HZR + 230, 620, 86, 30)
    c.set_source(linear(0, HZR + 230, 0, HZR + 316, [(0, STONE_HI), (0.4, STONE), (1, STONE_SH)]))
    ink(c, None, lw=0, wob=0.6, seed=860, keep=True)
    c.fill_preserve()
    stroke(c, lw=1.1, seed=860, wob=0)
    c.new_path()
    ellipse(c, 1260, HZR + 273, 22, 43)
    ink(c, shade(STONE, 0.8), lw=0.9, seed=861, wob=0.4)
    for k in range(5):
        c.new_path()
        ellipse(c, 700 + k * 120, HZR + 232, 70, 12)
        src(c, alpha(SNOW_C, 0.9))
        c.fill()
    # сугробы у подножия
    for k in range(12):
        x = -500 + k * 200 + 60 * rnd(k, 95)
        y = HZR + 80 + 80 * rnd(k, 96)
        c.new_path()
        ellipse(c, x, y, 160 + 80 * rnd(k, 97), 30)
        src(c, alpha(hexc("a8aec4"), 0.55))
        c.fill()


# --------------------------------------------------------------------------- #
# Панно: древние люди поднимают осколки к небу, слева ползёт Тьма
# --------------------------------------------------------------------------- #
def mural(fr, t, x0, y0, w, h, glint_x=None, dark_k=1.0):
    c, e = fr.ctx, fr.ectx
    # каменная стена вокруг панно
    c.new_path()
    c.rectangle(x0 - 900, y0 - 1200, w + 1800, h + 2400)
    c.set_source(linear(0, y0 - 1200, 0, y0 + h + 1200, [(0, shade(STONE, 0.55)), (0.5, shade(STONE, 0.85)),
                                                          (1, shade(STONE, 0.5))]))
    c.fill()
    src(c, alpha(STONE_SH, 0.5))
    c.set_line_width(3)
    for k in range(-14, int(h / 90) + 16):
        yy = y0 + k * 90
        c.move_to(x0 - 900, yy)
        c.line_to(x0 + w + 900, yy)
        for q in range(-6, int(w / 160) + 8):
            xx = x0 + q * 160 + (80 if k % 2 else 0)
            c.move_to(xx, yy)
            c.line_to(xx, yy + 90)
    c.stroke()
    # рамка-фаска
    for d, col in ((34, shade(STONE_HI, 0.9)), (18, shade(STONE, 0.7)), (6, STONE_SH)):
        c.new_path()
        c.rectangle(x0 - d, y0 - d, w + 2 * d, h + 2 * d)
        src(c, col)
        c.fill()
    c.new_path()
    c.rectangle(x0, y0, w, h)
    c.set_source(linear(0, y0, 0, y0 + h, [(0, shade(STONE, 0.95)), (1, shade(STONE, 0.7))]))
    c.fill()
    with clipped(c, lambda cc: cc.rectangle(x0, y0, w, h)):
        src(c, alpha(STONE_SH, 0.4))
        c.set_line_width(2)
        for k in range(int(h / 70) + 1):
            c.move_to(x0, y0 + k * 70)
            c.line_to(x0 + w, y0 + k * 70 + 3)
        c.stroke()
        # Тьма: клубящаяся масса с щупальцами слева
        c.new_path()
        pts = [(x0 - 20, y0), (x0 - 20, y0 + h)]
        for q in range(14):
            u = q / 13
            yy = y0 + h - u * h
            xx = x0 + w * (0.22 + 0.08 * math.sin(u * 9 + t * 0.6)) * dark_k
            pts.append((xx, yy))
        poly(c, pts)
        c.set_source(linear(x0, 0, x0 + w * 0.3, 0, [(0, hexc("0a0a10")), (1, hexc("1c1a28"))]))
        c.fill_preserve()
        c.set_line_width(5)
        src(c, alpha(hexc("4a4660"), 0.8))
        c.stroke()
        # завихрения во Тьме
        src(c, alpha(hexc("2e2c40"), 0.9))
        c.set_line_width(3)
        for q in range(9):
            yy = y0 + h * (0.05 + 0.1 * q)
            xx = x0 + w * 0.08 * rnd(q, 3)
            c.new_path()
            c.arc(xx + 40, yy, 30 + 20 * rnd(q, 4), t * 0.3 + q, t * 0.3 + q + 4.0)
            c.stroke()
        src(c, hexc("12121a"))
        for q in range(6):
            yy = y0 + h * (0.12 + 0.15 * q)
            L = w * (0.12 + 0.12 * rnd(q, 5)) * dark_k
            bx = x0 + w * 0.24 * dark_k
            c.new_path()
            c.move_to(bx, yy - 10)
            c.curve_to(bx + L * 0.4, yy - 30 + 10 * math.sin(t + q), bx + L * 0.7, yy + 20, bx + L, yy + 6 * math.sin(t * 0.8 + q))
            c.curve_to(bx + L * 0.7, yy + 30, bx + L * 0.4, yy, bx, yy + 12)
            c.close_path()
            c.fill()
        # глаза во Тьме
        for q in range(5):
            ex = x0 + w * (0.05 + 0.13 * rnd(q, 8))
            ey = y0 + h * (0.15 + 0.7 * rnd(q, 9))
            for sx_ in (-1, 1):
                c.new_path()
                ellipse(c, ex + sx_ * 12, ey, 7, 2.5)
                src(c, hexc("8a96b0"))
                c.fill()
                circle(e, ex + sx_ * 12, ey, 3)
                e.set_source_rgba(0.7, 0.85, 1.0, 0.5 * (0.7 + 0.3 * math.sin(t * 1.3 + q)))
                e.fill()
        # сверху — солнце, разлетающееся на куски
        sx, sy = x0 + w * 0.64, y0 + h * 0.22
        for k in range(18):
            a = TAU * k / 18
            d = 150 + 110 * rnd(k, 12)
            px, py = sx + math.cos(a) * d, sy + math.sin(a) * d * 0.75
            c.new_path()
            poly(c, [(px, py - 26), (px + 22, py), (px, py + 22), (px - 18, py + 4)])
            ink(c, STONE_HI, lw=0.6, seed=880 + k, wob=0.4)
        c.new_path()
        circle(c, sx, sy, 100)
        ink(c, shade(STONE_HI, 0.9), lw=0.8, seed=879, wob=0.5)
        # люди-силуэты, поднимающие осколки над головой
        n = 6
        for k in range(n):
            px = x0 + w * (0.36 + 0.56 * k / (n - 1))
            base = y0 + h * (0.92 - 0.06 * math.sin(k * 1.3))
            hh = h * (0.2 + 0.04 * rnd(k, 14))
            fig_col = shade(STONE_HI, 0.85)
            c.new_path()
            poly(c, [(px - 40, base), (px - 30, base - hh * 0.5), (px - 34, base - hh * 0.78), (px + 34, base - hh * 0.78),
                     (px + 30, base - hh * 0.5), (px + 40, base)])
            ink(c, fig_col, lw=0.7, seed=900 + k, wob=0.5)
            c.new_path()
            circle(c, px, base - hh * 0.9, 26)
            ink(c, fig_col, lw=0.7, seed=910 + k, wob=0.4)
            # складки одежд и пояс
            src(c, alpha(STONE_SH, 0.7))
            c.set_line_width(2.5)
            for q in (-14, 0, 14):
                c.move_to(px + q, base - hh * 0.4)
                c.line_to(px + q * 1.3, base - 6)
            c.move_to(px - 32, base - hh * 0.5)
            c.line_to(px + 32, base - hh * 0.5)
            c.stroke()
            # окошко на груди — туда спрячут осколок
            circle(c, px, base - hh * 0.66, 11)
            src(c, hexc("b89a62"))
            c.fill()
            glow(e, px, base - hh * 0.66, 26, GOLDEN, a=0.4)
            # руки вверх
            for sx_ in (-1, 1):
                c.new_path()
                c.move_to(px + sx_ * 30, base - hh * 0.76)
                c.line_to(px + sx_ * 34, base - hh * 1.1)
                c.set_line_width(20)
                src(c, INK)
                c.stroke_preserve()
                c.set_line_width(15)
                src(c, fig_col)
                c.stroke()
            # осколок в руках
            oy = base - hh * 1.2
            c.new_path()
            poly(c, [(px - 34, oy), (px, oy - 36), (px + 36, oy - 4), (px + 6, oy + 16)])
            ink(c, hexc("b89a62"), lw=0.7, seed=920 + k, wob=0.4)
            fl = 0.7 + 0.3 * math.sin(t * 3 + k)
            glow(e, px, oy - 4, 46, GOLDEN, a=0.35 * fl)
            # лучики от осколка к солнцу
            e.new_path()
            e.move_to(px, oy - 20)
            e.line_to(sx + (px - sx) * 0.4, sy + 50)
            e.set_source_rgba(1, 0.75, 0.4, 0.08 * fl)
            e.set_line_width(3)
            e.stroke()
    # рамка панно
    c.new_path()
    c.rectangle(x0, y0, w, h)
    stroke(c, lw=1.4, seed=930)
    if glint_x is not None:
        glow(fr.lctx, glint_x, y0 + h * 0.6, w * 0.45, (1.0, 0.62, 0.3), a=0.5, falloff=1.5)


# --------------------------------------------------------------------------- #
# Стена Лампады на горизонте (экранные координаты) — с башней и огнём Сердца
# --------------------------------------------------------------------------- #
def horizon_wall(fr, hz, t, tower_x=560, scale=1.0, beam=0.0):
    c, e = fr.ctx, fr.ectx
    top = hz - 90 * scale
    pts = [(-50, hz + 6), (-50, top)]
    x = -50
    i = 0
    while x < W + 50:
        pts += [(x, top), (x + 18 * scale, top), (x + 18 * scale, top - 9 * scale), (x + 30 * scale, top - 9 * scale),
                (x + 30 * scale, top)]
        x += 30 * scale
        i += 1
    pts += [(W + 50, top), (W + 50, hz + 6)]
    c.new_path()
    poly(c, pts)
    c.set_source(linear(0, top - 40, 0, hz, [(0, hexc("1d1a28")), (1, hexc("12111b"))]))
    c.fill()
    for k in range(30):
        xx = 14 + k * 37 + 10 * rnd(k, 70)
        circle(e, xx, top - 4, 2.2)
        e.set_source_rgba(1.0, 0.74, 0.4, 0.85)
        e.fill()
        glow(e, xx, top - 4, 24, (1.0, 0.6, 0.28), a=0.25)
    # башня Сердца над стеной
    tw = 26 * scale
    th = 300 * scale
    tx = tower_x
    c.new_path()
    poly(c, [(tx - tw, top), (tx - tw * 0.7, top - th), (tx + tw * 0.7, top - th), (tx + tw, top)])
    src(c, hexc("1a1824"))
    c.fill()
    by = top - th - 24 * scale
    for k in range(5):
        xx = tx - tw * 0.9 + k * tw * 0.45
        c.new_path()
        poly(c, [(xx - 3 * scale, top - th), (xx, top - th - 46 * scale), (xx + 3 * scale, top - th)])
        src(c, hexc("1a1824"))
        c.fill()
    fl = 0.9 + 0.1 * math.sin(t * 5) * math.sin(t * 2.3)
    circle(e, tx, by, 10 * scale)
    e.set_source_rgba(1, 0.92, 0.7, 0.95)
    e.fill()
    glow(e, tx, by, 120 * scale, (1.0, 0.7, 0.35), a=0.55 * fl)
    glow(e, tx, by, 420 * scale, (1.0, 0.55, 0.25), a=0.15 * fl)
    glow(e, tx, hz - 200, 900, (1.0, 0.55, 0.25), a=0.06)
    if beam > 0:
        g = cairo.LinearGradient(0, by, 0, -200)
        g.add_color_stop_rgba(0, 1.0, 0.7, 0.4, 0.35 * beam)
        g.add_color_stop_rgba(1, 1.0, 0.7, 0.4, 0.0)
        e.new_path()
        poly(e, [(tx - 3 * scale, by), (tx - 1, -200), (tx + 1, -200), (tx + 3 * scale, by)])
        e.set_source(g)
        e.fill()
    return tx, by


# --------------------------------------------------------------------------- #
# Сердце Лампады вблизи: корона башни и стеклянная клетка с искрами
# --------------------------------------------------------------------------- #
def heart_cage(fr, cx, cy, s, t, swirl=1.0, beam=0.0, n=420):
    """Экранные координаты. cx,cy — центр клетки, s — масштаб (1 ≈ клетка 300 px шириной)."""
    c, e = fr.ctx, fr.ectx
    hw, hh = 150 * s, 210 * s
    # каменная корона башни
    c.new_path()
    poly(c, [(cx - 260 * s, cy + hh + 400 * s), (cx - 200 * s, cy + hh + 40 * s), (cx + 200 * s, cy + hh + 40 * s),
             (cx + 260 * s, cy + hh + 400 * s)])
    c.set_source(linear(cx - 260 * s, 0, cx + 260 * s, 0, [(0, hexc("2a2634")), (0.5, hexc("3c3646")), (1, hexc("1e1a26"))]))
    ink(c, None, lw=0, wob=0.6, seed=950, keep=True)
    c.fill_preserve()
    stroke(c, lw=1.2, seed=950, wob=0)
    c.new_path()
    rrect(c, cx - 240 * s, cy + hh + 10 * s, 480 * s, 50 * s, 8 * s)
    ink(c, hexc("4a4252"), lw=1.1, seed=951, wob=0.5)
    for k in range(7):
        xx = cx - 230 * s + k * 76 * s
        c.new_path()
        poly(c, [(xx - 9 * s, cy + hh + 12 * s), (xx, cy + hh - 110 * s), (xx + 9 * s, cy + hh + 12 * s)])
        ink(c, hexc("3a3442"), lw=0.9, seed=952 + k, wob=0.4)
    # клетка: стекло
    def cage(cc):
        cc.new_path()
        cc.move_to(cx - hw, cy + hh)
        cc.curve_to(cx - hw * 1.25, cy + hh * 0.2, cx - hw * 1.1, cy - hh * 0.7, cx, cy - hh)
        cc.curve_to(cx + hw * 1.1, cy - hh * 0.7, cx + hw * 1.25, cy + hh * 0.2, cx + hw, cy + hh)
        cc.close_path()

    cage(c)
    c.set_source(radial(cx, cy, hw * 1.3, [(0, hexc("fff0c0")), (0.5, hexc("f0a850")), (1, hexc("8a4a20"))]))
    c.fill()
    fl = 0.9 + 0.1 * math.sin(t * 6) * math.sin(t * 2.7)
    glow(e, cx, cy, hw * 4.5, (1.0, 0.6, 0.28), a=0.4 * fl, falloff=1.8)
    glow(e, cx, cy, hw * 1.6, (1.0, 0.85, 0.55), a=0.7 * fl, falloff=1.6)
    # тысячи искр, кружащих внутри (каждая — чья-то)
    with saved(e):
        cage(e)
        e.clip()
        for i in range(n):
            r0 = rnd(i, 1)
            ang = TAU * rnd(i, 2) + t * (0.6 + 1.4 * rnd(i, 3)) * swirl * (1 if i % 2 else -0.7)
            rx = hw * (0.2 + 0.85 * r0)
            ry = hh * (0.15 + 0.75 * rnd(i, 4))
            x = cx + math.cos(ang) * rx
            y = cy + math.sin(ang * 0.5 + rnd(i, 5) * 6) * ry
            tw = 0.6 + 0.4 * math.sin(t * (5 + 7 * rnd(i, 6)) + i)
            circle(e, x, y, (1.4 + 2.2 * rnd(i, 7)) * s)
            e.set_source_rgba(1.0, 0.85 + 0.15 * rnd(i, 8), 0.55 + 0.3 * rnd(i, 9), 0.9 * tw)
            e.fill()
            if i % 9 == 0:
                glow(e, x, y, 16 * s, (1.0, 0.7, 0.35), a=0.35 * tw)
    # латунные рёбра
    src(c, INK)
    for k in range(-3, 4):
        u = k / 3.6
        c.new_path()
        c.move_to(cx + u * hw, cy + hh)
        c.curve_to(cx + u * hw * 1.25, cy + hh * 0.2, cx + u * hw * 1.1, cy - hh * 0.7, cx, cy - hh)
        c.set_line_width(9 * s)
        src(c, INK)
        c.stroke_preserve()
        c.set_line_width(5.5 * s)
        src(c, hexc("c9a04e"))
        c.stroke()
    for yy in (cy + hh * 0.6, cy, cy - hh * 0.55):
        k = 1 - abs(yy - cy) / hh * 0.5
        c.new_path()
        ellipse(c, cx, yy, hw * 1.15 * k, 12 * s)
        c.set_line_width(8 * s)
        src(c, INK)
        c.stroke_preserve()
        c.set_line_width(4.5 * s)
        src(c, hexc("b8903e"))
        c.stroke()
    cage(c)
    stroke(c, lw=1.4, seed=960)
    # навершие и цепи
    c.new_path()
    poly(c, [(cx - 22 * s, cy - hh + 4 * s), (cx, cy - hh - 70 * s), (cx + 22 * s, cy - hh + 4 * s)])
    ink(c, hexc("c9a04e"), lw=1.0, seed=961, wob=0.3)
    for sx in (-1, 1):
        for q in range(9):
            x = cx + sx * (hw * 1.05 + q * 22 * s)
            y = cy - hh * 0.2 + q * 30 * s
            c.new_path()
            ellipse(c, x, y, 9 * s, 13 * s, 0.6 * sx)
            c.set_line_width(4 * s)
            src(c, hexc("8a6a3a"))
            c.stroke()
    if beam > 0:
        g = cairo.LinearGradient(0, cy - hh - 70 * s, 0, -400)
        g.add_color_stop_rgba(0, 1.0, 0.72, 0.4, 0.5 * beam)
        g.add_color_stop_rgba(1, 1.0, 0.72, 0.4, 0.0)
        e.new_path()
        poly(e, [(cx - 6 * s, cy - hh - 70 * s), (cx - 2, -400), (cx + 2, -400), (cx + 6 * s, cy - hh - 70 * s)])
        e.set_source(g)
        e.fill()
    fr.lctx.save()
    glow(fr.lctx, cx, cy, 900 * s, (1.0, 0.65, 0.32), a=0.7, falloff=1.4)
    fr.lctx.restore()
