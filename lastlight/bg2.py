"""
Фоны (часть 2): мастерская стеклодува, Стена и равнина Погасших, колокольня, ворота.
"""
from __future__ import annotations

import math

import cairo

from core import (INK, TAU, H, W, alpha, catmull, circle, clamp, clipped, ellipse, fbm1, glow, hexc, ink, lerp,
                  linear, mix, noise1, occlude, poly, radial, rnd, rrect, saved, shade, smooth, spline, src, stroke, tube)
from bg import SNOW, WIN_WARM, Cam, dead_sun, ident, sky

FIRE = (1.0, 0.55, 0.22)


# --------------------------------------------------------------------------- #
# Мастерская стеклодува
# --------------------------------------------------------------------------- #
class Workshop:
    """Мир 1500 x 2400. Пол y=2000. Печь слева, полки справа, окошко вверху справа."""
    WW, WH = 1500, 2400
    FLOOR = 2000

    def __init__(self):
        self.cache = None
        self.furnace_mouth = (380, 1640)

    def _static(self):
        sc = 0.6
        base = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(self.WW * sc), int(self.WH * sc))
        c = cairo.Context(base)
        c.scale(sc, sc)
        F = self.FLOOR
        # стена из досок
        c.set_source(linear(0, 0, 0, F, [(0, hexc("3a2a26")), (1, hexc("5a4034"))]))
        c.rectangle(0, 0, self.WW, F)
        c.fill()
        src(c, alpha(INK, 0.55))
        c.set_line_width(3)
        for k in range(16):
            x = k * 96 + 10 * rnd(k, 1)
            c.move_to(x, 0)
            c.line_to(x + 4, F)
        c.stroke()
        src(c, alpha(hexc("1a100c"), 0.35))
        for k in range(60):
            x, y = self.WW * rnd(k, 2), F * rnd(k, 3)
            ellipse(c, x, y, 6, 3)
            c.fill()
        # балки
        for y in (180, 1080):
            c.new_path()
            rrect(c, -20, y, self.WW + 40, 70, 6)
            ink(c, hexc("2a1c16"), lw=1.2, seed=y)
        # кирпичная кладка вокруг печи
        c.new_path()
        rrect(c, 60, 820, 660, F - 820, 20)
        src(c, hexc("6a3a2a"))
        c.fill()
        with clipped(c, lambda cc: rrect(cc, 60, 820, 660, F - 820, 20)):
            src(c, alpha(hexc("2a120c"), 0.7))
            c.set_line_width(3)
            for k in range(int((F - 820) / 40) + 1):
                y = 820 + k * 40
                c.move_to(60, y)
                c.line_to(720, y)
                off = 40 if k % 2 else 0
                for q in range(9):
                    c.move_to(60 + off + q * 80, y)
                    c.line_to(60 + off + q * 80, y + 40)
            c.stroke()
            # копоть
            c.set_source(radial(380, 900, 500, [(0, (0.05, 0.03, 0.02, 0.8)), (1, (0.05, 0.03, 0.02, 0))]))
            c.paint()
        # печь-купол
        c.new_path()
        c.move_to(120, F)
        c.line_to(120, 1500)
        c.curve_to(120, 1160, 640, 1160, 640, 1500)
        c.line_to(640, F)
        c.close_path()
        ink(c, hexc("7a4632"), lw=1.3, seed=11)
        with clipped(c, lambda cc: (cc.move_to(120, F), cc.line_to(120, 1500), cc.curve_to(120, 1160, 640, 1160, 640, 1500),
                                    cc.line_to(640, F), cc.close_path())):
            src(c, alpha(hexc("3a1a10"), 0.6))
            c.set_line_width(2.5)
            for k in range(14):
                y = 1250 + k * 54
                c.move_to(100, y)
                c.line_to(660, y)
            c.stroke()
        # труба
        c.new_path()
        rrect(c, 330, 0, 100, 1240, 10)
        ink(c, hexc("3a3438"), lw=1.2, seed=12)
        src(c, alpha(hexc("6a6064"), 0.6))
        c.set_line_width(4)
        for y in range(80, 1240, 160):
            c.move_to(330, y)
            c.line_to(430, y)
        c.stroke()
        # пол
        c.set_source(linear(0, F, 0, self.WH, [(0, hexc("4a3428")), (1, hexc("2a1c16"))]))
        c.rectangle(0, F, self.WW, self.WH - F)
        c.fill()
        src(c, alpha(INK, 0.5))
        c.set_line_width(2.5)
        for k in range(10):
            y = F + 20 + k * k * 6
            c.move_to(0, y)
            c.line_to(self.WW, y)
        c.stroke()
        # коврик
        c.new_path()
        ellipse(c, 900, F + 200, 360, 90)
        ink(c, hexc("6a2a2a"), lw=1.0, seed=13)
        src(c, alpha(hexc("c09040"), 0.7))
        c.set_line_width(6)
        ellipse(c, 900, F + 200, 300, 70)
        c.stroke()
        # окошко вверху справа
        wx, wy, ww, wh = 1040, 300, 300, 360
        c.new_path()
        rrect(c, wx - 24, wy - 24, ww + 48, wh + 48, 10)
        ink(c, hexc("2a1c16"), lw=1.2, seed=14)
        c.new_path()
        c.rectangle(wx, wy, ww, wh)
        c.set_source(linear(0, wy, 0, wy + wh, [(0, hexc("141a34")), (1, hexc("2e3658"))]))
        c.fill()
        # стеллаж с посудой справа
        for k, y in enumerate((900, 1150, 1400)):
            c.new_path()
            rrect(c, 840, y, 620, 26, 4)
            ink(c, hexc("6a4a32"), lw=1.0, seed=20 + k)
            for q in range(2):
                c.new_path()
                poly(c, [(880 + q * 520, y + 26), (900 + q * 520, y + 26), (900 + q * 520, y + 80), (880 + q * 520, y + 60)])
                ink(c, hexc("4a3222"), lw=0.8, seed=25 + k + q)
        # верстак-марвер
        c.new_path()
        rrect(c, 760, 1690, 640, 40, 6)
        ink(c, hexc("6a6a72"), lw=1.1, seed=30)
        for q in (790, 1360):
            c.new_path()
            c.rectangle(q, 1730, 26, F - 1730 + 10)
            ink(c, hexc("3a2a20"), lw=1.0, seed=31 + q)
        # трубки-выдувалки у стены
        for q in range(4):
            x = 700 + q * 26
            c.new_path()
            c.move_to(x, F)
            c.line_to(x + 60 + q * 10, 1060)
            c.set_line_width(12)
            src(c, INK)
            c.stroke_preserve()
            c.set_line_width(7)
            src(c, hexc("7a7a84"))
            c.stroke()
        # клещи на гвоздях
        for q in range(3):
            x = 560 + q * 70
            with saved(c):
                c.translate(x, 860)
                c.rotate(0.1 * (q - 1))
                c.new_path()
                c.move_to(-8, 0)
                c.line_to(-14, 160)
                c.move_to(8, 0)
                c.line_to(14, 160)
                c.set_line_width(8)
                src(c, INK)
                c.stroke_preserve()
                c.set_line_width(4)
                src(c, hexc("5a5a64"))
                c.stroke()
        # пучки сухих трав под балкой
        for q in range(5):
            x = 760 + q * 120
            c.new_path()
            for k in range(7):
                c.move_to(x, 250)
                c.line_to(x - 30 + k * 10, 400 + 20 * rnd(k + q, 40))
            c.set_line_width(4)
            src(c, hexc("6a6a3a"))
            c.stroke()
            c.new_path()
            ellipse(c, x, 255, 14, 8)
            src(c, hexc("8a3a2a"))
            c.fill()
        self.cache = (base, sc)

    def bottles(self, fr, t):
        """Стеклянная посуда на полках: цветное стекло ловит блики."""
        c, e = fr.ctx, fr.ectx
        cols = [hexc("4aa088"), hexc("c88a30"), hexc("4a6ab0"), hexc("8a4a9a"), hexc("6ab0c0"), hexc("b04a3a")]
        for k, y in enumerate((900, 1150, 1400)):
            x = 860
            q = 0
            while x < 1430:
                w = 40 + 50 * rnd(k * 20 + q, 50)
                h = 70 + 110 * rnd(k * 20 + q, 51)
                col = cols[(k * 3 + q) % len(cols)]
                kind = int(rnd(k * 20 + q, 52) * 3)
                cx = x + w / 2
                c.new_path()
                if kind == 0:
                    c.move_to(cx - w * 0.15, y - h)
                    c.line_to(cx + w * 0.15, y - h)
                    c.line_to(cx + w * 0.15, y - h * 0.65)
                    c.curve_to(cx + w * 0.5, y - h * 0.55, cx + w * 0.5, y, cx + w * 0.4, y)
                    c.line_to(cx - w * 0.4, y)
                    c.curve_to(cx - w * 0.5, y, cx - w * 0.5, y - h * 0.55, cx - w * 0.15, y - h * 0.65)
                    c.close_path()
                elif kind == 1:
                    ellipse(c, cx, y - h * 0.35, w * 0.5, h * 0.35)
                    c.rectangle(cx - w * 0.12, y - h, w * 0.24, h * 0.4)
                else:
                    rrect(c, x + 2, y - h * 0.7, w - 4, h * 0.7, 8)
                c.set_source(linear(x, 0, x + w, 0, [(0, alpha(shade(col, 0.6), 0.85)), (0.4, alpha(shade(col, 1.3), 0.7)),
                                                     (1, alpha(shade(col, 0.5), 0.9))]))
                ink(c, None, lw=0, wob=0.3, seed=k * 30 + q, keep=True)
                c.fill_preserve()
                stroke(c, lw=0.8, wob=0, seed=k * 30 + q)
                # блик
                tw = 0.6 + 0.4 * math.sin(t * 1.2 + q * 2.1 + k)
                c.new_path()
                ellipse(c, cx - w * 0.22, y - h * 0.4, w * 0.06, h * 0.18)
                src(c, (1, 1, 1, 0.55))
                c.fill()
                ellipse(e, cx - w * 0.22, y - h * 0.4, w * 0.06, h * 0.18)
                e.set_source_rgba(1, 0.8, 0.6, 0.35 * tw)
                e.fill()
                x += w + 8
                q += 1

    def draw(self, fr, cam: Cam, t, fire=1.0):
        if self.cache is None:
            self._static()
        base, sc = self.cache
        m = cam.matrix()
        c = fr.ctx
        c.save()
        c.set_matrix(m)
        c.scale(1 / sc, 1 / sc)
        pat = cairo.SurfacePattern(base)
        pat.set_filter(cairo.FILTER_GOOD)
        c.set_source(pat)
        c.paint()
        c.restore()
        cam.apply(fr)
        e = fr.ectx
        # окно: снег за стеклом и иней
        wx, wy, ww, wh = 1040, 300, 300, 360
        with clipped(c, lambda cc: cc.rectangle(wx, wy, ww, wh)):
            for i in range(40):
                px = wx + (rnd(i, 60) * ww + t * 30 * (0.5 + rnd(i, 61))) % ww
                py = wy + (rnd(i, 62) * wh + t * 60 * (0.5 + rnd(i, 63))) % wh
                circle(c, px, py, 2 + 2 * rnd(i, 64))
                src(c, (0.8, 0.82, 0.9, 0.7))
                c.fill()
            c.set_source(radial(wx, wy + wh, ww * 0.9, [(0, (0.85, 0.92, 1.0, 0.6)), (1, (0.85, 0.92, 1.0, 0))]))
            c.paint()
            c.set_source(radial(wx + ww, wy, ww * 0.6, [(0, (0.85, 0.92, 1.0, 0.45)), (1, (0.85, 0.92, 1.0, 0))]))
            c.paint()
        src(c, hexc("2a1c16"))
        c.set_line_width(14)
        c.move_to(wx + ww / 2, wy)
        c.line_to(wx + ww / 2, wy + wh)
        c.move_to(wx, wy + wh / 2)
        c.line_to(wx + ww, wy + wh / 2)
        c.stroke()
        glow(fr.lctx, wx + ww / 2, wy + wh / 2, 500, (0.4, 0.5, 0.8), a=0.25)
        self.bottles(fr, t)
        # жерло печи
        mx, my = self.furnace_mouth
        fl = fire * (0.85 + 0.1 * math.sin(t * 13) * math.sin(t * 5.1) + 0.08 * fbm1(t * 6, 3))
        c.new_path()
        c.move_to(mx - 120, 1820)
        c.line_to(mx - 120, 1640)
        c.arc(mx, 1640, 120, math.pi, 0)
        c.line_to(mx + 120, 1820)
        c.close_path()
        c.set_source(radial(mx, 1720, 160, [(0, (1, 0.95, 0.7, 1)), (0.5, (1, 0.6, 0.2, 1)), (1, (0.6, 0.15, 0.05, 1))]))
        c.fill()
        # угли
        for i in range(16):
            px = mx - 100 + 200 * rnd(i, 70)
            py = 1790 + 20 * rnd(i, 71)
            circle(c, px, py, 10 + 8 * rnd(i, 72))
            src(c, (0.3 + 0.7 * rnd(i, 73) * fl, 0.08 + 0.3 * rnd(i, 74) * fl, 0.02, 1))
            c.fill()
        # языки пламени (эмиссия)
        for i in range(7):
            ph = t * (2.2 + rnd(i, 80)) + i
            fx_ = mx - 80 + i * 26 + 10 * math.sin(ph)
            h = (60 + 70 * (0.5 + 0.5 * math.sin(ph * 1.3))) * fl
            e.new_path()
            e.move_to(fx_ - 16, 1800)
            e.curve_to(fx_ - 18, 1800 - h * 0.5, fx_ + 8 * math.sin(ph), 1800 - h * 0.8, fx_ + 4 * math.sin(ph * 2), 1800 - h)
            e.curve_to(fx_ + 14, 1800 - h * 0.6, fx_ + 18, 1800 - h * 0.3, fx_ + 16, 1800)
            e.close_path()
            e.set_source(linear(0, 1800, 0, 1800 - h, [(0, (1, 0.8, 0.4, 0.8)), (1, (1, 0.35, 0.1, 0.0))]))
            e.fill()
        c.new_path()
        c.move_to(mx - 120, 1820)
        c.line_to(mx - 120, 1640)
        c.arc(mx, 1640, 120, math.pi, 0)
        c.line_to(mx + 120, 1820)
        stroke(c, lw=1.4, seed=90)
        glow(e, mx, 1720, 420, FIRE, a=0.45 * fl, falloff=2.0)
        glow(fr.lctx, mx, 1720, 1700, FIRE, a=0.75 * fl, falloff=1.35)
        glow(fr.lctx, mx, 1720, 520, (1, 0.7, 0.4), a=0.4 * fl, falloff=1.6)


# --------------------------------------------------------------------------- #
# Стена и равнина Погасших (вид со Стены наружу)
# --------------------------------------------------------------------------- #
class WallView:
    """Мир: горизонт y=900, равнина до y=2600, зубцы Стены на переднем плане ~y=2500+."""
    HZ = 900

    def __init__(self, seed=7):
        self.seed = seed
        self.crowd = []
        # толпа в перспективе: глубина z 0 (у стены) .. 1 (горизонт)
        n = 900
        for i in range(n):
            z = rnd(i, seed + 1) ** 1.6
            x = (rnd(i, seed + 2) - 0.5) * (5200 * (1 - z) + 1600 * z) + 700
            self.crowd.append((z, x, i))
        self.crowd.sort(key=lambda a: -a[0])

    def y_of(self, z):
        return lerp(2400, self.HZ + 10, z ** 0.55)

    def scale_of(self, z):
        return lerp(0.55, 0.03, z ** 0.45)

    def draw_land(self, fr, cam, t, sun_blink=0.0, sun_xy=(700, -350), sun_r=300):
        cam.apply(fr)
        c = fr.ctx
        sky(fr, -1800, self.HZ, top=hexc("070912"), mid=hexc("161628"), hor=hexc("34283a"), stars=0.9, t=t, x0=-3000,
            x1=4500, seed=self.seed)
        dead_sun(fr, sun_xy[0], sun_xy[1], sun_r, t, blink=sun_blink)
        # горы
        for layer, (col, amp) in enumerate(((hexc("1c1a28"), 260), (hexc("141320"), 160))):
            pts = [(-3000, self.HZ + 100)]
            for i in range(81):
                x = -3000 + i * 95
                y = self.HZ - 20 - amp * (0.5 + 0.5 * fbm1(i * 0.3, 90 + layer)) - 70 * abs(math.sin(i * 1.1 + layer))
                pts.append((x, y))
            pts.append((4600, self.HZ + 100))
            c.new_path()
            poly(c, pts)
            src(c, col)
            c.fill()
        # равнина
        c.set_source(linear(0, self.HZ, 0, 2600, [(0, hexc("1e2030")), (0.5, hexc("2a2e44")), (1, hexc("3a4060"))]))
        c.rectangle(-3000, self.HZ, 7600, 1800)
        c.fill()
        # сугробы-волны и мёртвые деревья
        for i in range(70):
            z = rnd(i, 30) ** 0.8
            y = self.y_of(z)
            x = (rnd(i, 31) - 0.5) * 6000 * (1 - z * 0.6) + 700
            s = self.scale_of(z)
            c.new_path()
            ellipse(c, x, y + 10 * s, 500 * s, 50 * s)
            src(c, alpha(hexc("4a5270"), 0.45))
            c.fill()
            if rnd(i, 32) < 0.35:
                hh = 420 * s * (0.6 + 0.6 * rnd(i, 33))
                c.set_line_width(max(1.0, 14 * s))
                src(c, hexc("12111a"))
                c.move_to(x, y)
                c.line_to(x + 10 * s, y - hh)
                c.move_to(x + 6 * s, y - hh * 0.55)
                c.line_to(x + 90 * s, y - hh * 0.85)
                c.move_to(x + 4 * s, y - hh * 0.35)
                c.line_to(x - 70 * s, y - hh * 0.6)
                c.move_to(x + 8 * s, y - hh * 0.8)
                c.line_to(x - 40 * s, y - hh)
                c.stroke()

    def draw_crowd(self, fr, cam, t, amount=1.0, approach=1.0, look=1.0, max_n=None, near_cut=0.0, wave_t=None):
        """amount — доля пришедших; look — повернули головы к зрителю (белые глаза)."""
        cam.apply(fr)
        c, e = fr.ctx, fr.ectx
        cnt = 0
        for (z0, x, i) in self.crowd:
            if rnd(i, 40) > amount:
                continue
            z = lerp(z0, z0 * 0.35 + 0.0, approach) if approach < 1 else z0 * 0.35
            if z < near_cut:
                continue
            y = self.y_of(z)
            s = self.scale_of(z)
            sway = math.sin(t * 0.6 + i) * 6 * s
            h = 560 * s * (0.85 + 0.3 * rnd(i, 41))
            w = 140 * s * (0.8 + 0.4 * rnd(i, 42))
            # силуэт: голова + плечи + балахон
            c.new_path()
            hx = x + sway
            c.move_to(x - w * 0.55, y)
            c.curve_to(x - w * 0.6, y - h * 0.4, x - w * 0.5, y - h * 0.72, hx - w * 0.32, y - h * 0.76)
            c.line_to(hx + w * 0.32, y - h * 0.76)
            c.curve_to(x + w * 0.5, y - h * 0.72, x + w * 0.6, y - h * 0.4, x + w * 0.55, y)
            c.close_path()
            path_body = c.copy_path()
            src(c, mix(hexc("1a1a24"), hexc("30323e"), rnd(i, 43)))
            c.fill()
            if s > 0.05:
                e.save()
                e.set_operator(cairo.OPERATOR_DEST_OUT)
                e.new_path()
                e.append_path(path_body)
                circle(e, hx, y - h * 0.86, w * 0.3)
                e.set_source_rgba(0, 0, 0, 1)
                e.fill()
                e.restore()
            circle(c, hx, y - h * 0.86, w * 0.27)
            src(c, hexc("8a96a8") if s > 0.08 else hexc("2a2a36"))
            c.fill()
            if s > 0.08:
                # волосы
                c.new_path()
                ellipse(c, hx, y - h * 0.9, w * 0.3, w * 0.22)
                src(c, hexc("3a3e4a"))
                c.fill()
            # глаза
            lk = clamp(look * 1.0 if wave_t is None else (look - (rnd(i, 44) * 0.6 + z * 0.4)) * 3)
            if lk > 0:
                ey = y - h * 0.86
                ex = hx
                for sx in (-1, 1):
                    gx = ex + sx * w * 0.1
                    r = max(0.9, w * 0.05)
                    circle(e, gx, ey, r)
                    e.set_source_rgba(0.85, 0.95, 1.0, 0.95 * lk)
                    e.fill()
                    if s > 0.04:
                        glow(e, gx, ey, r * 7, (0.6, 0.85, 1.0), a=0.35 * lk, falloff=2)
                if s > 0.06:
                    circle(c, ex - w * 0.1, ey, max(0.9, w * 0.05))
                    circle(c, ex + w * 0.1, ey, max(0.9, w * 0.05))
                    src(c, (0.9, 0.97, 1, lk))
                    c.fill()
            # пустое окошко-дыра на груди
            if s > 0.1:
                circle(c, hx, y - h * 0.55, w * 0.12)
                src(c, hexc("050508"))
                c.fill()
                c.new_path()
                circle(c, hx, y - h * 0.55, w * 0.12)
                src(c, hexc("5a564e"))
                c.set_line_width(max(1, w * 0.025))
                c.stroke()
            cnt += 1
            if max_n and cnt >= max_n:
                break

    def draw_parapet(self, fr, cam, t, y=2500):
        """Зубцы Стены на переднем плане."""
        cam.apply(fr)
        c = fr.ctx
        occlude(fr.ectx, lambda cc: cc.rectangle(-3000, y, 7600, 2000))
        for q in range(-10, 16):
            xq = q * 380
            occlude(fr.ectx, lambda cc: cc.rectangle(xq - 10, y - 270, 240, 280))
        c.new_path()
        c.rectangle(-3000, y, 7600, 2000)
        c.set_source(linear(0, y, 0, y + 600, [(0, hexc("3a3846")), (1, hexc("1e1c26"))]))
        c.fill()
        src(c, alpha(INK, 0.6))
        c.set_line_width(3)
        for k in range(10):
            yy = y + k * 60
            c.move_to(-3000, yy)
            c.line_to(4600, yy)
            for q in range(80):
                xx = -3000 + q * 120 + (60 if k % 2 else 0)
                c.move_to(xx, yy)
                c.line_to(xx, yy + 60)
        c.stroke()
        for q in range(-10, 16):
            x = q * 380
            c.new_path()
            poly(c, [(x, y + 4), (x, y - 240), (x + 220, y - 240), (x + 220, y + 4)])
            ink(c, hexc("403e4c"), lw=1.2, seed=q)
            with clipped(c, lambda cc: poly(cc, [(x, y + 4), (x, y - 240), (x + 220, y - 240), (x + 220, y + 4)])):
                src(c, alpha(INK, 0.5))
                c.set_line_width(2.5)
                for k in range(4):
                    c.move_to(x, y - 60 * k)
                    c.line_to(x + 220, y - 60 * k)
                c.move_to(x + 110, y - 240)
                c.line_to(x + 110, y - 180)
                c.move_to(x + 60, y - 120)
                c.line_to(x + 60, y - 60)
                c.stroke()
                c.set_source(linear(0, y - 240, 0, y - 120, [(0, (0.8, 0.85, 0.95, 0.4)), (1, (0.8, 0.85, 0.95, 0))]))
                c.paint()
            c.new_path()
            spline(c, [(x - 10, y - 236), (x + 40, y - 262), (x + 120, y - 256), (x + 200, y - 266), (x + 230, y - 236)],
                   closed=True, n=4)
            ink(c, SNOW, lw=0.9, seed=q + 50)
            # сосульки
            for k in range(5):
                ix = x + 20 + k * 45
                c.new_path()
                c.move_to(ix - 5, y - 236)
                c.line_to(ix + 5, y - 236)
                c.line_to(ix, y - 236 + 20 + 30 * rnd(q * 5 + k, 9))
                c.close_path()
                ink(c, hexc("c8d8ea"), lw=0.5, seed=q * 5 + k, wob=0.2)


# --------------------------------------------------------------------------- #
# Колокольня на Стене
# --------------------------------------------------------------------------- #
def bell_tower(fr, cam, t, swing=0.0, strike=0.0):
    """Крупный план: колокол в арке. swing — угол качания (рад)."""
    cam.apply(fr)
    c, e = fr.ctx, fr.ectx
    sky(fr, -1200, 1400, top=hexc("0a0c1c"), mid=hexc("1e1a30"), hor=hexc("3a2838"), stars=0.7, t=t, x0=-1500, x1=2500,
        seed=11)
    dead_sun(fr, 760, 250, 85, t, halo_k=0.8)
    # кладка башни с аркой
    c.new_path()
    c.rectangle(-1500, -600, 4000, 3600)
    c.move_to(150, 1900)
    c.line_to(150, 500)
    c.arc(540, 500, 390, math.pi, 0)
    c.line_to(930, 1900)
    c.close_path()
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.set_source(linear(0, -600, 0, 2400, [(0, hexc("4a4656")), (1, hexc("2a2834"))]))
    c.fill()
    c.set_fill_rule(cairo.FILL_RULE_WINDING)
    occlude(e, lambda cc: (cc.rectangle(-1500, -600, 4000, 3600), cc.move_to(150, 1900), cc.line_to(150, 500),
                           cc.arc(540, 500, 390, math.pi, 0), cc.line_to(930, 1900), cc.close_path()), even_odd=True)
    with clipped(c, lambda cc: (cc.rectangle(-1500, -600, 4000, 3600), cc.move_to(150, 1900), cc.line_to(150, 500),
                                cc.arc(540, 500, 390, math.pi, 0), cc.line_to(930, 1900), cc.close_path(),
                                cc.set_fill_rule(cairo.FILL_RULE_EVEN_ODD))):
        src(c, alpha(INK, 0.55))
        c.set_line_width(3)
        for k in range(50):
            y = -600 + k * 60
            c.move_to(-1500, y)
            c.line_to(2500, y)
            for q in range(40):
                x = -1500 + q * 110 + (55 if k % 2 else 0)
                c.move_to(x, y)
                c.line_to(x, y + 60)
        c.stroke()
    c.set_fill_rule(cairo.FILL_RULE_WINDING)
    # клинчатые камни арки
    for k in range(17):
        a = math.pi + math.pi * k / 16
        x0, y0 = 540 + math.cos(a) * 390, 500 + math.sin(a) * 390
        x1, y1 = 540 + math.cos(a) * 470, 500 + math.sin(a) * 470
        c.new_path()
        c.move_to(x0, y0)
        c.line_to(x1, y1)
        c.set_line_width(5)
        src(c, INK)
        c.stroke()
    c.new_path()
    c.arc(540, 500, 470, math.pi, 0)
    c.set_line_width(6)
    c.stroke()
    # снег на карнизе арки
    c.new_path()
    c.move_to(90, 1900)
    c.rectangle(60, 1880, 960, 40)
    ink(c, SNOW, lw=0.9, seed=5)
    # балка и колокол
    c.new_path()
    rrect(c, 120, 300, 840, 60, 8)
    ink(c, hexc("3a2a20"), lw=1.1, seed=6)
    with saved(c), saved(e):
        for cc in (c, e):
            cc.translate(540, 330)
            cc.rotate(swing)
        # ярмо
        c.new_path()
        rrect(c, -70, -10, 140, 60, 10)
        ink(c, hexc("2a201a"), lw=1.0, seed=7)
        # колокол
        bell = lambda cc: (cc.move_to(-60, 40), cc.curve_to(-170, 70, -150, 380, -280, 560),
                           cc.curve_to(-140, 620, 140, 620, 280, 560), cc.curve_to(150, 380, 170, 70, 60, 40), cc.close_path())
        c.new_path()
        bell(c)
        c.set_source(linear(-280, 0, 280, 0, [(0, hexc("4a3216")), (0.3, hexc("c8903e")), (0.45, hexc("f0c070")),
                                              (0.7, hexc("8a5a24")), (1, hexc("3a2410"))]))
        c.fill()
        with clipped(c, bell):
            # пояса с надписью
            for yy in (180, 460):
                c.new_path()
                c.rectangle(-300, yy, 600, 26)
                src(c, alpha(hexc("5a3a16"), 0.8))
                c.fill()
                src(c, alpha(hexc("f0c070"), 0.7))
                for q in range(20):
                    c.rectangle(-260 + q * 26, yy + 8, 12, 10)
                c.fill()
            # патина
            for q in range(12):
                px, py = -200 + 400 * rnd(q, 3), 100 + 450 * rnd(q, 4)
                c.set_source(radial(px, py, 60, [(0, (0.2, 0.45, 0.4, 0.45)), (1, (0.2, 0.45, 0.4, 0))]))
                circle(c, px, py, 60)
                c.fill()
            # иней
            c.set_source(linear(0, 40, 0, 200, [(0, (0.85, 0.9, 1, 0.5)), (1, (0.85, 0.9, 1, 0))]))
            c.paint()
        c.new_path()
        bell(c)
        stroke(c, lw=1.4, seed=8)
        c.new_path()
        ellipse(c, 0, 568, 280, 40)
        src(c, hexc("120a06"))
        c.fill()
        # язык
        tongue_a = -swing * 0.7 + 0.25 * math.sin(t * 3) * strike
        with saved(c):
            c.translate(0, 120)
            c.rotate(tongue_a)
            c.new_path()
            c.rectangle(-8, 0, 16, 420)
            ink(c, hexc("3a3036"), lw=0.9, seed=9)
            c.new_path()
            circle(c, 0, 440, 34)
            ink(c, hexc("4a4048"), lw=0.9, seed=10)
        # блик по удару
        if strike > 0:
            glow(e, -120, 300, 260, (1, 0.8, 0.5), a=0.3 * strike)
    # верёвка
    c.new_path()
    c.move_to(540 + 200 * math.sin(swing), 400)
    c.curve_to(560, 1200, 600, 1600, 620 - 60 * swing, 2400)
    c.set_line_width(14)
    src(c, INK)
    c.stroke_preserve()
    c.set_line_width(8)
    src(c, hexc("b09a6a"))
    c.stroke()


# --------------------------------------------------------------------------- #
# Ворота в Стене (вид из города)
# --------------------------------------------------------------------------- #
def gate(fr, cam, t, open_k=0.6):
    cam.apply(fr)
    c, e = fr.ctx, fr.ectx
    sky(fr, -1600, 400, top=hexc("090b18"), mid=hexc("1a1a2e"), hor=hexc("2e2638"), stars=0.6, t=t, x0=-1500, x1=2600,
        seed=21)
    dead_sun(fr, 260, -1100, 170, t, halo_k=0.8)
    # стена
    c.new_path()
    c.rectangle(-1600, -380, 4200, 2600)
    c.set_source(linear(0, -380, 0, 1700, [(0, hexc("3e3a4a")), (1, hexc("24222e"))]))
    c.fill()
    src(c, alpha(INK, 0.5))
    c.set_line_width(3)
    for k in range(40):
        y = -380 + k * 64
        c.move_to(-1600, y)
        c.line_to(2600, y)
        for q in range(36):
            x = -1600 + q * 130 + (65 if k % 2 else 0)
            c.move_to(x, y)
            c.line_to(x, y + 64)
    c.stroke()
    # зубцы
    for q in range(-6, 14):
        x = q * 240
        c.new_path()
        poly(c, [(x, -376), (x, -520), (x + 140, -520), (x + 140, -376)])
        ink(c, hexc("3a3646"), lw=1.0, seed=q)
        c.new_path()
        rrect(c, x - 6, -536, 152, 22, 8)
        src(c, SNOW)
        c.fill()
    # арка ворот
    gx, gw, gtop, gbot = 540, 640, 250, 1700
    arch = lambda cc: (cc.move_to(gx - gw / 2, gbot), cc.line_to(gx - gw / 2, gtop + gw / 2),
                       cc.arc(gx, gtop + gw / 2, gw / 2, math.pi, 0), cc.line_to(gx + gw / 2, gbot), cc.close_path())
    c.new_path()
    arch(c)
    c.set_source(linear(0, gtop, 0, gbot, [(0, hexc("06060a")), (1, hexc("14161e"))]))
    c.fill()
    # туман за воротами
    with clipped(c, arch):
        for i in range(8):
            px = gx + (rnd(i, 5) - 0.5) * gw + 40 * math.sin(t * 0.3 + i)
            py = gbot - 120 - 300 * rnd(i, 6)
            c.set_source(radial(px, py, 260, [(0, (0.45, 0.5, 0.65, 0.35)), (1, (0.45, 0.5, 0.65, 0))]))
            circle(c, px, py, 260)
            c.fill()
        # далёкие белые глаза в темноте
        for i in range(6):
            ex = gx + (rnd(i, 7) - 0.5) * gw * 0.8
            ey = gbot - 250 - 200 * rnd(i, 8)
            for sx in (-1, 1):
                circle(e, ex + sx * 5, ey, 2.2)
                e.set_source_rgba(0.85, 0.95, 1, 0.5 + 0.3 * math.sin(t + i))
                e.fill()
    # створки, открытые внутрь
    for side in (-1, 1):
        ang = open_k * 0.9
        w = gw / 2 * math.cos(ang) * 0.9
        x0 = gx + side * gw / 2
        x1 = x0 - side * w
        c.new_path()
        poly(c, [(x0, gbot), (x0, gtop + gw / 2 - 20), (x1, gtop + gw / 2 + 40 + 60 * open_k), (x1, gbot + 40)])
        ink(c, hexc("3a2a1e"), lw=1.2, seed=30 + side)
        src(c, alpha(INK, 0.7))
        c.set_line_width(10)
        for k in range(4):
            yy = lerp(gtop + gw / 2 + 60, gbot - 60, k / 3)
            c.move_to(x0, yy)
            c.line_to(x1, yy + 30 * open_k)
        c.stroke()
        src(c, hexc("5a5a64"))
        for k in range(4):
            yy = lerp(gtop + gw / 2 + 60, gbot - 60, k / 3)
            for q in range(4):
                circle(c, lerp(x0, x1, q / 3 + 0.05), yy + 30 * open_k * q / 3, 6)
            c.fill()
    # клинчатая арка
    c.new_path()
    c.arc(gx, gtop + gw / 2, gw / 2 + 70, math.pi, 0)
    c.set_line_width(90)
    src(c, hexc("4a4656"))
    c.stroke()
    for k in range(15):
        a = math.pi + math.pi * k / 14
        c.move_to(gx + math.cos(a) * (gw / 2 + 25), gtop + gw / 2 + math.sin(a) * (gw / 2 + 25))
        c.line_to(gx + math.cos(a) * (gw / 2 + 115), gtop + gw / 2 + math.sin(a) * (gw / 2 + 115))
    c.set_line_width(4)
    src(c, INK)
    c.stroke()
    # земля
    c.new_path()
    c.rectangle(-1600, gbot, 4200, 1500)
    c.set_source(linear(0, gbot, 0, gbot + 900, [(0, hexc("8890aa")), (1, hexc("c0c8da"))]))
    c.fill()
    # колея к воротам
    src(c, alpha(hexc("6a7290"), 0.6))
    c.set_line_width(14)
    for sx in (-1, 1):
        c.move_to(gx + sx * 120, gbot)
        c.line_to(gx + sx * 420, gbot + 1400)
    c.stroke()
