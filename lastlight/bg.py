"""
Фоны «Последнего света»: камера, небо с мёртвым солнцем, панорама Лампады, улица,
мастерская стеклодува, Стена и равнина Погасших, колокольня.
"""
from __future__ import annotations

import math

import cairo

from core import (INK, TAU, H, W, alpha, catmull, circle, clamp, clipped, ellipse, fbm1, glow, hexc, ink, lerp,
                  linear, mix, noise1, occlude, poly, radial, rnd, rrect, saved, shade, smooth, spline, src, stroke, tube)


# --------------------------------------------------------------------------- #
# Камера
# --------------------------------------------------------------------------- #
class Cam:
    def __init__(self, cx=W / 2, cy=H / 2, zoom=1.0, rot=0.0, shake=0.0, t=0.0, seed=0):
        self.cx, self.cy, self.zoom, self.rot = cx, cy, zoom, rot
        if shake > 0:
            self.cx += shake * fbm1(t * 9, seed + 1) * 14 / zoom
            self.cy += shake * fbm1(t * 9, seed + 2) * 14 / zoom
            self.rot += shake * fbm1(t * 7, seed + 3) * 0.006

    def matrix(self, par=1.0, ox=0.0, oy=0.0):
        m = cairo.Matrix()
        m.translate(W / 2, H / 2)
        m.rotate(self.rot)
        z = self.zoom ** par if par != 1.0 else self.zoom
        m.scale(z, z)
        m.translate(-(self.cx * par + ox), -(self.cy * par + oy))
        return m

    def apply(self, fr, par=1.0, ox=0.0, oy=0.0):
        m = self.matrix(par, ox, oy)
        for c in (fr.ctx, fr.lctx, fr.ectx):
            c.set_matrix(m)

    def to_screen(self, x, y):
        return self.matrix().transform_point(x, y)


def ident(fr):
    for c in (fr.ctx, fr.lctx, fr.ectx):
        c.identity_matrix()


# --------------------------------------------------------------------------- #
# Небо и мёртвое солнце
# --------------------------------------------------------------------------- #
def sky(fr, y0, y1, top=hexc("0d1024"), mid=hexc("2a2440"), hor=hexc("5a3a48"), stars=0.8, t=0.0, x0=-2000, x1=4000,
        seed=1):
    c = fr.ctx
    c.set_source(linear(0, y0, 0, y1, [(0, top), (0.6, mid), (1, hor)]))
    c.rectangle(x0, y0 - 2000, x1 - x0, y1 - y0 + 2400)
    c.fill()
    if stars > 0:
        e = fr.ectx
        for i in range(260):
            x = lerp(x0, x1, rnd(i, seed))
            y = lerp(y0 - 400, y0 + (y1 - y0) * 0.7, rnd(i, seed + 1))
            tw = 0.55 + 0.45 * math.sin(t * (1 + 2 * rnd(i, seed + 2)) + i)
            a = stars * (0.15 + 0.5 * rnd(i, seed + 3) ** 3) * tw * (1 - clamp((y - y0) / ((y1 - y0) * 0.75)))
            r = 0.9 + 1.6 * rnd(i, seed + 4) ** 4
            e.set_source_rgba(0.85, 0.85, 1.0, a)
            circle(e, x, y, r)
            e.fill()


def ash_clouds(fr, t, y0, y1, x0=-1500, x1=3000, seed=2, col=hexc("2a2236"), k=1.0, speed=6.0):
    """Медленные слои пепельных облаков (силуэты с подсветкой солнца снизу)."""
    c = fr.ctx
    for layer in range(3):
        yy = lerp(y0, y1, layer / 2)
        off = (t * speed * (1 + layer * 0.6)) % 900
        for i in range(-2, int((x1 - x0) / 300) + 3):
            x = x0 + i * 300 + off + 120 * rnd(i, seed + layer)
            w = 260 + 260 * rnd(i, seed + layer + 9)
            h = 40 + 50 * rnd(i, seed + layer + 19)
            y = yy + 40 * rnd(i, seed + layer + 29)
            c.set_source(radial(x, y, w * 0.7, [(0, alpha(shade(col, 1 + layer * 0.12), 0.55 * k)),
                                                 (1, alpha(col, 0))]))
            with saved(c):
                c.translate(x, y)
                c.scale(1, h / w)
                circle(c, 0, 0, w * 0.7)
                c.fill()


def dead_sun(fr, x, y, r, t, blink=0.0, crack_k=1.0, halo_k=1.0):
    """Мёртвое солнце: чёрный диск, тлеющая корона, остывающие трещины. blink 0..1 — вспышка."""
    c, e, l = fr.ctx, fr.ectx, fr.lctx
    e.save()
    e.new_path()
    e.rectangle(x - r * 6, y - r * 6, r * 12, r * 12)
    circle(e, x, y, r * 0.99)
    e.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    e.clip()
    e.set_fill_rule(cairo.FILL_RULE_WINDING)
    e.new_path()
    # гало
    glow(e, x, y, r * 4.2, (0.55, 0.12, 0.1), a=0.22 * halo_k + 0.5 * blink, falloff=2.2)
    glow(e, x, y, r * 2.0, (0.85, 0.22, 0.12), a=0.25 * halo_k + 0.6 * blink, falloff=2.0)
    # протуберанцы-«волосы» короны
    with saved(e):
        e.translate(x, y)
        for i in range(36):
            a = TAU * i / 36 + t * 0.02 + 0.3 * rnd(i, 3)
            L = r * (0.25 + 0.55 * rnd(i, 4)) * (1 + 0.15 * math.sin(t * 0.8 + i)) * (1 + blink * 1.5)
            g = cairo.LinearGradient(math.cos(a) * r, math.sin(a) * r, math.cos(a) * (r + L), math.sin(a) * (r + L))
            col = (1.0, 0.45 + 0.3 * blink, 0.2 + 0.5 * blink)
            g.add_color_stop_rgba(0, col[0], col[1], col[2], 0.35 + 0.6 * blink)
            g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
            e.set_source(g)
            w = 0.035 + 0.03 * rnd(i, 5)
            e.move_to(math.cos(a - w) * r * 0.98, math.sin(a - w) * r * 0.98)
            bend = 0.15 * math.sin(t * 0.5 + i)
            e.curve_to(math.cos(a + bend * 0.5) * (r + L * 0.5), math.sin(a + bend * 0.5) * (r + L * 0.5),
                       math.cos(a + bend) * (r + L), math.sin(a + bend) * (r + L),
                       math.cos(a + bend) * (r + L), math.sin(a + bend) * (r + L))
            e.line_to(math.cos(a + w) * r * 0.98, math.sin(a + w) * r * 0.98)
            e.close_path()
            e.fill()
    # тонкое огненное кольцо по краю
    ring = cairo.RadialGradient(x, y, r * 0.9, x, y, r * 1.12)
    ring.add_color_stop_rgba(0, 1, 0.4, 0.2, 0)
    ring.add_color_stop_rgba(0.42, 1, 0.55 + 0.4 * blink, 0.25 + 0.6 * blink, 0.9)
    ring.add_color_stop_rgba(0.5, 1, 0.75 + 0.25 * blink, 0.45 + 0.5 * blink, 1.0)
    ring.add_color_stop_rgba(1, 0.9, 0.2, 0.1, 0)
    e.set_source(ring)
    circle(e, x, y, r * 1.12)
    e.fill()
    e.restore()
    # сам диск — угольно-чёрный
    c.new_path()
    circle(c, x, y, r)
    c.set_source(radial(x - r * 0.3, y - r * 0.3, r * 1.3, [(0, hexc("1a1214")), (1, hexc("050304"))]))
    c.fill()
    # остывающие трещины (тусклое тление)
    with saved(e):
        e.arc(x, y, r * 0.985, 0, TAU)
        e.clip()
        e.new_path()
        for i in range(14):
            a0 = TAU * rnd(i, 7)
            px, py = x + math.cos(a0) * r * 0.95, y + math.sin(a0) * r * 0.95
            e.move_to(px, py)
            ang = a0 + math.pi + (rnd(i, 8) - 0.5) * 0.9
            L = r * (0.3 + 0.6 * rnd(i, 9))
            for s in range(6):
                ang += (rnd(i * 10 + s, 10) - 0.5) * 0.9
                px += math.cos(ang) * L / 6
                py += math.sin(ang) * L / 6
                e.line_to(px, py)
        pulse = 0.5 + 0.5 * math.sin(t * 0.6)
        e.set_source_rgba(0.9, 0.25, 0.1, (0.16 + 0.08 * pulse) * crack_k + 0.7 * blink)
        e.set_line_width(r * 0.01)
        e.stroke_preserve()
        e.set_source_rgba(1.0, 0.4, 0.15, (0.05 + 0.03 * pulse) * crack_k + 0.4 * blink)
        e.set_line_width(r * 0.03)
        e.stroke()
    if blink > 0:
        glow(e, x, y, r * 1.1, (1, 0.9, 0.75), a=0.9 * blink ** 1.5, falloff=1.2)
        glow(l, x, y, r * 8, (1.0, 0.7, 0.5), a=0.6 * blink, falloff=1.4)


# --------------------------------------------------------------------------- #
# Домики (общие кирпичики)
# --------------------------------------------------------------------------- #
WALL_COLS = [hexc("7a6a58"), hexc("66626a"), hexc("7a5a4a"), hexc("5a626e"), hexc("6e6250"), hexc("62525e")]
ROOF_COLS = [hexc("4a3434"), hexc("3a3a44"), hexc("5a3a2a"), hexc("34404a")]
SNOW = hexc("dfe4ee")
WIN_WARM = (1.0, 0.72, 0.36)


def house(fr, x, y, w, h, seed, roof_h=None, detail=1.0, lit=0.75, t=0.0, lights=True, lw=1.0, chimney=True,
          dark=1.0):
    """Дом: x — левый край, y — низ (земля). Возвращает список окон (для света)."""
    c, e = fr.ctx, fr.ectx
    r = lambda k, a=0.0, b=1.0: rnd(seed * 31 + k, 77, a, b)
    wall = shade(WALL_COLS[seed % len(WALL_COLS)], dark)
    roofc = shade(ROOF_COLS[seed % len(ROOF_COLS)], dark)
    roof_h = roof_h if roof_h is not None else w * (0.45 + 0.35 * r(1))
    lean = (r(2) - 0.5) * w * 0.04
    ov0 = w * 0.08
    apex0 = (x + w / 2 + lean + (r(3) - 0.5) * w * 0.1, y - h - roof_h)
    occlude(e, lambda cc: poly(cc, [(x, y + 2), (x + w, y + 2), (x + w + lean, y - h + 6), (x + w + ov0 + lean, y - h + 6),
                                    apex0, (x - ov0 + lean, y - h + 6), (x + lean, y - h + 6)]))
    # стены
    c.new_path()
    poly(c, [(x, y), (x + w, y), (x + w + lean, y - h), (x + lean, y - h)])
    ink(c, wall, lw=lw, seed=seed, wob=1.2)
    style = seed % 3
    with clipped(c, lambda cc: poly(cc, [(x, y), (x + w, y), (x + w + lean, y - h), (x + lean, y - h)])):
        if style == 0 and detail > 0.5:
            # фахверк
            src(c, shade(wall, 0.45))
            c.set_line_width(w * 0.035)
            for k in range(1, 3):
                yy = y - h * k / 3
                c.move_to(x - 5, yy)
                c.line_to(x + w + 5, yy)
            for k in range(0, 4):
                xx = x + w * k / 3
                c.move_to(xx, y)
                c.line_to(xx + lean, y - h)
            c.move_to(x, y - h / 3)
            c.line_to(x + w / 3, y - 2 * h / 3)
            c.move_to(x + w, y - h / 3)
            c.line_to(x + 2 * w / 3, y - 2 * h / 3)
            c.stroke()
        elif style == 1 and detail > 0.5:
            # каменная кладка
            src(c, alpha(shade(wall, 0.6), 0.6))
            c.set_line_width(1.2)
            bh = 26
            for k in range(int(h / bh) + 1):
                yy = y - k * bh
                c.move_to(x, yy)
                c.line_to(x + w, yy)
                off = (k % 2) * 22
                for q in range(int(w / 44) + 2):
                    xx = x + q * 44 + off
                    c.move_to(xx, yy)
                    c.line_to(xx, yy - bh)
            c.stroke()
        elif detail > 0.5:
            # штукатурка с отвалившимися кусками и кирпичом под ней
            for k in range(3):
                px, py = x + w * r(10 + k), y - h * r(20 + k)
                c.new_path()
                ellipse(c, px, py, w * 0.12, h * 0.05, r(30 + k))
                src(c, hexc("7a4a3a"))
                c.fill()
        # тень под карнизом
        c.set_source(linear(0, y - h, 0, y - h + 40, [(0, (0, 0, 0, 0.5)), (1, (0, 0, 0, 0))]))
        c.rectangle(x - 10, y - h, w + 20, 40)
        c.fill()
    # крыша
    ov = w * 0.08
    apex = (x + w / 2 + lean + (r(3) - 0.5) * w * 0.1, y - h - roof_h)
    roof = [(x - ov + lean, y - h + 6), apex, (x + w + ov + lean, y - h + 6)]
    c.new_path()
    poly(c, roof)
    ink(c, roofc, lw=lw, seed=seed + 1, wob=1.2)
    # черепица/доски
    with clipped(c, lambda cc: poly(cc, roof)):
        src(c, alpha(shade(roofc, 0.6), 0.7))
        c.set_line_width(1.5)
        for k in range(8):
            yy = apex[1] + (roof_h + 6) * k / 8
            c.move_to(x - ov, yy)
            c.line_to(x + w + ov, yy)
        c.stroke()
        # снег на крыше
        c.new_path()
        sn = [(x - ov + lean, y - h + 6), (x - ov + lean, y - h - 8)]
        for k in range(9):
            u = k / 8
            px = lerp(x - ov + lean, apex[0], u)
            py = lerp(y - h - 8, apex[1] + 6, u) - 8 * math.sin(u * math.pi * 3 + seed)
            sn.append((px, py))
        for k in range(9):
            u = k / 8
            px = lerp(apex[0], x + w + ov + lean, u)
            py = lerp(apex[1] + 6, y - h - 8, u) - 8 * math.sin(u * math.pi * 3 + seed + 1)
            sn.append((px, py))
        sn += [(x + w + ov + lean, y - h + 6)]
        c.set_source(linear(0, apex[1], 0, y - h, [(0, SNOW), (1, shade(SNOW, 0.85))]))
        poly(c, sn)
        c.fill()
    c.new_path()
    poly(c, roof)
    stroke(c, lw=lw, seed=seed + 1, wob=1.2)
    # снежная шапка-навес по краю
    c.new_path()
    c.move_to(x - ov + lean, y - h + 4)
    for k in range(10):
        u = k / 9
        c.line_to(lerp(x - ov, x + w + ov, u) + lean, y - h + 4 + (10 + 8 * math.sin(k * 1.7 + seed)) * (0.6 if k % 2 else 1))
    c.line_to(x + w + ov + lean, y - h)
    c.close_path()
    ink(c, SNOW, lw=lw * 0.8, seed=seed + 2, wob=1.0)
    # сосульки
    if detail > 0.5:
        for k in range(int(w / 26)):
            ix = x + 10 + k * 26 + 8 * r(40 + k)
            il = 12 + 34 * r(50 + k)
            c.new_path()
            c.move_to(ix - 4, y - h + 10)
            c.line_to(ix + 4, y - h + 10)
            c.line_to(ix, y - h + 10 + il)
            c.close_path()
            ink(c, hexc("c8d8ea"), lw=0.5 * lw, seed=seed + 60 + k, wob=0.3)
    # труба с дымком
    if chimney and r(5) > 0.3:
        chx = apex[0] + (r(6) - 0.5) * w * 0.5
        chy = lerp(apex[1], y - h, 0.45)
        c.new_path()
        poly(c, [(chx - 14, chy + 30), (chx + 14, chy + 30), (chx + 14, chy - 40), (chx - 14, chy - 40)])
        ink(c, hexc("6a4a40"), lw=lw * 0.9, seed=seed + 3, wob=0.8)
        c.new_path()
        rrect(c, chx - 18, chy - 48, 36, 12, 4)
        ink(c, SNOW, lw=lw * 0.7, seed=seed + 4, wob=0.6)
        for k in range(5):
            ph = (t * 0.18 + k / 5 + r(7)) % 1.0
            px = chx + ph * 60 + 10 * math.sin(t + k)
            py = chy - 50 - ph * 180
            rr = 10 + ph * 34
            c.set_source(radial(px, py, rr, [(0, (0.55, 0.55, 0.6, 0.35 * (1 - ph))), (1, (0.55, 0.55, 0.6, 0))]))
            circle(c, px, py, rr)
            c.fill()
    # окна
    wins = []
    rows = max(1, int(h / 210))
    cols = max(1, int(w / 120))
    for ry in range(rows):
        for cx_ in range(cols):
            if r(100 + ry * 10 + cx_) < 0.15:
                continue
            ww, wh = min(66, w / cols * 0.5), 84
            wx = x + (cx_ + 0.5) * w / cols - ww / 2 + lean * (ry + 0.5) / rows
            wy = y - h + 60 + ry * (h - 100) / rows
            on = r(200 + ry * 10 + cx_) < lit
            flick = 0.85 + 0.15 * math.sin(t * (1.5 + r(300 + cx_)) + r(301 + ry) * 6)
            c.new_path()
            rrect(c, wx - 6, wy - 6, ww + 12, wh + 12, 4)
            ink(c, shade(wall, 0.6), lw=lw * 0.8, seed=seed + 70 + ry, wob=0.6)
            c.new_path()
            if ry == 0 and r(400 + cx_) < 0.5:
                # арочное окно
                c.move_to(wx, wy + wh)
                c.line_to(wx, wy + ww / 2)
                c.arc(wx + ww / 2, wy + ww / 2, ww / 2, math.pi, 0)
                c.line_to(wx + ww, wy + wh)
                c.close_path()
            else:
                c.rectangle(wx, wy, ww, wh)
            win_path = c.copy_path()
            if on:
                src(c, hexc("e09048"))
                c.fill()
                e.new_path()
                e.append_path(win_path)
                e.set_source(radial(wx + ww / 2, wy + wh * 0.75, wh, [(0, (1.0, 0.7, 0.35, 0.62 * flick)), (1, (0.9, 0.42, 0.15, 0.3 * flick))]))
                e.fill()
                # силуэты людей в окне иногда
                if r(500 + cx_ + ry) < 0.35:
                    c.new_path()
                    px = wx + ww * (0.3 + 0.4 * r(510 + cx_))
                    ellipse(c, px, wy + wh * 0.55, ww * 0.16, wh * 0.14)
                    c.rectangle(px - ww * 0.24, wy + wh * 0.66, ww * 0.48, wh * 0.4)
                    src(c, alpha(hexc("3a2018"), 0.85))
                    c.fill()
                wins.append((wx + ww / 2, wy + wh / 2, flick))
            else:
                src(c, hexc("1a1e2c"))
                c.fill()
            # рама-крестовина и наличник
            src(c, shade(wall, 0.4))
            c.set_line_width(4)
            c.move_to(wx + ww / 2, wy + (ww / 2 if ry == 0 else 0))
            c.line_to(wx + ww / 2, wy + wh)
            c.move_to(wx, wy + wh * 0.45)
            c.line_to(wx + ww, wy + wh * 0.45)
            c.stroke()
            # морозные узоры по углам
            if detail > 0.5:
                with saved(c):
                    c.rectangle(wx, wy, ww, wh)
                    c.clip()
                    c.set_source(radial(wx, wy + wh, ww * 0.6, [(0, (0.9, 0.95, 1, 0.55)), (1, (0.9, 0.95, 1, 0))]))
                    c.paint()
            # снег на подоконнике
            c.new_path()
            c.move_to(wx - 10, wy + wh + 8)
            c.curve_to(wx, wy + wh - 4, wx + ww, wy + wh - 4, wx + ww + 10, wy + wh + 8)
            c.close_path()
            ink(c, SNOW, lw=lw * 0.6, seed=seed + 90 + ry, wob=0.5)
    # дверь
    if detail > 0.5 and w > 200:
        dx = x + w * (0.15 + 0.5 * r(8))
        dw, dh = 86, 150
        c.new_path()
        c.move_to(dx, y)
        c.line_to(dx, y - dh + dw / 2)
        c.arc(dx + dw / 2, y - dh + dw / 2, dw / 2, math.pi, 0)
        c.line_to(dx + dw, y)
        c.close_path()
        ink(c, hexc("4a3020"), lw=lw, seed=seed + 5, wob=0.6)
        src(c, alpha(INK, 0.6))
        c.set_line_width(2)
        for k in range(1, 4):
            c.move_to(dx + dw * k / 4, y - 4)
            c.line_to(dx + dw * k / 4, y - dh + 20)
        c.stroke()
        circle(c, dx + dw * 0.8, y - dh * 0.45, 4)
        src(c, hexc("c9a04e"))
        c.fill()
    return wins


# --------------------------------------------------------------------------- #
# Панорама Лампады (статичный слой — кэшируется)
# --------------------------------------------------------------------------- #
class CityPanorama:
    """Мир 2400 x 3600: небо сверху, горизонт ~y=1650, Стена, город на холме, ближние крыши внизу."""
    WW, WH = 2400, 3600

    def __init__(self):
        self.cache = None

    def _render_static(self):
        from core import Frame
        import core
        sc = 0.5   # кэш в половинном разрешении мира
        base = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(self.WW * sc), int(self.WH * sc))
        emit = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(self.WW * sc), int(self.WH * sc))

        class F:
            pass

        fr = F()
        fr.ctx = cairo.Context(base)
        fr.ectx = cairo.Context(emit)
        fr.ectx.set_operator(cairo.OPERATOR_ADD)
        fr.lctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 4, 4))
        for c in (fr.ctx, fr.ectx):
            c.scale(sc, sc)
        self.windows = []
        self._draw_far(fr)
        self._draw_wall(fr)
        self._draw_city(fr)
        self.cache = (base, emit, sc)

    def _draw_far(self, fr):
        c = fr.ctx
        hz = 1650
        # дальние горы
        for layer, (col, amp, off) in enumerate(((hexc("2c2a3c"), 180, 0), (hexc("221f30"), 120, 60))):
            pts = [(-100, hz + 200)]
            for i in range(41):
                x = -100 + i * 65
                y = hz - 40 - off - amp * (0.5 + 0.5 * fbm1(i * 0.35, 40 + layer)) - 60 * abs(math.sin(i * 0.9 + layer))
                pts.append((x, y))
            pts.append((self.WW + 100, hz + 200))
            c.new_path()
            poly(c, pts)
            src(c, col)
            c.fill()
        # равнина
        c.set_source(linear(0, hz - 30, 0, hz + 260, [(0, hexc("2a2a3a")), (1, hexc("3e4052"))]))
        c.rectangle(-100, hz - 30, self.WW + 200, 400)
        c.fill()
        # руины старых городов
        for i in range(9):
            x = 80 + i * 270 + 60 * rnd(i, 61)
            h = 60 + 140 * rnd(i, 62)
            w = 20 + 30 * rnd(i, 63)
            c.new_path()
            poly(c, [(x, hz + 10), (x, hz - h), (x + w * 0.4, hz - h - 20 * rnd(i, 64)), (x + w, hz - h * 0.7), (x + w, hz + 10)])
            src(c, hexc("1e1c28"))
            c.fill()
        # мёртвые деревья
        for i in range(30):
            x = 40 + i * 80 + 30 * rnd(i, 70)
            y = hz + 30 + 60 * rnd(i, 71)
            hh = 30 + 40 * rnd(i, 72)
            c.set_line_width(2.5)
            src(c, hexc("1a1822"))
            c.move_to(x, y)
            c.line_to(x + 3, y - hh)
            c.move_to(x + 2, y - hh * 0.6)
            c.line_to(x + 14, y - hh * 0.9)
            c.move_to(x + 1, y - hh * 0.4)
            c.line_to(x - 10, y - hh * 0.7)
            c.stroke()

    def _draw_wall(self, fr):
        c, e = fr.ctx, fr.ectx
        # Стена — дуга, охватывающая город
        top = 1700
        pts_top = []
        for i in range(61):
            x = -100 + i * (self.WW + 200) / 60
            u = (x - self.WW / 2) / (self.WW / 2)
            y = top + 120 * u * u
            pts_top.append((x, y))
        body = pts_top + [(self.WW + 100, 2200), (-100, 2200)]
        c.new_path()
        poly(c, body)
        c.set_source(linear(0, top, 0, 2000, [(0, hexc("4a4654")), (1, hexc("2a2836"))]))
        c.fill()
        # кладка
        with clipped(c, lambda cc: poly(cc, body)):
            src(c, alpha(hexc("1c1a24"), 0.6))
            c.set_line_width(2)
            for k in range(12):
                c.new_path()
                for i, (x, y) in enumerate(pts_top):
                    (c.move_to if i == 0 else c.line_to)(x, y + 26 + k * 28)
                c.stroke()
            for i in range(0, 61):
                x, y = pts_top[i]
                for k in range(12):
                    off = 20 if k % 2 else 0
                    c.move_to(x + off, y + 26 + k * 28)
                    c.line_to(x + off, y + 54 + k * 28)
            c.stroke()
            # иней на кладке
            c.set_source(linear(0, top, 0, top + 120, [(0, (0.8, 0.85, 0.95, 0.35)), (1, (0.8, 0.85, 0.95, 0))]))
            c.paint()
        # зубцы
        for i, (x, y) in enumerate(pts_top[:-1]):
            if i % 2:
                continue
            nx = pts_top[i + 1][0]
            c.new_path()
            poly(c, [(x, y + 4), (x, y - 26), (nx - 6, y - 26), (nx - 6, y + 4)])
            ink(c, hexc("4e4a5a"), lw=0.9, seed=800 + i, wob=0.6)
            c.new_path()
            rrect(c, x - 3, y - 34, nx - x, 10, 4)
            src(c, SNOW)
            c.fill()
        # башни-колокольни со светом дозорных
        for i, xx in enumerate((260, 900, 1580, 2180)):
            u = (xx - self.WW / 2) / (self.WW / 2)
            y = top + 120 * u * u
            c.new_path()
            poly(c, [(xx - 50, y + 60), (xx - 44, y - 140), (xx + 44, y - 140), (xx + 50, y + 60)])
            ink(c, hexc("3e3a4a"), lw=1.0, seed=820 + i)
            c.new_path()
            poly(c, [(xx - 64, y - 136), (xx, y - 230), (xx + 64, y - 136)])
            ink(c, hexc("2e2a36"), lw=1.0, seed=830 + i)
            c.new_path()
            poly(c, [(xx - 60, y - 140), (xx - 30, y - 175), (xx, y - 215), (xx + 30, y - 175), (xx + 60, y - 140), (xx, y - 150)])
            src(c, alpha(SNOW, 0.9))
            c.fill()
            # проём с колоколом
            c.new_path()
            rrect(c, xx - 24, y - 120, 48, 60, 20)
            src(c, hexc("0e0c14"))
            c.fill()
            c.new_path()
            ctx_bell(c, xx, y - 104, 16)
            glow(e, xx, y - 60, 70, WIN_WARM, a=0.5)
            self.windows.append((xx, y - 60, 0.6))

    def _draw_city(self, fr):
        c, e = fr.ctx, fr.ectx
        # холм-силуэт
        c.new_path()
        hill = [(-100, 3700)]
        for i in range(31):
            x = -100 + i * (self.WW + 200) / 30
            u = (x - self.WW * 0.52) / (self.WW * 0.55)
            y = 1900 + 500 * u * u - 80 * math.exp(-u * u * 8)
            hill.append((x, y))
        hill.append((self.WW + 100, 3700))
        poly(c, hill)
        src(c, hexc("2e2c3a"))
        c.fill()
        # центральная башня «Сердце Лампады»
        tx, base_y = self.WW * 0.52, 2050
        c.new_path()
        poly(c, [(tx - 70, base_y), (tx - 44, 1250), (tx - 30, 1120), (tx + 30, 1120), (tx + 44, 1250), (tx + 70, base_y)])
        ink(c, hexc("3c3646"), lw=1.2, seed=900)
        with clipped(c, lambda cc: poly(cc, [(tx - 70, base_y), (tx - 44, 1250), (tx - 30, 1120), (tx + 30, 1120), (tx + 44, 1250), (tx + 70, base_y)])):
            src(c, alpha(hexc("1e1a26"), 0.7))
            c.set_line_width(2)
            for k in range(30):
                yy = 1120 + k * 32
                c.move_to(tx - 80, yy)
                c.line_to(tx + 80, yy)
            c.stroke()
            for k in range(8):
                yy = 1300 + k * 90
                c.new_path()
                rrect(c, tx - 8, yy, 16, 34, 8)
                src(c, hexc("f0a050"))
                c.fill()
                e.new_path()
                rrect(e, tx - 8, yy, 16, 34, 8)
                e.set_source_rgba(1, 0.7, 0.35, 0.8)
                e.fill()
        # корона башни с огромной лампадой
        c.new_path()
        poly(c, [(tx - 90, 1120), (tx - 60, 1060), (tx + 60, 1060), (tx + 90, 1120)])
        ink(c, hexc("4a4252"), lw=1.1, seed=901)
        for k in range(5):
            xx = tx - 70 + k * 35
            c.new_path()
            poly(c, [(xx - 5, 1060), (xx, 960), (xx + 5, 1060)])
            ink(c, hexc("3a3442"), lw=0.9, seed=902 + k)
        c.new_path()
        ellipse(c, tx, 1010, 46, 52)
        src(c, hexc("fff0c0"))
        c.fill()
        glow(e, tx, 1010, 520, (1.0, 0.72, 0.38), a=0.45, falloff=2.2)
        glow(e, tx, 1010, 150, (1.0, 0.9, 0.6), a=0.9, falloff=1.8)
        self.beacon = (tx, 1010)
        # дома ярусами
        rows = [(2050, 0.42, 0.55, 0.45), (2200, 0.5, 0.62, 0.5), (2380, 0.6, 0.7, 0.55), (2580, 0.72, 0.78, 0.55),
                (2800, 0.85, 0.85, 0.6)]
        for ri, (yb, sc, dk, lit) in enumerate(rows):
            if ri > 0:
                # дымка поверх всего, что дальше
                c.save()
                c.rectangle(-200, 0, self.WW + 400, yb + 40)
                c.clip()
                c.set_source(linear(0, yb - 700, 0, yb + 40, [(0, (0.3, 0.32, 0.45, 0.0)), (1, (0.3, 0.32, 0.45, 0.22))]))
                c.paint()
                c.restore()
            x = -120 + 90 * rnd(ri, 5)
            k = 0
            while x < self.WW + 100:
                w = (150 + 130 * rnd(ri * 100 + k, 6)) * sc
                h = (300 + 380 * rnd(ri * 100 + k, 7)) * sc
                u = (x + w / 2 - self.WW * 0.52) / (self.WW * 0.55)
                yy = yb + 500 * u * u * (1 - ri * 0.12) * 0.6
                with saved(c), saved(e):
                    c.translate(x, yy)
                    c.scale(sc, sc)
                    e.translate(x, yy)
                    e.scale(sc, sc)
                    wins = house(fr, 0, 0, w / sc, h / sc, ri * 50 + k, detail=0.6 + 0.4 * (ri / 4), lit=lit,
                                 t=0.0, lw=1.0 / max(sc, 0.4) * 0.9, dark=dk, chimney=True)
                for (wx, wy, fl) in wins:
                    self.windows.append((x + wx * sc, yy + wy * sc, fl))
                x += w * (0.86 + 0.1 * rnd(ri * 100 + k, 8))
                k += 1
        # ближние крыши (передний план)
        for k in range(5):
            x = -150 + k * 560 + 80 * rnd(k, 90)
            y = 3200 + 120 * rnd(k, 91)
            w = 520
            c.new_path()
            poly(c, [(x, 3700), (x, y), (x + w / 2, y - 220 - 80 * rnd(k, 92)), (x + w, y), (x + w, 3700)])
            src(c, hexc("1c1a24"))
            c.fill()
            c.new_path()
            ap = (x + w / 2, y - 220 - 80 * rnd(k, 92))
            poly(c, [(x - 10, y + 6), ap, (x + w + 10, y + 6), (x + w - 20, y + 30), ap, (x + 20, y + 30)])
            src(c, shade(SNOW, 0.55))
            c.fill()

    def draw(self, fr, cam: Cam, t):
        if self.cache is None:
            self._render_static()
        base, emit, sc = self.cache
        m = cam.matrix()
        for c, surf in ((fr.ctx, base), (fr.ectx, emit)):
            c.save()
            c.set_matrix(m)
            c.scale(1 / sc, 1 / sc)
            pat = cairo.SurfacePattern(surf)
            pat.set_filter(cairo.FILTER_GOOD)
            c.set_source(pat)
            c.paint()
            c.restore()
        # мерцание окон и бродящие огоньки людей
        e = fr.ectx
        e.save()
        e.set_matrix(m)
        for i, (wx, wy, fl) in enumerate(self.windows[::3]):
            f = 0.5 + 0.5 * math.sin(t * (0.7 + rnd(i, 3)) + i)
            glow(e, wx, wy, 26, WIN_WARM, a=0.25 * f, falloff=2)
        for i in range(60):
            ph = (t * (0.012 + 0.02 * rnd(i, 5)) + rnd(i, 6)) % 1.0
            row = 2050 + 160 * (i % 5) + 30 * rnd(i, 7)
            x = ph * self.WW if i % 2 else (1 - ph) * self.WW
            u = (x - self.WW * 0.52) / (self.WW * 0.55)
            y = row + 500 * u * u * 0.6 - 40
            glow(e, x, y, 22, (1.0, 0.78, 0.4), a=0.8, falloff=1.8)
            circle(e, x, y, 2.5)
            e.set_source_rgba(1, 0.95, 0.8, 0.9)
            e.fill()
        e.restore()
        fr.lctx.save()
        fr.lctx.set_matrix(m)
        bx, by = self.beacon
        glow(fr.lctx, bx, by + 600, 1600, (1.0, 0.75, 0.45), a=0.35, falloff=1.4)
        fr.lctx.restore()


def ctx_bell(c, x, y, r):
    c.move_to(x - r * 0.3, y - r)
    c.curve_to(x - r * 0.9, y - r * 0.8, x - r * 0.7, y + r * 0.3, x - r * 1.1, y + r * 0.9)
    c.line_to(x + r * 1.1, y + r * 0.9)
    c.curve_to(x + r * 0.7, y + r * 0.3, x + r * 0.9, y - r * 0.8, x + r * 0.3, y - r)
    c.close_path()
    ink(c, hexc("8a6a3a"), lw=0.7, seed=int(x), wob=0.3)


# --------------------------------------------------------------------------- #
# Улица (вид сбоку): фасады, снег, дальние крыши
# --------------------------------------------------------------------------- #
class Street:
    """Земля y=0 — плоскость, по которой идут персонажи. Фасады стоят на y=-40."""

    def __init__(self, seed=3, x0=-3000, x1=9000, lit=0.42, shop_at=None):
        self.seed = seed
        self.houses = []
        x = x0
        i = 0
        while x < x1:
            w = 240 + 240 * rnd(i, seed)
            h = 620 + 620 * rnd(i, seed + 1)
            gap = 6 + 90 * rnd(i, seed + 2) ** 2
            self.houses.append((x, w, h, i))
            x += w + gap
            i += 1
        self.lit = lit
        self.shop_at = shop_at
        self.far = []
        x = x0 * 0.4
        i = 0
        while x < x1 * 0.4 + 2000:
            w = 160 + 160 * rnd(i, seed + 11)
            h = 300 + 400 * rnd(i, seed + 12)
            self.far.append((x, w, h, i))
            x += w * 0.9
            i += 1

    def draw_sky(self, fr, cam, t, sun=True, sun_xy=(0.72, 0.13), sun_r=120):
        from core import Frame
        ident(fr)
        sky(fr, 0, H * 0.55, top=hexc("0b0d1e"), mid=hexc("1e1c34"), hor=hexc("3e2c40"), stars=0.6, t=t, x0=0, x1=W,
            seed=self.seed)
        if sun:
            dead_sun(fr, W * sun_xy[0] - cam.cx * 0.02, H * sun_xy[1], sun_r, t, halo_k=0.8)

    def draw_far(self, fr, cam, t, par=0.4, y_off=0.0):
        cam.apply(fr, par=par, oy=y_off)
        c, e = fr.ctx, fr.ectx
        z = cam.zoom
        xmin = cam.cx * par - W / 2 / (z ** par) - 400
        xmax = cam.cx * par + W / 2 / (z ** par) + 400
        base_y = -260
        # силуэт башни-маяка вдали
        tx = 900
        if xmin - 200 < tx < xmax + 200:
            c.new_path()
            poly(c, [(tx - 40, base_y), (tx - 26, base_y - 900), (tx + 26, base_y - 900), (tx + 40, base_y)])
            src(c, hexc("221e2c"))
            c.fill()
            c.new_path()
            ellipse(c, tx, base_y - 940, 30, 34)
            src(c, hexc("fff0c0"))
            c.fill()
            glow(e, tx, base_y - 940, 320, (1, 0.72, 0.38), a=0.4)
            glow(e, tx, base_y - 940, 70, (1, 0.9, 0.6), a=0.8)
            for k in range(6):
                circle(e, tx, base_y - 800 + k * 120, 5)
                e.set_source_rgba(1, 0.7, 0.35, 0.7)
                e.fill()
        for (x, w, h, i) in self.far:
            if x + w < xmin or x > xmax:
                continue
            roof = 0.5 * w * (0.6 + 0.6 * rnd(i, 13))
            occlude(e, lambda cc: poly(cc, [(x, base_y + 300), (x, base_y - h), (x + w / 2, base_y - h - roof), (x + w, base_y - h),
                                            (x + w, base_y + 300)]))
            c.new_path()
            poly(c, [(x, base_y + 300), (x, base_y - h), (x + w / 2, base_y - h - roof), (x + w, base_y - h), (x + w, base_y + 300)])
            src(c, hexc("1c1a28"))
            c.fill()
            c.new_path()
            poly(c, [(x - 4, base_y - h + 2), (x + w / 2, base_y - h - roof - 4), (x + w + 4, base_y - h + 2),
                     (x + w - 14, base_y - h + 12), (x + w / 2, base_y - h - roof + 14), (x + 14, base_y - h + 12)])
            src(c, hexc("6a7086"))
            c.fill()
            for k in range(3):
                if rnd(i * 5 + k, 14) < 0.55:
                    wx = x + w * (0.2 + 0.3 * k)
                    wy = base_y - h * (0.3 + 0.4 * rnd(i * 5 + k, 15))
                    c.rectangle(wx, wy, 14, 20)
                    src(c, hexc("d8a050"))
                    c.fill()
                    glow(e, wx + 7, wy + 10, 40, WIN_WARM, a=0.35)

    def draw_main(self, fr, cam, t, lights=True):
        cam.apply(fr)
        c, e = fr.ctx, fr.ectx
        z = cam.zoom
        xmin = cam.cx - W / 2 / z - 600
        xmax = cam.cx + W / 2 / z + 600
        for (x, w, h, i) in self.houses:
            if x + w < xmin or x > xmax:
                continue
            wins = house(fr, x, -40, w, h, self.seed * 100 + i, detail=1.0, lit=self.lit, t=t, lw=1.0)
            if lights:
                for (wx, wy, fl) in wins:
                    glow(fr.lctx, wx, wy, 340, WIN_WARM, a=0.14 * fl, falloff=1.7)
                    glow(fr.lctx, wx, wy + 300, 300, WIN_WARM, a=0.07 * fl, falloff=1.7)
            if self.shop_at is not None and abs(x - self.shop_at) < 1:
                self.shop_sign(fr, x + w * 0.75, -40 - 260, t)
        # тротуар-цоколь
        c.new_path()
        c.rectangle(xmin - 100, -60, xmax - xmin + 200, 40)
        src(c, hexc("5a5866"))
        c.fill()
        src(c, alpha(INK, 0.6))
        c.set_line_width(1.5)
        for k in range(int((xmax - xmin) / 90) + 4):
            xx = math.floor(xmin / 90) * 90 + k * 90
            c.move_to(xx, -60)
            c.line_to(xx, -20)
        c.move_to(xmin - 100, -60)
        c.line_to(xmax + 100, -60)
        c.stroke()
        c.new_path()
        c.move_to(xmin - 100, -62)
        for k in range(int((xmax - xmin) / 40) + 6):
            xx = xmin - 100 + k * 40
            c.line_to(xx, -66 - 6 * abs(math.sin(xx * 0.05)))
        c.line_to(xmax + 100, -56)
        c.line_to(xmin - 100, -56)
        c.close_path()
        src(c, SNOW)
        c.fill()

    def shop_sign(self, fr, x, y, t):
        """Вывеска стеклодува: стеклянная бутыль на кованом кронштейне."""
        c, e = fr.ctx, fr.ectx
        c.new_path()
        c.move_to(x - 60, y)
        c.line_to(x + 60, y)
        c.move_to(x - 60, y)
        c.curve_to(x - 30, y + 30, x, y + 10, x + 20, y)
        c.set_line_width(7)
        src(c, INK)
        c.stroke()
        sw = 0.06 * math.sin(t * 1.3)
        with saved(c):
            c.translate(x + 30, y)
            c.rotate(sw)
            c.move_to(0, 0)
            c.line_to(0, 30)
            c.set_line_width(3)
            src(c, INK)
            c.stroke()
            c.new_path()
            c.move_to(-10, 30)
            c.line_to(10, 30)
            c.line_to(10, 50)
            c.curve_to(40, 60, 40, 130, 0, 130)
            c.curve_to(-40, 130, -40, 60, -10, 50)
            c.close_path()
            c.set_source(radial(-10, 80, 60, [(0, (0.6, 0.9, 0.8, 0.9)), (1, (0.2, 0.5, 0.45, 0.9))]))
            ink(c, None, lw=0, wob=0.3, seed=7, keep=True)
            c.fill_preserve()
            stroke(c, lw=1, wob=0, seed=7)
            ellipse(c, -14, 80, 6, 18, 0.2)
            src(c, (1, 1, 1, 0.6))
            c.fill()

    def draw_ground(self, fr, cam, t, foot_seed=1):
        cam.apply(fr)
        c = fr.ctx
        z = cam.zoom
        xmin = cam.cx - W / 2 / z - 300
        xmax = cam.cx + W / 2 / z + 300
        ybot = cam.cy + H / 2 / z + 200
        c.new_path()
        c.rectangle(xmin, -24, xmax - xmin, ybot + 24)
        c.set_source(linear(0, -24, 0, 500, [(0, hexc("b8c0d6")), (0.4, hexc("cfd6e6")), (1, hexc("aab2c8"))]))
        c.fill()
        # колеи от саней и бугорки
        src(c, alpha(hexc("8890a8"), 0.55))
        c.set_line_width(5)
        for k, yy in enumerate((60, 84, 210, 236)):
            c.new_path()
            c.move_to(xmin, yy)
            for q in range(int((xmax - xmin) / 60) + 2):
                xx = xmin + q * 60
                c.line_to(xx, yy + 3 * math.sin(xx * 0.01 + k))
            c.stroke()
        # следы
        i0 = int(math.floor(xmin / 70))
        for i in range(i0, int(xmax / 70) + 1):
            if rnd(i, foot_seed) < 0.5:
                continue
            fx = i * 70 + 30 * rnd(i, foot_seed + 1)
            fy = 20 + 260 * rnd(i, foot_seed + 2)
            with saved(c):
                c.translate(fx, fy)
                c.rotate(rnd(i, foot_seed + 3) * 0.6 - 0.3)
                ellipse(c, 0, 0, 13, 6)
                src(c, alpha(hexc("8a92aa"), 0.5))
                c.fill()
        # кромка у цоколя: тень
        c.set_source(linear(0, -24, 0, 40, [(0, (0.2, 0.22, 0.35, 0.5)), (1, (0.2, 0.22, 0.35, 0))]))
        c.rectangle(xmin, -24, xmax - xmin, 64)
        c.fill()

    def draw_fg(self, fr, cam, t, par=1.35, y_base=420):
        """Передний план: столбики с шапками снега, бочки, сугробы — тёмные силуэты."""
        cam.apply(fr, par=par)
        c = fr.ctx
        z = cam.zoom ** par
        xmin = cam.cx * par - W / 2 / z - 300
        xmax = cam.cx * par + W / 2 / z + 300
        i0 = int(math.floor(xmin / 900))
        for i in range(i0, int(xmax / 900) + 2):
            x = i * 900 + 300 * rnd(i, 50)
            kind = int(rnd(i, 51) * 3)
            col = hexc("17151f")
            rim = hexc("3a3a52")
            if kind == 0:
                # покосившийся забор с шапками снега
                for q in range(6):
                    px = x - 250 + q * 100
                    lean = (rnd(i * 10 + q, 52) - 0.5) * 0.12
                    with saved(c):
                        c.translate(px, y_base + 40)
                        c.rotate(lean)
                        c.new_path()
                        poly(c, [(-26, 0), (-26, -330 - 40 * rnd(q, 53)), (0, -360 - 40 * rnd(q, 53)), (26, -330 - 40 * rnd(q, 53)), (26, 0)])
                        src(c, col)
                        c.fill()
                        c.new_path()
                        ellipse(c, 0, -352 - 40 * rnd(q, 53), 24, 10)
                        src(c, hexc("5a6078"))
                        c.fill()
                c.new_path()
                c.rectangle(x - 290, y_base - 250, 560, 30)
                c.rectangle(x - 290, y_base - 120, 560, 30)
                src(c, col)
                c.fill()
            elif kind == 1:
                c.new_path()
                ellipse(c, x, y_base + 40, 300, 110)
                src(c, hexc("343a52"))
                c.fill()
                c.new_path()
                ellipse(c, x - 80, y_base - 10, 180, 70)
                src(c, hexc("3e445c"))
                c.fill()
            else:
                # бочка
                c.new_path()
                c.move_to(x - 70, y_base + 20)
                c.curve_to(x - 90, y_base - 80, x - 90, y_base - 140, x - 70, y_base - 230)
                c.line_to(x + 70, y_base - 230)
                c.curve_to(x + 90, y_base - 140, x + 90, y_base - 80, x + 70, y_base + 20)
                c.close_path()
                src(c, col)
                c.fill()
                src(c, rim)
                c.set_line_width(8)
                for yy in (y_base - 190, y_base - 40):
                    c.move_to(x - 80, yy)
                    c.line_to(x + 80, yy)
                c.stroke()
                c.new_path()
                ellipse(c, x, y_base - 236, 80, 24)
                src(c, hexc("5a6078"))
                c.fill()
