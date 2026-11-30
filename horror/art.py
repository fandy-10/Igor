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
BOIL = {"frame": 0}               # кадр для «кипения» линий (меняется раз в 4 кадра)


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
    boil = (BOIL["frame"] // 4) % 3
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


def shape(ctx, pts, fill=None, stroke=OUT, lw=LW, closed=True, seed=None, amp=1.1, step=7.0):
    if seed is None:
        seed = hash(tuple(map(tuple, np.round(np.array(pts[:3]), 1)))) & 0xFFFF
    p = _jitter(_resample(pts, closed, step), closed, seed, amp)
    path_smooth(ctx, p, closed)
    if fill is not None and closed:
        ctx.set_source_rgba(*fill) if len(fill) == 4 else ctx.set_source_rgb(*fill)
        if stroke is not None:
            ctx.fill_preserve()
        else:
            ctx.fill()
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
