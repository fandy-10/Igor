"""
Плоская 2D-рисовка «от руки» на pycairo: толстый неровный контур, заливка без
градиентов, крупные круглые головы, белые глаза с точкой-зрачком.

Все персонажи рисуются в своей системе координат: центр головы в (0, 0),
радиус головы около 100. Сцена ставит их через ctx.translate/scale.
"""
from __future__ import annotations

import math
import random

import cairo
import numpy as np

OUT = (0.13, 0.10, 0.11)          # цвет контура
LW = 5.0                          # толщина контура


def hexc(h: str, a: float | None = None):
    h = h.lstrip("#")
    c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return c if a is None else (*c, a)


def mix(c1, c2, k):
    return tuple(a + (b - a) * k for a, b in zip(c1, c2))


# --------------------------------------------------------------------------- #
# «Дрожащие» контуры
# --------------------------------------------------------------------------- #
BOIL = {"frame": 0, "every": 4}  # «кипение» линий: узор контура меняется раз в every кадров


def _resample(pts, closed, step=7.0):
    pts = [tuple(p) for p in pts]
    if closed:
        pts = pts + [pts[0]]
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(d / step))
        for i in range(n):
            k = i / n
            out.append((x0 + (x1 - x0) * k, y0 + (y1 - y0) * k))
    if not closed:
        out.append(pts[-1])
    return np.array(out, dtype=float)


def _jitter(pts, closed, seed, amp):
    if amp <= 0 or len(pts) < 8:
        return pts
    boil = (BOIL["frame"] // BOIL.get("every", 4)) % 3
    rng = np.random.default_rng((seed * 7919 + boil * 104729) & 0xFFFFFFFF)
    n = len(pts)
    noise = rng.normal(0, 1, (n, 2))
    k = 5
    ker = np.ones(k) / k
    if closed:
        pad = np.concatenate([noise[-k:], noise, noise[:k]])
        sm = np.stack([np.convolve(pad[:, i], ker, "same")[k:-k] for i in range(2)], 1)
    else:
        sm = np.stack([np.convolve(noise[:, i], ker, "same") for i in range(2)], 1)
    return pts + sm * amp


def path_smooth(ctx, pts, closed=True):
    """Сглаженный путь через точки (квадратичные сплайны через середины)."""
    p = pts
    n = len(p)
    if n < 3:
        ctx.move_to(*p[0])
        for q in p[1:]:
            ctx.line_to(*q)
        if closed:
            ctx.close_path()
        return
    if closed:
        mids = [((p[i][0] + p[(i + 1) % n][0]) / 2, (p[i][1] + p[(i + 1) % n][1]) / 2) for i in range(n)]
        ctx.move_to(*mids[-1])
        for i in range(n):
            c = p[i]
            a = mids[i - 1]
            b = mids[i]
            ctx.curve_to(a[0] + 2 / 3 * (c[0] - a[0]), a[1] + 2 / 3 * (c[1] - a[1]),
                         b[0] + 2 / 3 * (c[0] - b[0]), b[1] + 2 / 3 * (c[1] - b[1]), *b)
        ctx.close_path()
    else:
        ctx.move_to(*p[0])
        for i in range(1, n - 1):
            c = p[i]
            a = ((p[i - 1][0] + c[0]) / 2, (p[i - 1][1] + c[1]) / 2) if i > 1 else p[0]
            b = ((c[0] + p[i + 1][0]) / 2, (c[1] + p[i + 1][1]) / 2) if i < n - 2 else p[-1]
            ctx.curve_to(a[0] + 2 / 3 * (c[0] - a[0]), a[1] + 2 / 3 * (c[1] - a[1]),
                         b[0] + 2 / 3 * (c[0] - b[0]), b[1] + 2 / 3 * (c[1] - b[1]), *b)


_seed_counter = [0]


# Автоматический объём: тень с одной стороны и холодный контровой свет с другой.
# Включается серией (SHADE["on"] = True); работает только для непрозрачных фигур среднего размера.
SHADE = {"on": False, "shadow": (0.08, 0.08, 0.22, 0.22), "rim": (0.85, 0.92, 1.0, 0.32),
         "dx": 0.07, "rim_dx": 0.035, "min": 16, "max": 560}


def _shade(ctx, p, fill):
    if len(fill) == 4 and fill[3] < 0.98:
        return
    xs, ys = p[:, 0], p[:, 1]
    w, h = xs.max() - xs.min(), ys.max() - ys.min()
    dw, dh = ctx.user_to_device_distance(w, h)
    size = max(abs(dw), abs(dh))
    if not (SHADE["min"] < size < SHADE["max"]):
        return
    big = (xs.min() - w, ys.min() - h, 3 * w, 3 * h)
    for (ox, oy), col in (((-SHADE["dx"] * w, -SHADE["dx"] * h), SHADE["shadow"]),
                          ((SHADE["rim_dx"] * w, SHADE["rim_dx"] * h), SHADE["rim"])):
        ctx.save()
        path_smooth(ctx, p, True)
        ctx.clip()
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        ctx.rectangle(*big)
        ctx.save()
        ctx.translate(ox, oy)
        path_smooth(ctx, p, True)
        ctx.restore()
        ctx.set_source_rgba(*col)
        ctx.fill()
        ctx.restore()


def shape(ctx, pts, fill=None, stroke=OUT, lw=LW, closed=True, seed=None, amp=1.1, step=7.0, shade=True):
    if seed is None:
        seed = hash(tuple(map(tuple, np.round(np.array(pts[:3]), 1)))) & 0xFFFF
    p = _jitter(_resample(pts, closed, step), closed, seed, amp)
    path_smooth(ctx, p, closed)
    if fill is not None and closed:
        ctx.set_source_rgba(*fill) if len(fill) == 4 else ctx.set_source_rgb(*fill)
        ctx.fill()
        if SHADE["on"] and shade and len(p) >= 8:
            _shade(ctx, p, fill)
        path_smooth(ctx, p, closed)
    if stroke is not None:
        ctx.set_source_rgba(*stroke) if len(stroke) == 4 else ctx.set_source_rgb(*stroke)
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    else:
        ctx.new_path()


def ell(cx, cy, rx, ry, n=48, a0=0.0, a1=2 * math.pi):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n)]


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def rrect(x, y, w, h, r, n=6):
    pts = []
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def line(ctx, pts, color=OUT, lw=LW, seed=1, amp=0.8):
    shape(ctx, pts, None, color, lw, closed=False, seed=seed, amp=amp)


def plain_rect(ctx, x, y, w, h, color):
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgba(*color) if len(color) == 4 else ctx.set_source_rgb(*color)
    ctx.fill()


def radial_glow(ctx, cx, cy, r, color, alpha):
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
    g.add_color_stop_rgba(0, *color, alpha)
    g.add_color_stop_rgba(1, *color, 0)
    ctx.set_source(g)
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.fill()


# --------------------------------------------------------------------------- #
# Части лица
# --------------------------------------------------------------------------- #
def eyes(ctx, st, dx=42, y=-10, r=30, white=(0.98, 0.97, 0.94), pupils=True, seed=10,
         lid_color=None):
    blink = st.get("blink", 0.0)
    look = st.get("look", (0, 0))
    wide = st.get("wide", 1.0)
    for side in (-1, 1):
        cx = side * dx
        rr = r * wide
        if blink > 0.5:
            line(ctx, [(cx - rr, y), (cx, y + rr * 0.35), (cx + rr, y)], lw=LW, seed=seed + side)
            continue
        shape(ctx, ell(cx, y, rr, rr * 1.05), white, seed=seed + side)
        if pupils:
            px, py = cx + look[0] * rr * 0.45, y + look[1] * rr * 0.45
            ctx.set_source_rgb(*OUT)
            ctx.arc(px, py, max(4.5, rr * 0.17), 0, 2 * math.pi)
            ctx.fill()
        if lid_color is not None:
            # тяжёлые веки (усталость/страх)
            shape(ctx, ell(cx, y - rr * 0.15, rr * 1.02, rr * 0.55, a0=math.pi, a1=2 * math.pi) + [(cx + rr, y - rr * 0.1)],
                  lid_color, seed=seed + 5 + side, lw=4)


def brows(ctx, kind="neutral", dx=42, y=-62, w=26, color=OUT, lw=6):
    for side in (-1, 1):
        cx = side * dx
        if kind == "worried":      # домиком
            pts = [(cx - side * w, y + 4), (cx + side * w * 0.2, y - 8), (cx + side * w, y - 2)]
            pts = [(cx + side * w, y + 8), (cx - side * w * 0.2, y - 4), (cx - side * w, y - 12)] if side < 0 else \
                [(cx - side * w, y - 12), (cx + side * w * 0.2, y - 4), (cx + side * w, y + 8)]
            pts = [(cx - w, y + (8 if side < 0 else -12)), (cx, y - 6), (cx + w, y + (-12 if side < 0 else 8))]
        elif kind == "angry":
            pts = [(cx - w, y + (-8 if side < 0 else 8)), (cx + w, y + (8 if side < 0 else -8))]
        else:
            pts = [(cx - w, y + 2), (cx, y - 5), (cx + w, y + 2)]
        line(ctx, pts, color, lw, seed=30 + side)


def nose_hook(ctx, x=4, y=8, s=1.0):
    line(ctx, [(x - 2 * s, y - 14 * s), (x + 10 * s, y + 12 * s), (x - 6 * s, y + 18 * s)], lw=4.5, seed=40)


def mouth(ctx, st, y=55, w=26, color=(0.45, 0.12, 0.14)):
    m = st.get("mouth", 0.0)
    kind = st.get("mouth_kind", "line")
    if m > 0.12 or kind == "O":
        h = 10 + 26 * max(m, 0.45 if kind == "O" else 0)
        ww = w * (0.55 if kind == "O" else 0.75 + 0.2 * m)
        shape(ctx, ell(0, y + h * 0.3, ww, h), color, seed=50, lw=4.5)
        if h > 18:
            shape(ctx, ell(0, y + h * 0.3 + h * 0.5, ww * 0.6, h * 0.35, a0=math.pi * 1.1, a1=math.pi * 1.9),
                  (0.85, 0.42, 0.45), stroke=None)
    elif kind == "frown":
        line(ctx, [(-w, y + 8), (0, y - 2), (w, y + 8)], seed=51)
    elif kind == "smile":
        line(ctx, [(-w, y - 4), (0, y + 8), (w, y - 4)], seed=52)
    else:
        line(ctx, [(-w * 0.8, y), (0, y + 2), (w * 0.8, y)], seed=53)


def blush(ctx, dx=62, y=30, color=(0.95, 0.52, 0.55), a=0.45):
    for side in (-1, 1):
        ctx.set_source_rgba(*color, a)
        ctx.save()
        ctx.translate(side * dx, y)
        ctx.scale(1.4, 0.8)
        ctx.arc(0, 0, 16, 0, 2 * math.pi)
        ctx.restore()
        ctx.fill()


def sweat(ctx, x, y, s=1.0):
    pts = [(x, y - 22 * s), (x + 11 * s, y), (x + 9 * s, y + 9 * s), (x, y + 13 * s), (x - 9 * s, y + 9 * s), (x - 11 * s, y)]
    shape(ctx, pts, (0.72, 0.88, 1.0), lw=3.5, seed=60)
    ctx.set_source_rgba(1, 1, 1, 0.8)
    ctx.arc(x - 3 * s, y + 2 * s, 3 * s, 0, 2 * math.pi)
    ctx.fill()


def drops(ctx, t, x, y, n=3, spread=30, speed=260, fall=160, seed=0, color=(0.62, 0.8, 0.95), size=1.0):
    """Падающие капли (вода стекает с персонажа)."""
    rnd = random.Random(seed)
    for i in range(n):
        ph = rnd.random()
        ox = rnd.uniform(-spread, spread)
        per = fall / speed
        k = ((t / per) + ph) % 1.0
        yy = y + k * fall
        a = 1 - k
        s = size * (0.8 + 0.4 * rnd.random())
        pts = [(x + ox, yy - 10 * s), (x + ox + 5 * s, yy + 2 * s), (x + ox, yy + 7 * s), (x + ox - 5 * s, yy + 2 * s)]
        shape(ctx, pts, (*color, a), (*OUT, a * 0.9), lw=2.2, seed=70 + i, amp=0.3)


# --------------------------------------------------------------------------- #
# Персонажи
# --------------------------------------------------------------------------- #
SKIN_MILA = hexc("f2b48a")
HAIR_MILA = hexc("d4572a")
COAT_MILA = hexc("f0bf3a")

SKIN_VALYA = hexc("e8ab88")
HAIR_VALYA = hexc("a9a4a6")
COAT_VALYA = hexc("ece8de")
DRESS_VALYA = hexc("3f6e8c")

SKIN_POST = hexc("9fb4c6")
COAT_POST = hexc("27344d")
BAG_POST = hexc("6b4a2e")


def mila(ctx, st):
    """Мила, 10 лет: рыжее каре с чёлкой, веснушки, жёлтый дождевик."""
    t = st.get("t", 0.0)
    wet = st.get("wet", False)
    body = st.get("body", True)
    if body:
        # капюшон за спиной и дождевик
        shape(ctx, [(-150, 330), (-118, 120), (-60, 92), (60, 92), (118, 120), (150, 330)], COAT_MILA, seed=101)
        line(ctx, [(0, 110), (0, 330)], lw=4, seed=102)
        for yy in (160, 215, 270):
            shape(ctx, ell(-14, yy, 6, 6, n=12), hexc("c9902a"), lw=3, seed=103 + yy)
        shape(ctx, [(-58, 96), (0, 135), (58, 96), (40, 84), (-40, 84)], hexc("e2ad2a"), seed=104)
        if st.get("arms", True):
            shape(ctx, [(-120, 140), (-150, 260), (-128, 268), (-100, 170)], COAT_MILA, seed=105)
            shape(ctx, [(120, 140), (150, 260), (128, 268), (100, 170)], COAT_MILA, seed=106)
    # волосы сзади (каре)
    shape(ctx, [(-122, 40), (-128, -40), (-104, -104), (-50, -132), (0, -138), (50, -132), (104, -104),
                (128, -40), (122, 40), (96, 58), (70, 30), (-70, 30), (-96, 58)], HAIR_MILA, seed=110)
    # лицо
    shape(ctx, ell(0, 0, 100, 104), SKIN_MILA, seed=111)
    # чёлка
    shape(ctx, [(-104, -40), (-100, -90), (-60, -122), (0, -130), (60, -122), (100, -90), (104, -40),
                (80, -56), (54, -46), (30, -58), (0, -50), (-28, -58), (-54, -46), (-80, -56)], HAIR_MILA, seed=112)
    # веснушки
    ctx.set_source_rgba(*hexc("b5683f"), 0.85)
    for x, y in ((-62, 26), (-50, 36), (-70, 40), (62, 26), (50, 36), (70, 40)):
        ctx.arc(x, y, 3.2, 0, 2 * math.pi)
        ctx.fill()
    blush(ctx, 64, 34)
    eyes(ctx, st, dx=40, y=-6, r=29, seed=113)
    brows(ctx, st.get("brows", "neutral"), dx=40, y=-56, w=22, color=hexc("8a3a1c"))
    nose_hook(ctx, 3, 18, 0.9)
    mouth(ctx, st, y=56, w=22)
    if st.get("sweat"):
        sweat(ctx, 92, -40 + 6 * math.sin(t * 3))
    if wet:
        # мокрые пряди и капли
        drops(ctx, t, 0, 70, n=4, spread=90, speed=300, fall=220, seed=3)
        drops(ctx, t + 0.3, -110, 40, n=2, spread=10, speed=280, fall=200, seed=4)
        drops(ctx, t + 0.6, 110, 40, n=2, spread=10, speed=280, fall=200, seed=5)


def valya(ctx, st):
    """Тётя Валя, фельдшер: полная, седой пучок, круглые очки, белый халат, родинка."""
    t = st.get("t", 0.0)
    if st.get("body", True):
        shape(ctx, [(-190, 360), (-160, 130), (-80, 96), (80, 96), (160, 130), (190, 360)], COAT_VALYA, seed=201)
        shape(ctx, [(-46, 98), (0, 160), (46, 98)], DRESS_VALYA, seed=202)
        line(ctx, [(0, 160), (0, 360)], lw=4, seed=203)
        # воротник
        shape(ctx, [(-80, 96), (-30, 160), (-46, 98)], hexc("dcd7cb"), seed=204)
        shape(ctx, [(80, 96), (30, 160), (46, 98)], hexc("dcd7cb"), seed=205)
        # красный крест на кармане
        shape(ctx, rect(70, 200, 56, 46), hexc("f7f4ec"), seed=206, lw=4)
        ctx.set_source_rgb(*hexc("d8392b"))
        ctx.rectangle(92, 206, 12, 34)
        ctx.rectangle(81, 217, 34, 12)
        ctx.fill()
        for yy in (190, 250, 310):
            shape(ctx, ell(-12, yy, 6, 6, n=12), hexc("bdb6a6"), lw=3, seed=207 + yy)
        if st.get("arms", True):
            if st.get("finger_up"):
                shape(ctx, [(160, 135), (200, 40), (222, 46), (190, 150)], COAT_VALYA, seed=208)
                shape(ctx, ell(214, 30, 16, 18), SKIN_VALYA, seed=209)
                shape(ctx, [(208, 18), (210, -28), (222, -28), (222, 18)], SKIN_VALYA, seed=210, lw=4)
            else:
                shape(ctx, [(160, 135), (195, 290), (170, 298), (138, 170)], COAT_VALYA, seed=211)
            shape(ctx, [(-160, 135), (-195, 290), (-170, 298), (-138, 170)], COAT_VALYA, seed=212)
    # пучок
    shape(ctx, ell(0, -138, 46, 36), HAIR_VALYA, seed=213)
    # шея/второй подбородок
    shape(ctx, ell(0, 0, 112, 106), SKIN_VALYA, seed=214)
    shape(ctx, [(-104, -10), (-100, -70), (-56, -104), (0, -112), (56, -104), (100, -70), (104, -10),
                (84, -40), (40, -70), (0, -74), (-40, -70), (-84, -40)], HAIR_VALYA, seed=215)
    line(ctx, [(-40, 92), (0, 100), (40, 92)], lw=3.5, seed=216)
    blush(ctx, 70, 34, a=0.35)
    eyes(ctx, st, dx=44, y=-8, r=25, seed=217)
    # очки
    for side in (-1, 1):
        shape(ctx, ell(side * 44, -8, 38, 36), (0.85, 0.92, 1.0, 0.18), lw=4.5, seed=218 + side)
        ctx.set_source_rgba(1, 1, 1, 0.55)
        ctx.set_line_width(3)
        ctx.arc(side * 44 + 12, -22, 14, math.radians(-80), math.radians(-20))
        ctx.stroke()
    line(ctx, [(-8, -10), (0, -14), (8, -10)], lw=4, seed=220)
    brows(ctx, st.get("brows", "angry"), dx=44, y=-60, w=24, color=hexc("6f6a6c"))
    nose_hook(ctx, 3, 22, 1.0)
    mouth(ctx, st, y=60, w=24)
    # родинка
    ctx.set_source_rgb(*hexc("5a3324"))
    ctx.arc(-58, 46, 5, 0, 2 * math.pi)
    ctx.fill()


def postman(ctx, st):
    """Почтальон-утопленник: бледно-синий, вытянутое лицо, белые глаза без зрачков,
    мокрая фуражка, тина на плечах, с него всё время течёт вода."""
    t = st.get("t", 0.0)
    if st.get("body", True):
        # длинное пальто
        shape(ctx, [(-130, 640), (-120, 190), (-70, 150), (70, 150), (120, 190), (130, 640)], COAT_POST, seed=301)
        line(ctx, [(0, 170), (0, 640)], (0.08, 0.1, 0.16), 4, seed=302)
        for yy in (230, 320, 410, 500):
            shape(ctx, ell(-16, yy, 7, 7, n=12), hexc("b8963c"), lw=3, seed=303 + yy)
        # ремень сумки и сумка
        shape(ctx, [(-70, 160), (90, 430), (110, 420), (-50, 150)], BAG_POST, seed=304, lw=4)
        shape(ctx, rrect(40, 400, 130, 110, 14), BAG_POST, seed=305)
        shape(ctx, [(52, 400), (158, 400), (150, 450), (60, 450)], hexc("5a3c24"), seed=306, lw=4)
        for i, c in enumerate(("ece4cf", "d9cfb8")):
            shape(ctx, rect(66 + i * 30, 376 - i * 8, 56, 34), hexc(c), seed=307 + i, lw=3.5)
        # тина
        for x0, ln in ((-100, 90), (-80, 130), (90, 110), (110, 70)):
            line(ctx, [(x0, 170), (x0 + 6, 170 + ln * 0.5), (x0 - 4, 170 + ln)], hexc("4f7a4a"), 6, seed=308 + x0)
        # руки
        if st.get("arms", True):
            shape(ctx, [(-120, 200), (-150, 470), (-124, 476), (-98, 240)], COAT_POST, seed=309)
            shape(ctx, [(-150, 470), (-160, 540), (-140, 548), (-124, 476)], SKIN_POST, seed=310, lw=4)
            if st.get("letter"):
                shape(ctx, [(120, 200), (150, 360), (126, 368), (98, 240)], COAT_POST, seed=311)
                shape(ctx, ell(140, 380, 18, 22), SKIN_POST, seed=312, lw=4)
                shape(ctx, rect(110, 330, 86, 56), hexc("e4dcc6"), seed=313, lw=4)
                line(ctx, [(110, 330), (153, 362), (196, 330)], lw=3, seed=314)
            else:
                shape(ctx, [(120, 200), (150, 470), (124, 476), (98, 240)], COAT_POST, seed=315)
                shape(ctx, [(150, 470), (160, 540), (140, 548), (124, 476)], SKIN_POST, seed=316, lw=4)
        # длинная шея
    shape(ctx, [(-30, 100), (-34, 160), (34, 160), (30, 100)], SKIN_POST, seed=317)
    # вытянутая голова
    shape(ctx, ell(0, 0, 84, 124), SKIN_POST, seed=318)
    # тени под глазами
    for side in (-1, 1):
        shape(ctx, ell(side * 34, 0, 30, 30), hexc("7d93ab"), stroke=None, seed=319 + side)
    eyes(ctx, {**st, "look": (0, 0)}, dx=34, y=-8, r=22, white=(0.93, 0.96, 0.98), pupils=False, seed=320)
    # рот-щель
    m = st.get("mouth", 0.0)
    shape(ctx, ell(0, 70, 18 + 6 * m, 6 + 30 * m), hexc("26303f"), seed=321, lw=4)
    line(ctx, [(-2, 18), (6, 38), (-4, 42)], lw=4, seed=322)
    # фуражка
    shape(ctx, [(-92, -80), (-80, -150), (0, -170), (80, -150), (92, -80)], COAT_POST, seed=323)
    shape(ctx, [(-96, -82), (96, -82), (110, -60), (-40, -56)], hexc("151c2b"), seed=324)
    shape(ctx, ell(0, -118, 14, 12), hexc("c9a646"), seed=325, lw=3.5)
    # тина на фуражке
    line(ctx, [(70, -90), (78, -50), (70, -20)], hexc("4f7a4a"), 6, seed=326)
    line(ctx, [(-60, -84), (-66, -40)], hexc("4f7a4a"), 6, seed=327)
    # вода течёт всегда
    drops(ctx, t, 30, -50, n=3, spread=60, speed=240, fall=260, seed=21)
    drops(ctx, t + 0.4, 0, 130, n=2, spread=20, speed=240, fall=200, seed=22)


# --------------------------------------------------------------------------- #
# Предметы
# --------------------------------------------------------------------------- #
def barrel(ctx, x, y, w=300, h=330, front=True):
    """Бочка: (x, y) — центр верхнего края."""
    wood = hexc("8a5a34")
    dark = hexc("5e3a20")
    if not front:
        shape(ctx, ell(x, y, w / 2, w * 0.12), dark, seed=401)
        return
    pts = [(x - w / 2, y), (x - w / 2 - 14, y + h * 0.5), (x - w / 2, y + h), (x + w / 2, y + h),
           (x + w / 2 + 14, y + h * 0.5), (x + w / 2, y)]
    shape(ctx, pts, wood, seed=402)
    for k in (-0.3, 0, 0.3):
        line(ctx, [(x + k * w, y + 6), (x + k * w * 1.05, y + h * 0.5), (x + k * w, y + h - 6)], dark, 3, seed=403 + int(k * 10))
    for yy in (0.18, 0.82):
        line(ctx, [(x - w / 2 - 6, y + h * yy), (x, y + h * yy + 8), (x + w / 2 + 6, y + h * yy)], hexc("3a3a40"), 9, seed=404 + int(yy * 10))
    shape(ctx, ell(x, y, w / 2, w * 0.1, a0=0, a1=math.pi, n=24) + [(x - w / 2, y)], hexc("704526"), seed=405, lw=4.5)


def bucket(ctx, x, y, tilt=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(tilt)
    shape(ctx, [(-50, -40), (50, -40), (38, 50), (-38, 50)], hexc("8e9aa3"), seed=410)
    shape(ctx, ell(0, -40, 50, 12), hexc("5b6770"), seed=411, lw=4)
    line(ctx, [(-50, -40), (0, -96), (50, -40)], lw=4, seed=412)
    ctx.restore()


def lamp(ctx, x, y, lit=True, t=0.0):
    """Керосиновая лампа; (x, y) — низ."""
    if lit:
        fl = 1 + 0.06 * math.sin(t * 17) + 0.04 * math.sin(t * 29)
        radial_glow(ctx, x, y - 70, 260 * fl, hexc("ffcf6a"), 0.33)
        radial_glow(ctx, x, y - 70, 90 * fl, hexc("fff1b0"), 0.5)
    shape(ctx, [(-34, 0), (34, 0), (26, -30), (-26, -30)], hexc("7a5a2a"), seed=420) if False else None
    shape(ctx, [(x - 34, y), (x + 34, y), (x + 26, y - 30), (x - 26, y - 30)], hexc("8c6a2e"), seed=421)
    shape(ctx, ell(x, y - 74, 26, 44), (1, 0.95, 0.75, 0.55) if lit else (0.55, 0.6, 0.65, 0.5), seed=422, lw=4)
    if lit:
        shape(ctx, ell(x, y - 66, 7, 15 + 2 * math.sin(t * 20)), hexc("ffb43a"), stroke=None, seed=423)
    shape(ctx, rect(x - 18, y - 124, 36, 10), hexc("3c3c3c"), seed=424, lw=3.5)


def envelope(ctx, x, y, w=300, h=200, name="МИЛЕ", wet=True, t=0.0):
    shape(ctx, rect(x - w / 2, y - h / 2, w, h), hexc("e6ddc4"), seed=430)
    line(ctx, [(x - w / 2, y - h / 2), (x, y + h * 0.08), (x + w / 2, y - h / 2)], lw=4, seed=431)
    if wet:
        for i, (ox, oy, r) in enumerate(((-80, 40, 34), (60, 60, 26), (100, -30, 20))):
            ctx.set_source_rgba(*hexc("9fb0a8"), 0.5)
            ctx.arc(x + ox, y + oy, r, 0, 2 * math.pi)
            ctx.fill()
    ctx.select_font_face("DejaVu Serif", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(h * 0.2)
    ext = ctx.text_extents(name)
    ctx.move_to(x - ext.width / 2 + 30, y + h * 0.36)
    ctx.set_source_rgb(*hexc("2d3a63"))
    ctx.show_text(name)
    # марка
    shape(ctx, rect(x + w / 2 - 70, y - h / 2 + 16, 50, 60), hexc("c9483c"), seed=432, lw=3)


# --------------------------------------------------------------------------- #
# Серия 2 «Папа дома»
# --------------------------------------------------------------------------- #
SKIN_VANYA = hexc("f0b48c")
HAIR_VANYA = hexc("4a2f22")
HOODIE_VANYA = hexc("f07f2a")

SKIN_PAPA = hexc("e3a27c")
HAIR_PAPA = hexc("2c221e")
VEST_PAPA = hexc("4d5b3a")
STRIPE = hexc("2b3f73")

SKIN_DOUBLE = hexc("b9c9d8")
FROST = (0.93, 0.97, 1.0)


def tape(ctx, y=58, k=1.0):
    """Пластырь крест-накрест на рту; k — сколько полосок наклеено (0..2)."""
    for i, ang in enumerate((-0.32, 0.32)):
        if k <= i:
            continue
        ctx.save()
        ctx.translate(0, y)
        ctx.rotate(ang)
        shape(ctx, rect(-46, -11, 92, 22), hexc("e9d2a6"), lw=4, seed=900 + i)
        ctx.set_source_rgba(*hexc("c9ad7f"), 0.9)
        for x in (-30, -12, 6, 24):
            ctx.arc(x, 0, 2.2, 0, 2 * math.pi)
            ctx.fill()
        ctx.restore()


def vanya(ctx, st):
    """Ваня, 10 лет: волосы торчком, круглые уши, пластырь на носу, оранжевая толстовка."""
    t = st.get("t", 0.0)
    if st.get("body", True):
        shape(ctx, ell(0, 92, 120, 46), hexc("d96a1c"), seed=801)              # капюшон за шеей
        shape(ctx, [(-140, 330), (-112, 120), (-56, 92), (56, 92), (112, 120), (140, 330)], HOODIE_VANYA, seed=802)
        shape(ctx, rrect(-62, 220, 124, 70, 14), hexc("d96a1c"), seed=803)     # карман-кенгуру
        for sx in (-22, 22):
            line(ctx, [(sx, 100), (sx + 2, 150), (sx - 2, 172)], hexc("f6efe6"), 4, seed=804 + sx)
        if st.get("arms", True):
            shape(ctx, [(-112, 140), (-140, 260), (-118, 268), (-92, 170)], HOODIE_VANYA, seed=806)
            shape(ctx, [(112, 140), (140, 260), (118, 268), (92, 170)], HOODIE_VANYA, seed=807)
    # уши
    for side in (-1, 1):
        shape(ctx, ell(side * 104, 6, 24, 30), SKIN_VANYA, seed=810 + side)
        line(ctx, [(side * 100, -6), (side * 110, 8), (side * 102, 20)], hexc("c98f6a"), 3, seed=812 + side)
    shape(ctx, ell(0, 0, 100, 104), SKIN_VANYA, seed=814)
    # волосы торчком
    spikes = [(-98, -30), (-104, -70), (-80, -84), (-84, -122), (-50, -104), (-40, -148), (-12, -112), (4, -156),
              (24, -112), (52, -146), (56, -100), (90, -124), (82, -82), (106, -72), (98, -30), (70, -62),
              (40, -50), (10, -64), (-20, -50), (-50, -64)]
    shape(ctx, spikes, HAIR_VANYA, seed=815)
    blush(ctx, 64, 34)
    eyes(ctx, st, dx=40, y=-4, r=28, seed=816)
    brows(ctx, st.get("brows", "neutral"), dx=40, y=-52, w=22, color=HAIR_VANYA)
    nose_hook(ctx, 3, 18, 0.9)
    # пластырь на носу
    ctx.save()
    ctx.translate(-4, 6)
    ctx.rotate(0.5)
    shape(ctx, rrect(-22, -8, 44, 16, 6), hexc("e9c59a"), lw=3, seed=817)
    ctx.restore()
    if st.get("tape", 0) > 0:
        tape(ctx, 58, st.get("tape", 2))
    else:
        mouth(ctx, st, y=58, w=22)
    if st.get("sweat"):
        sweat(ctx, 92, -40 + 6 * math.sin(t * 3))


def papa(ctx, st):
    """Папа Серёга: крупный, щетина, тельняшка, жилетка. st['double'] — Двойник."""
    t = st.get("t", 0.0)
    dbl = st.get("double", False)
    skin = SKIN_DOUBLE if dbl else SKIN_PAPA
    if st.get("body", True):
        shape(ctx, [(-200, 380), (-176, 132), (-90, 100), (90, 100), (176, 132), (200, 380)], STRIPE, seed=830)
        # тельняшка: белая с синими полосами (вырез)
        ctx.save()
        art_pts = [(-70, 102), (70, 102), (40, 380), (-40, 380)]
        path_smooth(ctx, _resample(art_pts, True), True)
        ctx.clip()
        plain_rect(ctx, -100, 90, 200, 300, (0.96, 0.96, 0.98))
        for y in range(104, 390, 26):
            plain_rect(ctx, -100, y, 200, 12, STRIPE)
        ctx.restore()
        shape(ctx, [(-70, 102), (70, 102), (40, 380), (-40, 380)], None, seed=831)
        # жилетка
        shape(ctx, [(-200, 380), (-176, 132), (-90, 100), (-40, 380)], VEST_PAPA, seed=832)
        shape(ctx, [(200, 380), (176, 132), (90, 100), (40, 380)], VEST_PAPA, seed=833)
        if st.get("arms", True):
            shape(ctx, [(-176, 140), (-212, 330), (-182, 340), (-148, 180)], STRIPE, seed=834)
            shape(ctx, [(176, 140), (212, 330), (182, 340), (148, 180)], STRIPE, seed=835)
            shape(ctx, ell(-198, 350, 24, 22), skin, seed=836, lw=4)
            shape(ctx, ell(198, 350, 24, 22), skin, seed=837, lw=4)
    shape(ctx, ell(0, 0, 114, 110), skin, seed=840)
    # щетина
    ctx.save()
    ctx.arc(0, 0, 112, 0, 2 * math.pi)
    ctx.clip()
    ctx.set_source_rgba(*(hexc("6c7f95") if dbl else hexc("3a2a25")), 0.28)
    ctx.save()
    ctx.translate(0, 70)
    ctx.scale(1.25, 0.75)
    ctx.arc(0, 0, 80, 0, 2 * math.pi)
    ctx.restore()
    ctx.fill()
    ctx.restore()
    # волосы
    shape(ctx, [(-112, -10), (-110, -70), (-70, -112), (0, -124), (70, -112), (110, -70), (112, -10),
                (96, -50), (60, -76), (0, -82), (-60, -76), (-96, -50)], HAIR_PAPA, seed=841)
    if dbl:
        # иней на волосах и бровях, пар изо рта
        for x, y in ((-70, -96), (-20, -110), (40, -106), (84, -80), (-96, -50)):
            shape(ctx, ell(x, y, 16, 7, n=12), FROST, None, seed=842 + x)
        eyes(ctx, {**st, "blink": 0.0, "look": (0, 0)}, dx=46, y=-6, r=26, seed=843)
        brows(ctx, "neutral", dx=46, y=-54, w=28, color=FROST, lw=9)
        nose_hook(ctx, 4, 22, 1.1)
        # слишком широкая улыбка
        shape(ctx, [(-70, 48), (70, 48), (50, 74), (0, 84), (-50, 74)], hexc("2a3344"), seed=844)
        line(ctx, [(-60, 54), (60, 54)], (0.95, 0.95, 0.95), 5, seed=845)
        for i in range(3):
            k = (t * 0.6 + i / 3) % 1.0
            ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - k))
            ctx.arc(30 + 60 * k, 70 - 40 * k, 14 + 20 * k, 0, 2 * math.pi)
            ctx.fill()
    else:
        blush(ctx, 70, 34, a=0.3)
        eyes(ctx, st, dx=46, y=-6, r=26, seed=843)
        brows(ctx, st.get("brows", "angry"), dx=46, y=-56, w=28, color=HAIR_PAPA, lw=8)
        nose_hook(ctx, 4, 22, 1.1)
        mouth(ctx, st, y=62, w=26)
        if st.get("shh"):   # палец у губ, кулак под подбородком
            shape(ctx, ell(10, 128, 40, 34), skin, seed=847, lw=4)
            shape(ctx, rrect(-2, 38, 22, 80, 11), skin, seed=846, lw=4)


def legs(ctx, y0, color=hexc("2f3440"), boots=hexc("2a2222"), felt=False, spread=60):
    for dx in (-spread, spread):
        shape(ctx, rect(dx - 30, y0, 60, 170), color, seed=860 + dx)
        if felt:   # валенки
            shape(ctx, rrect(dx - 34, y0 + 120, 68, 80, 14), hexc("8d8a86"), seed=862 + dx)
        else:
            shape(ctx, ell(dx + 8, y0 + 176, 44, 18), boots, seed=864 + dx)


# --------------------------------------------------------------------------- #
# Серия 3 «Подо льдом»
# --------------------------------------------------------------------------- #
SKIN_FEDYA = hexc("f3b995")
HAT_FEDYA = hexc("2f6fb5")
SCARF_FEDYA = hexc("f2c230")
COAT_FEDYA = hexc("3f8a52")

SKIN_DED = hexc("e2a58a")
BEARD = hexc("eef0f4")
TULUP = hexc("8a5a34")
USHANKA = hexc("5b3b26")

DONNY = hexc("aebccb")
DONNY_D = hexc("7e91a6")


def fedya(ctx, st):
    """Федя, 11 лет: пухлый, круглые очки, синяя вязаная шапка с помпоном, жёлтый шарф, зелёный пуховик."""
    t = st.get("t", 0.0)
    if st.get("body", True):
        shape(ctx, [(-160, 330), (-138, 120), (-70, 96), (70, 96), (138, 120), (160, 330)], COAT_FEDYA, seed=1401)
        for y in (170, 230, 290):
            line(ctx, [(-150, y), (0, y + 8), (150, y)], hexc("2f6b3e"), 3, seed=1402 + y)
    shape(ctx, ell(0, 0, 112, 104), SKIN_FEDYA, seed=1404)          # круглое пухлое лицо
    # шарф
    shape(ctx, [(-96, 72), (96, 72), (104, 112), (0, 128), (-104, 112)], SCARF_FEDYA, seed=1405)
    shape(ctx, rect(40, 100, 34, 70), SCARF_FEDYA, seed=1406)
    # шапка с отворотом и помпоном
    shape(ctx, ell(0, -150, 34, 30), (0.96, 0.96, 0.98), seed=1407)
    shape(ctx, [(-108, -40), (-100, -100), (-60, -138), (0, -148), (60, -138), (100, -100), (108, -40)], HAT_FEDYA, seed=1408)
    shape(ctx, rrect(-116, -60, 232, 40, 16), hexc("24578f"), seed=1409)
    for x in range(-90, 100, 30):
        line(ctx, [(x, -56), (x, -24)], hexc("1c4677"), 3, seed=1410 + x)
    blush(ctx, 70, 38, a=0.5)
    eyes(ctx, st, dx=42, y=6, r=24, seed=1411)
    # круглые очки
    frost = st.get("frost", 0.0)
    for side in (-1, 1):
        shape(ctx, ell(side * 42, 6, 36, 34), (0.85, 0.93, 1.0, 0.15 + 0.4 * frost), lw=5, seed=1412 + side)
    line(ctx, [(-8, 4), (0, 0), (8, 4)], lw=4, seed=1414)
    brows(ctx, st.get("brows", "neutral"), dx=42, y=-34, w=20, color=hexc("6a4a2e"))
    nose_hook(ctx, 3, 30, 0.85)
    mouth(ctx, st, y=66, w=20)
    if st.get("sweat"):
        sweat(ctx, 100, -10 + 6 * math.sin(t * 3))
    if st.get("tears"):
        for side in (-1, 1):
            k = (t * 0.8 + (0.5 if side > 0 else 0)) % 1.0
            shape(ctx, ell(side * 52, 40 + 60 * k, 6, 9), (0.7, 0.88, 1, 0.9 * (1 - k)), lw=2.5, seed=1415 + side, amp=0.3)


def praded(ctx, st):
    """Прадед-рыбак: очень старый, длинная белая борода, тулуп с белым воротником, ушанка, красный нос."""
    t = st.get("t", 0.0)
    if st.get("body", True):
        shape(ctx, [(-190, 380), (-166, 130), (-90, 96), (90, 96), (166, 130), (190, 380)], TULUP, seed=1430)
        shape(ctx, [(-120, 104), (0, 150), (120, 104), (96, 84), (-96, 84)], (0.95, 0.94, 0.9), seed=1431)
        line(ctx, [(0, 150), (0, 380)], hexc("5e3a20"), 4, seed=1432)
    shape(ctx, ell(0, 0, 100, 106), SKIN_DED, seed=1433)
    # морщины
    for y in (-46, -36):
        line(ctx, [(-40, y), (0, y - 4), (40, y)], hexc("b5806a"), 2.5, seed=1434 + y)
    # борода и усы
    beard_len = st.get("beard", 1.0)
    shape(ctx, [(-92, 10), (-80, 90), (-40, 150 * beard_len + 40), (0, 190 * beard_len + 30), (40, 150 * beard_len + 40),
                (80, 90), (92, 10), (50, 40), (0, 46), (-50, 40)], BEARD, seed=1436)
    shape(ctx, [(-70, 42), (-30, 30), (0, 38), (30, 30), (70, 42), (40, 56), (0, 50), (-40, 56)], (0.98, 0.98, 1), seed=1437)
    # ушанка (уши подвязаны наверх)
    shape(ctx, [(-120, -30), (-110, -110), (-60, -150), (0, -158), (60, -150), (110, -110), (120, -30),
                (90, -50), (0, -64), (-90, -50)], USHANKA, seed=1438)
    shape(ctx, rrect(-124, -76, 248, 42, 18), hexc("7a5638"), seed=1439)
    shape(ctx, rrect(-126, -130, 44, 60, 16), hexc("7a5638"), seed=1440)
    shape(ctx, rrect(82, -130, 44, 60, 16), hexc("7a5638"), seed=1441)
    eyes(ctx, st, dx=38, y=-8, r=22, seed=1442)
    brows(ctx, st.get("brows", "angry"), dx=40, y=-38, w=26, color=(0.97, 0.97, 1.0), lw=11)
    # красный нос-картошка
    shape(ctx, ell(4, 20, 20, 16), hexc("e0675a"), seed=1443, lw=4)
    m = st.get("mouth", 0.0)
    if m > 0.12 or st.get("mouth_kind") == "O":
        shape(ctx, ell(0, 52, 16, 8 + 18 * max(m, 0.4 if st.get("mouth_kind") == "O" else 0)), hexc("5a1e22"), seed=1444, lw=4)
    if st.get("shh"):
        shape(ctx, rrect(-30, 20, 34, 70, 14), hexc("3d3d48"), seed=1445, lw=4)     # варежка у губ
    if st.get("wet"):
        drops(ctx, t, 0, 140, n=5, spread=90, speed=280, fall=200, seed=41)


def donny_face(ctx, st):
    """Донный: огромная бледная голова, рыбьи глаза, усы-как-у-сома, пасть с иглами-зубами."""
    t = st.get("t", 0.0)
    jaw = st.get("jaw", 0.0)          # 0 — закрыта, 1 — пасть раскрыта
    blink = st.get("blink", 0.0)      # мигательная перепонка 0..1
    shape(ctx, ell(0, 0, 330, 300), DONNY, seed=1460, lw=7)
    # пятна-пигмент
    for x, y, r in ((-200, -150, 26), (160, -170, 20), (-240, 40, 18), (220, 80, 24), (-60, -230, 16)):
        shape(ctx, ell(x, y, r, r * 0.8), DONNY_D, None, seed=1461 + x)
    # рыбьи глаза: круглые, жёлто-белые, маленький зрачок, без век
    for side in (-1, 1):
        cx, cy = side * 150, -70
        shape(ctx, ell(cx, cy, 86, 86), hexc("2c3442"), seed=1470 + side, lw=6)
        shape(ctx, ell(cx, cy, 74, 74), hexc("e9e2b8"), seed=1472 + side, lw=4)
        ctx.set_source_rgb(0.05, 0.05, 0.06)
        ctx.arc(cx + side * 6 + st.get("look", 0) * 20, cy + 4, 16, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.7)
        ctx.arc(cx - 22, cy - 26, 10, 0, 2 * math.pi)
        ctx.fill()
        if blink > 0:
            # мутная перепонка наезжает сбоку
            ctx.save()
            ctx.arc(cx, cy, 74, 0, 2 * math.pi)
            ctx.clip()
            w = 152 * blink
            x0 = cx - 76 if side < 0 else cx + 76 - w
            shape(ctx, rect(x0, cy - 80, w, 160), (0.8, 0.84, 0.88, 0.96), None, seed=1474 + side)
            ctx.restore()
    # усы сома
    for side in (-1, 1):
        for i, ln in enumerate((260, 200)):
            sway = 20 * math.sin(t * 1.5 + i + side)
            line(ctx, [(side * 80, 90 + i * 20), (side * (80 + ln * 0.5), 150 + i * 30 + sway),
                       (side * (80 + ln), 120 + i * 50 - sway)], DONNY_D, 10 - i * 3, seed=1476 + i * 2 + side)
    # пасть
    mw, mh = 220, 30 + 220 * jaw
    shape(ctx, ell(0, 120 + mh * 0.3, mw, mh * 0.5 + 10), hexc("1a0f18"), seed=1480, lw=6)
    if jaw > 0.05:
        n = 18
        for row, (yy, d) in enumerate(((120 + mh * 0.3 - (mh * 0.5 + 10) * 0.85, 1), (120 + mh * 0.3 + (mh * 0.5 + 10) * 0.85, -1))):
            for i in range(n):
                x = -mw * 0.85 + i * (mw * 1.7 / (n - 1))
                k = 1 - abs(x) / mw
                h = (20 + 40 * k) * (0.4 + jaw)
                y0 = yy + d * 6 * (1 - k)
                shape(ctx, [(x - 6, y0), (x + 6, y0), (x, y0 + d * h)], (0.96, 0.96, 0.92), lw=2.5,
                      seed=1481 + i + row * 40, amp=0.3)
        # второй ряд, глубже
        for i in range(12):
            x = -mw * 0.55 + i * (mw * 1.1 / 11)
            y0 = 120 + mh * 0.3 - (mh * 0.5) * 0.45
            shape(ctx, [(x - 4, y0), (x + 4, y0), (x, y0 + 26 * jaw)], (0.85, 0.85, 0.8), lw=2, seed=1530 + i, amp=0.2)


def donny_hand(ctx, st):
    """Огромная серая рука с перепонками (ладонь вверх, пальцы обхватывают)."""
    shape(ctx, [(-120, 400), (-110, 60), (110, 60), (120, 400)], DONNY_D, seed=1550, lw=6)
    shape(ctx, ell(0, 30, 170, 110), DONNY, seed=1551, lw=6)
    # перепонки между пальцами
    shape(ctx, [(-150, -10), (-90, -110), (0, -130), (90, -110), (150, -10)], (0.75, 0.82, 0.88, 0.7), seed=1552, lw=3)
    for i, (x, ang) in enumerate(((-140, -0.5), (-70, -0.18), (0, 0.0), (70, 0.18), (140, 0.5))):
        ctx.save()
        ctx.translate(x, -10)
        ctx.rotate(ang)
        shape(ctx, rrect(-22, -190, 44, 200, 20), DONNY, seed=1553 + i, lw=5)
        shape(ctx, [(-12, -190), (12, -190), (0, -222)], hexc("3a3f4a"), seed=1560 + i, lw=3)   # когти
        ctx.restore()
